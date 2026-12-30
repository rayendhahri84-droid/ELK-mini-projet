"""Search route: cached Elasticsearch query with filters and history."""
from flask import Blueprint, jsonify, request

from services import es_client, mongo_client, redis_client

bp = Blueprint("search", __name__)


@bp.get("/api/v1/suggest")
def suggest():
    q = request.args.get("q", "").strip()
    if len(q) < 2:
        return jsonify([])
    try:
        return jsonify(es_client.suggest(q))
    except Exception:
        return jsonify([])


@bp.get("/api/v1/logs")
def search_logs():
    params = {
        "q": request.args.get("q"),
        "level": request.args.get("level"),
        "service": request.args.get("service"),
        "date_from": request.args.get("from"),
        "date_to": request.args.get("to"),
        "page": int(request.args.get("page", 1)),
        "size": min(int(request.args.get("size", 50)), 100),
    }

    key = es_client.cache_key(**params)
    try:
        result = redis_client.cached_search(key, lambda: es_client.search_logs(**params))
        mongo_client.save_search("local", params["q"], params, result["total"])
    except Exception as exc:
        # The UI still works when backing services are not running locally.
        result = {"total": 0, "page": params["page"], "size": params["size"], "results": [],
                  "warning": f"Services indisponibles : {exc}"}
    return jsonify(result)
