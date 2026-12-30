"""Sprint 5 — module G : règles, évaluation, cooldown et notifications."""
import os
import smtplib
from datetime import datetime, timezone
from email.message import EmailMessage

import requests

from config import ES_INDEX
from services import es_client, mongo_client, redis_client

DEFAULT_RULES = [
    {"name": "payment_error_spike", "query": "level:ERROR AND service:payment-api",
     "threshold": 20, "window_minutes": 5, "severity": "critical", "active": True},
    {"name": "high_fraud_score", "query": "fraud_score:>0.8",
     "threshold": 5, "window_minutes": 10, "severity": "warning", "active": True},
    {"name": "api_slowdown", "query": "response_time_ms:>1000",
     "threshold": 20, "window_minutes": 5, "severity": "warning", "active": False},
]

COOLDOWN_SECONDS = int(os.getenv("ALERT_COOLDOWN", "900"))
SMTP_HOST = os.getenv("SMTP_HOST", "")
SMTP_FROM = os.getenv("SMTP_FROM", "alerts@elk.local")
SMTP_TO = os.getenv("SMTP_TO", "devops@entreprise.fr")
WEBHOOK_URL = os.getenv("WEBHOOK_URL", "")


def init_rules():
    db = mongo_client.get_db()
    if db.alert_rules.count_documents({}) == 0:
        for rule in DEFAULT_RULES:
            doc = dict(rule)
            doc["created_at"] = datetime.now(timezone.utc)
            db.alert_rules.insert_one(doc)
    return list(db.alert_rules.find({}, {"_id": 0}))


def list_rules():
    return list(mongo_client.get_db().alert_rules.find({}, {"_id": 0}))


def create_rule(payload):
    payload["created_at"] = datetime.now(timezone.utc)
    payload.setdefault("active", True)
    return str(mongo_client.get_db().alert_rules.insert_one(payload).inserted_id)


def toggle_rule(name, active):
    return mongo_client.get_db().alert_rules.update_one(
        {"name": name}, {"$set": {"active": active}}).modified_count


def count_matches(rule):
    es = es_client.get_client()
    body = {
        "query": {
            "bool": {
                "must": [{"query_string": {"query": rule.get("query", "*")}}],
                "filter": [{"range": {"@timestamp": {"gte": f"now-{rule.get('window_minutes', 5)}m"}}}],
            }
        },
        "size": 0,
    }
    return es.search(index=ES_INDEX, body=body)["hits"]["total"]["value"]


def notify(alert):
    sent = []
    if SMTP_HOST:
        try:
            msg = EmailMessage()
            msg["Subject"] = f"[ELK {alert['severity']}] {alert['rule']}"
            msg["From"] = SMTP_FROM
            msg["To"] = SMTP_TO
            msg.set_content(f"{alert['count']} occurrences sur {alert['window']} min.\n{alert.get('rule')}")
            with smtplib.SMTP(SMTP_HOST, int(os.getenv("SMTP_PORT", "25"))) as smtp:
                smtp.send_message(msg)
            sent.append("email")
        except Exception as exc:
            print(f"Email indisponible : {exc}", flush=True)
    if WEBHOOK_URL:
        try:
            requests.post(WEBHOOK_URL, json={"text": f"Alerte {alert['rule']} : {alert['count']} occurrences"}, timeout=5)
            sent.append("webhook")
        except Exception as exc:
            print(f"Webhook indisponible : {exc}", flush=True)
    return sent


def evaluate_rules():
    """Retourne la liste des alertes déclenchées lors de ce cycle."""
    triggered = []
    for rule in list_rules():
        if not rule.get("active", True):
            continue
        key = f"alert:cooldown:{rule['name']}"
        if redis_client.get_client().get(key):
            continue
        try:
            count = count_matches(rule)
        except Exception as exc:
            print(f"Requête échouée pour {rule['name']} : {exc}", flush=True)
            continue
        if count < rule.get("threshold", 1):
            continue
        alert = {
            "rule": rule["name"], "count": count, "severity": rule.get("severity", "warning"),
            "window": rule.get("window_minutes", 5), "created_at": datetime.now(timezone.utc),
            "notified": False, "channels": [],
        }
        channels = notify(alert)
        alert["notified"] = bool(channels)
        alert["channels"] = channels
        mongo_client.get_db().alerts.insert_one(alert)
        redis_client.get_client().setex(key, COOLDOWN_SECONDS, "1")
        triggered.append(alert)
    return triggered


def resolve_alert(alert_id):
    """Supprime une alerte declenchee (action "Resoudre" depuis l'interface)."""
    from bson import ObjectId

    try:
        oid = ObjectId(alert_id)
    except Exception:
        return False
    return mongo_client.get_db().alerts.delete_one({"_id": oid}).deleted_count > 0
