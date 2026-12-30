"""Machine learning temps reel — IsolationForest implemente en Python pur.

Aucune dependance externe (pas de numpy/scikit-learn) : un IsolationForest
minimal (arbres d'isolation aleatoires, Liu et al. 2008) est entraine sur les
logs structures, puis le worker score en continu les nouveaux documents
(champs ``ml_anomaly_score`` / ``ml_is_anomaly``). La webapp lit ces champs
pour la page /ml et peut demander un reentrainement.
"""
from __future__ import annotations

import json
import math
import os
import pickle
import random
from datetime import datetime, timezone
from pathlib import Path

from config import ES_INDEX
from services import es_client, redis_client

MODEL_DIR = Path(os.getenv("ML_MODEL_DIR", "/app/data"))
MODEL_PATH = MODEL_DIR / "ml_model.pkl"
MODEL_INFO_PATH = MODEL_DIR / "ml_model_info.json"

TRAIN_SAMPLE = int(os.getenv("ML_TRAIN_SAMPLE", "5000"))
MIN_TRAIN_SAMPLES = int(os.getenv("ML_MIN_SAMPLES", "20"))
CONTAMINATION = float(os.getenv("ML_CONTAMINATION", "0.05"))
SCORE_BATCH = int(os.getenv("ML_SCORE_BATCH", "500"))
N_TREES = int(os.getenv("ML_N_TREES", "100"))
SUBSAMPLE = int(os.getenv("ML_SUBSAMPLE", "256"))
RANDOM_STATE = 42
TRAIN_LOCK_KEY = "ml:train:lock"
ALGO = "isoforest-py-1"

FEATURES = [
    "amount", "response_time_ms", "status_code",
    "fraud_score", "level_num", "hour", "msg_len",
]
LEVELS = {"DEBUG": 0, "INFO": 0, "WARN": 1, "WARNING": 1, "ERROR": 2, "FATAL": 3}
_EULER = 0.5772156649015329

# Champs numeriques : un document n'est score que s'il en possede au moins un
# (les logs "generiques" issus d'un CSV inconnu n'ont pas ces champs).
_NUMERIC_GATE = [
    {"exists": {"field": "amount"}},
    {"exists": {"field": "response_time_ms"}},
    {"exists": {"field": "fraud_score"}},
]


def _es():
    return es_client.get_client()


def _num(source, key, default=0.0):
    try:
        return float(source[key])
    except (KeyError, TypeError, ValueError):
        return float(default)


def _hour(timestamp):
    if isinstance(timestamp, str) and len(timestamp) >= 13 and timestamp[10] == "T":
        try:
            return float(int(timestamp[11:13]))
        except ValueError:
            return 0.0
    return 0.0


def _features(source):
    level = str(source.get("level") or "").upper()
    message = source.get("message")
    return [
        _num(source, "amount"),
        _num(source, "response_time_ms"),
        _num(source, "status_code", 200.0),
        _num(source, "fraud_score"),
        float(LEVELS.get(level, 0)),
        _hour(source.get("@timestamp")),
        float(len(message)) if isinstance(message, str) else 0.0,
    ]


# --------------------------------------------------------------------------- #
# IsolationForest (Python pur)
# --------------------------------------------------------------------------- #
def _c(size):
    """Longueur moyenne de chemin infructueux pour un arbre de `size` points."""
    if size <= 1:
        return 0.0
    return 2.0 * (math.log(size - 1) + _EULER) - 2.0 * (size - 1) / size


def _build_tree(points, depth, limit, rng):
    """Construit recursivement un arbre d'isolation."""
    n = len(points)
    if depth >= limit or n <= 1:
        return {"size": n}

    candidates = list(range(len(points[0])))
    rng.shuffle(candidates)
    feature = None
    low = high = 0.0
    for index in candidates:
        values = [point[index] for point in points]
        low, high = min(values), max(values)
        if high > low:
            feature = index
            break
    if feature is None:
        return {"size": n}

    split = rng.uniform(low, high)
    left = [point for point in points if point[feature] < split]
    right = [point for point in points if point[feature] >= split]
    if not left or not right:
        return {"size": n}
    return {
        "feature": feature,
        "split": split,
        "left": _build_tree(left, depth + 1, limit, rng),
        "right": _build_tree(right, depth + 1, limit, rng),
    }


