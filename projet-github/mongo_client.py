"""MongoDB helpers : metadonnees des fichiers, logs, historique des recherches."""
from datetime import datetime, timezone

from config import MONGO_DB, MONGO_URI

BATCH_SIZE = 1000
_client = None
_indexes_ready = False


def get_db():
    """Un seul MongoClient par processus (il gere lui-meme son pool de connexions)."""
    global _client
    if _client is None:
        from pymongo import MongoClient

        _client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=3000)
    return _client[MONGO_DB]


def ensure_indexes():
    """Index utiles aux filtres de l'API /api/v1/mongo/logs (idempotent)."""
    from pymongo import ASCENDING, DESCENDING

    logs = get_db().logs
    logs.create_index([("file_ref", ASCENDING), ("timestamp", DESCENDING)])
    logs.create_index([("level", ASCENDING), ("timestamp", DESCENDING)])
    logs.create_index([("service", ASCENDING), ("timestamp", DESCENDING)])
    logs.create_index([("timestamp", DESCENDING)])


def save_file_metadata(name, size_bytes, fmt, path, status="uploaded"):
    doc = {
        "name": name,
        "upload_date": datetime.now(timezone.utc),
        "size_bytes": size_bytes,
        "format": fmt,
        "status": status,
        "log_count": 0,
        "error_count": 0,
        "uploaded_by": "local",
        "watched_path": path,
    }
    return get_db().files.insert_one(doc).inserted_id


def update_file(file_id, **fields):
    from bson import ObjectId

    return get_db().files.update_one({"_id": ObjectId(str(file_id))}, {"$set": fields}).modified_count


def save_logs(file_id, docs):
    """Insere les logs d'un fichier par lots ; retourne le nombre insere.

    Chaque log garde une reference vers son fichier (`file_ref`, ObjectId de la
    collection files) ; le champ metier `file_id` du CSV, s'il existe, est conserve.
    """
    from bson import ObjectId

    global _indexes_ready
    if not _indexes_ready:
        ensure_indexes()
        _indexes_ready = True
    ref = ObjectId(str(file_id)) if file_id is not None else None
    collection = get_db().logs
    inserted = 0
    batch = []
    for doc in docs:
        item = dict(doc)
        if ref is not None:
            item["file_ref"] = ref
        batch.append(item)
        if len(batch) >= BATCH_SIZE:
            inserted += len(collection.insert_many(batch, ordered=False).inserted_ids)
            batch = []
    if batch:
        inserted += len(collection.insert_many(batch, ordered=False).inserted_ids)
    return inserted


def _serialize_log(doc):
    doc["id"] = str(doc.pop("_id"))
    if doc.get("file_ref") is not None:
        doc["file_ref"] = str(doc["file_ref"])
    return doc


def list_logs(file_id=None, level=None, service=None, q=None, page=1, size=50):
    from bson import ObjectId

    flt = {}
    if file_id:
        flt["file_ref"] = ObjectId(str(file_id))
    if level:
        flt["level"] = level.upper()
    if service:
        flt["service"] = service
    if q:
        import re

        flt["message"] = {"$regex": re.escape(q), "$options": "i"}
    collection = get_db().logs
    total = collection.count_documents(flt)
    cursor = (collection.find(flt).sort("timestamp", -1)
              .skip((page - 1) * size).limit(size))
    return {"total": total, "page": page, "size": size,
            "results": [_serialize_log(d) for d in cursor]}


def delete_file_logs(file_id):
    from bson import ObjectId

    return get_db().logs.delete_many({"file_ref": ObjectId(str(file_id))}).deleted_count


def count_files():
    return get_db().files.count_documents({})


def list_files(limit=50):
    docs = get_db().files.find({}).sort("upload_date", -1).limit(limit)
    result = []
    for doc in docs:
        doc["id"] = str(doc.pop("_id"))
        result.append(doc)
    return result


def save_search(user, query, filters, nb_results):
    doc = {
        "user": user,
        "query": query,
        "filters": filters,
        "nb_results": nb_results,
        "created_at": datetime.now(timezone.utc),
    }
    return get_db().searches.insert_one(doc).inserted_id


def list_searches(user=None, limit=50):
    flt = {"user": user} if user else {}
    docs = get_db().searches.find(flt, {"_id": 0}).sort("created_at", -1).limit(limit)
    return list(docs)
