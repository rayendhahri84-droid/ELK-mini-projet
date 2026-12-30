#!/usr/bin/env python3
"""Worker Machine Learning — detection d'anomalies en temps reel.

Entraine un IsolationForest sur les logs structures puis score en continu
les nouveaux documents (ml_anomaly_score / ml_is_anomaly) dans Elasticsearch.
"""
import os
import time
from datetime import datetime, timezone

from services import ml_service

INTERVAL = int(os.getenv("ML_INTERVAL", "5"))
RETRAIN_SECONDS = int(os.getenv("ML_RETRAIN_SECONDS", "3600"))


def _log(message):
    stamp = datetime.now(timezone.utc).strftime("%H:%M:%S")
    print(f"[{stamp}] {message}", flush=True)


def main():
    _log("Worker ML demarre — intervalle "
         f"{INTERVAL}s, reentrainement {RETRAIN_SECONDS}s")

    if not ml_service.model_info().get("trained"):
        _log(f"Entrainement initial : {ml_service.train_locked()}")

    last_train = time.time()
    while True:
        try:
            if RETRAIN_SECONDS > 0 and time.time() - last_train >= RETRAIN_SECONDS:
                _log(f"Reentrainement periodique : {ml_service.train_locked()}")
                last_train = time.time()
            result = ml_service.score_pending()
            if result.get("scored"):
                _log(f"{result['scored']} logs scores (modele {result.get('model_version')})")
            elif result.get("reason"):
                _log(f"Scoring en attente : {result['reason']}")
        except Exception as exc:  # pragma: no cover - boucle de service
            _log(f"Erreur cycle ML : {exc}")
        time.sleep(INTERVAL)


if __name__ == "__main__":
    main()