def _path_length(node, point, depth=0):
    if "size" in node:
        return depth + _c(node["size"])
    child = node["left"] if point[node["feature"]] < node["split"] else node["right"]
    return _path_length(child, point, depth + 1)


def _score_point(point, trees, normalization):
    if not trees or normalization <= 0:
        return 0.5
    average = sum(_path_length(tree, point) for tree in trees) / len(trees)
    return 2.0 ** (-average / normalization)


def _quantile(values, q):
    ordered = sorted(values)
    if not ordered:
        return 0.5
    index = min(len(ordered) - 1, max(0, int(math.ceil(q * len(ordered))) - 1))
    return ordered[index]


# --------------------------------------------------------------------------- #
# Elasticsearch
# --------------------------------------------------------------------------- #
def _fetch_training_docs(limit):
    body = {
        "size": limit,
        "_source": ["@timestamp", "amount", "response_time_ms",
                    "status_code", "fraud_score", "level", "message"],
        "query": {"bool": {"filter": [{"bool": {
            "should": _NUMERIC_GATE, "minimum_should_match": 1}}]}},
        "sort": [{"@timestamp": {"order": "desc"}}],
    }
    result = _es().search(index=ES_INDEX, body=body)
    return [hit["_source"] for hit in result["hits"]["hits"]]


def _fetch_pending(limit):
    body = {
        "size": limit,
        "_source": ["@timestamp", "amount", "response_time_ms", "status_code",
                    "fraud_score", "level", "message"],
        "query": {"bool": {
            "must_not": [{"exists": {"field": "ml_scored"}}],
            "filter": [{"bool": {"should": _NUMERIC_GATE, "minimum_should_match": 1}}],
        }},
        "sort": [{"@timestamp": {"order": "asc"}}],
    }
    result = _es().search(index=ES_INDEX, body=body)
    return result["hits"]["hits"]


# --------------------------------------------------------------------------- #
# Persistance
# --------------------------------------------------------------------------- #
def _write_info(info):
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    tmp = MODEL_INFO_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(info, indent=2), encoding="utf-8")
    os.replace(tmp, MODEL_INFO_PATH)


