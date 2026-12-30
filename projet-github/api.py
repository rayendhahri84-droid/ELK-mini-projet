"""REST API: files, stats and single log."""
from flask import Blueprint, jsonify

from services import es_client, mongo_client

bp = Blueprint("api", __name__)


@bp.get("/api/v1/files")
def files():
    try:
        return jsonify(mongo_client.list_files())
    except Exception as exc:
        return jsonify({"error": f"MongoDB indisponible : {exc}"}), 503


@bp.get("/api/v1/stats")
def stats():
    try:
        data = es_client.stats()
    except Exception as exc:
        data = {"total_logs": 0, "logs_today": 0, "logs_error": 0,
                "warning": f"Elasticsearch indisponible : {exc}"}
    try:
        data["files"] = mongo_client.count_files()
    except Exception:
        data["files"] = 0
    return jsonify(data)


def _int_arg(name, default, low=1, high=None):
    from flask import request

    try:
        value = int(request.args.get(name, default))
    except (TypeError, ValueError):
        value = default
    value = max(low, value)
    return min(value, high) if high else value


@bp.get("/api/v1/mongo/logs")
def mongo_logs():
    """Logs enregistres dans MongoDB, filtrables par fichier, niveau, service, texte."""
    from flask import request

    try:
        return jsonify(mongo_client.list_logs(
            file_id=request.args.get("file_id") or None,
            level=request.args.get("level") or None,
            service=request.args.get("service") or None,
            q=request.args.get("q") or None,
            page=_int_arg("page", 1),
            size=_int_arg("size", 50, high=500),
        ))
    except Exception as exc:
        from bson.errors import InvalidId

        if isinstance(exc, InvalidId):
            return jsonify({"error": "file_id invalide"}), 400
        return jsonify({"error": f"Lecture MongoDB impossible : {exc}"}), 503


@bp.get("/api/v1/logs/<log_id>")
def log_detail(log_id):
    try:
        return jsonify(es_client.get_log(log_id))
    except Exception as exc:
        return jsonify({"error": f"Log introuvable : {exc}"}), 404


@bp.get("/api/v1/searches")
def searches():
    try:
        return jsonify(mongo_client.list_searches())
    except Exception as exc:
        return jsonify({"error": f"MongoDB indisponible : {exc}"}), 503


@bp.get("/api/v1/alert-rules")
def alert_rules():
    try:
        return jsonify(list(mongo_client.get_db().alert_rules.find({}, {"_id": 0})))
    except Exception:
        return jsonify([])


@bp.get("/api/v1/alerts")
def alerts():
    try:
        docs = list(mongo_client.get_db().alerts.find({}).sort("created_at", -1).limit(50))
        for doc in docs:
            doc["id"] = str(doc.pop("_id"))
        return jsonify(docs)
    except Exception:
        return jsonify([])


@bp.post("/api/v1/alerts/test")
def test_alert():
    """Cree une fausse alerte pour verifier la cloche, le son et la notification Windows."""
    from datetime import datetime, timezone

    alert = {
        "rule": "test_notification", "count": 1, "severity": "warning", "window": 0,
        "created_at": datetime.now(timezone.utc), "notified": True,
        "channels": ["in-app"], "test": True,
    }
    try:
        alert_id = mongo_client.get_db().alerts.insert_one(alert).inserted_id
    except Exception as exc:
        return jsonify({"error": f"MongoDB indisponible : {exc}"}), 503
    return jsonify({"id": str(alert_id), "rule": alert["rule"]}), 201


@bp.delete("/api/v1/alerts/<alert_id>")
def resolve_alert(alert_id):
    from services import alert_service

    if alert_service.resolve_alert(alert_id):
        return jsonify({"id": alert_id, "resolved": True})
    return jsonify({"error": "Alerte introuvable"}), 404


@bp.post("/api/v1/alert-rules")
def create_alert_rule():
    from flask import request
    from services import alert_service

    payload = request.get_json(silent=True) or {}
    if not payload.get("name") or not payload.get("query"):
        return jsonify({"error": "name et query requis"}), 400
    return jsonify({"id": alert_service.create_rule(payload)}), 201


@bp.patch("/api/v1/alert-rules/<name>")
def toggle_alert_rule(name):
    from flask import request
    from services import alert_service

    active = bool((request.get_json(silent=True) or {}).get("active", True))
    changed = alert_service.toggle_rule(name, active)
    return jsonify({"name": name, "active": active, "modified": changed})


@bp.get("/api/v1/live/stats")
def live_stats():
    try:
        from services import redis_client
        count = redis_client.get_client().get("live:count") or 0
        return jsonify({"logs_pushed": int(count), "interval_seconds": 2})
    except Exception:
        return jsonify({"logs_pushed": 0, "interval_seconds": 2})
