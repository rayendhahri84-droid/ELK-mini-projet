"""Module ML — page /ml et API de detection d'anomalies en temps reel."""
from flask import Blueprint, jsonify, render_template, request

from services import ml_service

bp = Blueprint("ml", __name__)


@bp.get("/ml")
def page():
    return render_template("ml.html")


@bp.get("/api/v1/ml/stats")
def stats():
    try:
        return jsonify(ml_service.stats())
    except Exception as exc:
        return jsonify({"error": f"Elasticsearch indisponible : {exc}",
                        "scored": 0, "anomalies": 0, "anomaly_rate": 0,
                        "pending": 0, "model": {"trained": False}}), 200


@bp.get("/api/v1/ml/logs")
def logs():
    only_anomalies = request.args.get("only_anomalies") in ("1", "true", "yes")
    try:
        size = min(max(int(request.args.get("size", 25)), 1), 100)
    except (TypeError, ValueError):
        size = 25
    try:
        return jsonify(ml_service.latest_predictions(size=size, only_anomalies=only_anomalies))
    except Exception as exc:
        return jsonify({"error": f"Elasticsearch indisponible : {exc}", "results": []}), 200


@bp.post("/api/v1/ml/train")
def train():
    try:
        return jsonify(ml_service.train_locked())
    except Exception as exc:
        return jsonify({"trained": False, "error": str(exc)}), 200