def model_info():
    if MODEL_INFO_PATH.exists():
        try:
            return json.loads(MODEL_INFO_PATH.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            pass
    return {"trained": False}


def _load_artifact():
    if not MODEL_PATH.exists():
        return None
    try:
        with MODEL_PATH.open("rb") as handle:
            artifact = pickle.load(handle)
    except Exception:
        return None
    if not isinstance(artifact, dict) or artifact.get("algo") != ALGO:
        return None
    return artifact


# --------------------------------------------------------------------------- #
# Entrainement / scoring
# --------------------------------------------------------------------------- #
def train():
    """Entraine (ou reentraine) l'IsolationForest sur un echantillon de logs."""
    docs = _fetch_training_docs(TRAIN_SAMPLE)
    if len(docs) < MIN_TRAIN_SAMPLES:
        return {
            "trained": False,
            "reason": f"pas assez de logs structures ({len(docs)} < {MIN_TRAIN_SAMPLES})",
        }

    data = [_features(doc) for doc in docs]
    subsample = min(SUBSAMPLE, len(data))
    height_limit = max(1, math.ceil(math.log2(subsample))) if subsample > 1 else 1
    rng = random.Random(RANDOM_STATE)

    trees = []
    for _ in range(N_TREES):
        sample = rng.sample(data, subsample) if len(data) > subsample else list(data)
        trees.append(_build_tree(sample, 0, height_limit, rng))

    normalization = _c(subsample)
    scores = [_score_point(point, trees, normalization) for point in data]
    threshold = _quantile(scores, 1.0 - CONTAMINATION)

    version = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    artifact = {
        "algo": ALGO,
        "version": version,
        "trees": trees,
        "normalization": normalization,
        "threshold": threshold,
        "feature_names": FEATURES,
        "n_samples": len(data),
        "subsample": subsample,
        "n_estimators": N_TREES,
        "contamination": CONTAMINATION,
        "trained_at": datetime.now(timezone.utc).isoformat(),
    }

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    tmp = MODEL_PATH.with_suffix(".pkl.tmp")
    with tmp.open("wb") as handle:
        pickle.dump(artifact, handle, protocol=pickle.HIGHEST_PROTOCOL)
    os.replace(tmp, MODEL_PATH)

    info = {key: value for key, value in artifact.items() if key != "trees"}
    info["trained"] = True
    _write_info(info)
    return info


def train_locked():
    """Entrainement protege par un verrou Redis (webapp + worker)."""
    client = redis_client.get_client()
    if not client.set(TRAIN_LOCK_KEY, "1", nx=True, ex=180):
        return {"trained": False, "reason": "entrainement deja en cours"}
    try:
        return train()
    finally:
        try:
            client.delete(TRAIN_LOCK_KEY)
        except Exception:
            pass


def score_pending(limit=SCORE_BATCH):
    """Score un lot de documents non traites et met a jour Elasticsearch."""
    from elasticsearch import helpers

    artifact = _load_artifact()
    if artifact is None:
        trained = train_locked()
        if not trained.get("trained"):
            return {"scored": 0, "reason": trained.get("reason", "modele indisponible")}
        artifact = _load_artifact()

    hits = _fetch_pending(limit)
    if not hits:
        return {"scored": 0, "model_version": artifact.get("version")}

    trees = artifact["trees"]
    normalization = artifact["normalization"]
    threshold = artifact["threshold"]
    scored_at = datetime.now(timezone.utc).isoformat()

    actions = []
    for hit in hits:
        score = _score_point(_features(hit["_source"]), trees, normalization)
        actions.append({
            "_op_type": "update",
            "_index": hit["_index"],
            "_id": hit["_id"],
            "doc": {
                "ml_scored": True,
                "ml_anomaly_score": round(float(score), 4),
                "ml_is_anomaly": bool(score >= threshold),
                "ml_model_version": artifact.get("version"),
                "ml_scored_at": scored_at,
            },
        })

    helpers.bulk(_es(), actions, request_timeout=30, raise_on_error=False)
    try:
        redis_client.get_client().set("ml:last_scored_at", scored_at)
    except Exception:
        pass
    return {"scored": len(actions), "model_version": artifact.get("version")}


def _pending_count():
    body = {
        "track_total_hits": True,
        "query": {"bool": {
            "must_not": [{"exists": {"field": "ml_scored"}}],
            "filter": [{"bool": {"should": _NUMERIC_GATE, "minimum_should_match": 1}}],
        }},
    }
    return _es().count(index=ES_INDEX, body=body)["count"]


def stats():
    body = {
        "size": 0,
        "track_total_hits": True,
        "query": {"exists": {"field": "ml_anomaly_score"}},
        "aggs": {"anomalies": {"filter": {"term": {"ml_is_anomaly": True}}}},
    }
    result = _es().search(index=ES_INDEX, body=body)
    scored = result["hits"]["total"]["value"]
    anomalies = result["aggregations"]["anomalies"]["doc_count"]
    try:
        pending = _pending_count()
    except Exception:
        pending = 0
    return {
        "scored": scored,
        "anomalies": anomalies,
        "anomaly_rate": round(anomalies / scored, 4) if scored else 0.0,
        "pending": pending,
        "model": model_info(),
    }


def latest_predictions(size=25, only_anomalies=False):
    filters = [{"exists": {"field": "ml_anomaly_score"}}]
    if only_anomalies:
        filters.append({"term": {"ml_is_anomaly": True}})
    body = {
        "size": size,
        "_source": ["@timestamp", "level", "service", "message", "amount",
                    "fraud_score", "ml_anomaly_score", "ml_is_anomaly",
                    "ml_model_version", "ml_scored_at"],
        "query": {"bool": {"filter": filters}},
        "sort": [{"@timestamp": {"order": "desc"}}],
    }
    result = _es().search(index=ES_INDEX, body=body)
    return [hit["_source"] | {"_id": hit["_id"]} for hit in result["hits"]["hits"]]
