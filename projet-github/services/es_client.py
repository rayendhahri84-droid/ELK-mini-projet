"""Elasticsearch connection and search helpers."""
import hashlib
import json
import re
from datetime import datetime, timezone

from config import ES_CA_CERTS, ES_HOST, ES_INDEX, ES_PASSWORD, ES_USER


def get_client():
    from elasticsearch import Elasticsearch

    return Elasticsearch(ES_HOST, basic_auth=(ES_USER, ES_PASSWORD), ca_certs=ES_CA_CERTS)


def _escape_wildcard(value):
    return re.sub(r"([\\*?])", r"\\\1", value)


def build_query(q=None, level=None, service=None, date_from=None, date_to=None):
    if q:
        wildcard = f"*{_escape_wildcard(q)}*"
        # Recherche floue : tolerance aux fautes (fuzziness) + correspondance
        # partielle (prefixe dans le message, sous-chaine dans service/event).
        text_query = {
            "bool": {
                "should": [
                    {"multi_match": {
                        "query": q,
                        "fields": ["message^2", "service", "event"],
                        "fuzziness": "AUTO",
                    }},
                    {"match_phrase_prefix": {
                        "message": {"query": q, "max_expansions": 50},
                    }},
                    {"wildcard": {"service": {"value": wildcard, "case_insensitive": True}}},
                    {"wildcard": {"event": {"value": wildcard, "case_insensitive": True}}},
                ],
                "minimum_should_match": 1,
            }
        }
    else:
        text_query = {"match_all": {}}
    must = [text_query]
    filt = []
    if level:
        filt.append({"term": {"level": level}})
    if service:
        filt.append({"term": {"service": service}})
    if date_from or date_to:
        bounds = {}
        if date_from:
            bounds["gte"] = date_from
        if date_to:
            bounds["lte"] = date_to
        filt.append({"range": {"@timestamp": bounds}})
    return {"bool": {"must": must or [{"match_all": {}}], "filter": filt}}


def search_logs(q=None, level=None, service=None, date_from=None, date_to=None,
                page=1, size=50):
    es = get_client()
    body = {
        "query": build_query(q, level, service, date_from, date_to),
        "track_total_hits": True,
        "sort": [{"@timestamp": {"order": "desc"}}],
        "from": (page - 1) * size,
        "size": size,
    }
    result = es.search(index=ES_INDEX, body=body)
    hits = result["hits"]
    return {
        "total": hits["total"]["value"],
        "page": page,
        "size": size,
        "results": [h["_source"] | {"_id": h["_id"]} for h in hits["hits"]],
    }


def suggest(prefix, size=10):
    """Autocompletion : valeurs de service/event qui commencent par `prefix`."""
    prefix = (prefix or "").strip().lower()
    if not prefix:
        return []
    es = get_client()
    include = f"{re.escape(prefix)}.*"
    body = {
        "size": 0,
        "track_total_hits": True,
        "aggs": {
            "services": {"terms": {"field": "service", "include": include, "size": size}},
            "events": {"terms": {"field": "event", "include": include, "size": size}},
        },
    }
    result = es.search(index=ES_INDEX, body=body)
    values = []
    for agg in ("services", "events"):
        for bucket in result["aggregations"][agg]["buckets"]:
            if bucket["key"] not in values:
                values.append(bucket["key"])
    return sorted(values)[:size]


def get_log(log_id):
    es = get_client()
    result = es.get(index=ES_INDEX, id=log_id)
    return result["_source"] | {"_id": result["_id"]}


def stats():
    es = get_client()
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    body = {
        "size": 0,
        "track_total_hits": True,
        "aggs": {
            "by_level": {"terms": {"field": "level"}},
            "today": {"filter": {"range": {"@timestamp": {"gte": today}}}},
        },
    }
    result = es.search(index=ES_INDEX, body=body)
    agg = result["aggregations"]
    levels = {b["key"]: b["doc_count"] for b in agg["by_level"]["buckets"]}
    return {
        "total_logs": result["hits"]["total"]["value"],
        "logs_today": agg["today"]["doc_count"],
        "logs_error": levels.get("ERROR", 0),
    }


def cache_key(**params):
    return "cache:search:" + hashlib.sha256(json.dumps(params, sort_keys=True).encode()).hexdigest()[:16]
