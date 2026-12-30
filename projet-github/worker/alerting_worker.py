#!/usr/bin/env python3
"""Sprint 5 — worker d'alerting : évalue les règles toutes les 30 secondes.

Usage : python worker/alerting_worker.py   (ou docker compose run --rm webapp python worker/alerting_worker.py)
"""
import os
import time
from datetime import datetime, timezone

from services import alert_service

INTERVAL = int(os.getenv("ALERT_INTERVAL", "30"))


def main():
    alert_service.init_rules()
    print(f"Worker d'alerting démarré — intervalle {INTERVAL}s — {datetime.now(timezone.utc).isoformat()}", flush=True)
    while True:
        try:
            alerts = alert_service.evaluate_rules()
            for alert in alerts:
                print(f"ALERTE {alert['rule']} : {alert['count']} occurrences — canaux {alert['channels']}", flush=True)
        except Exception as exc:
            print(f"Erreur cycle : {exc}", flush=True)
        time.sleep(INTERVAL)


if __name__ == "__main__":
    main()
