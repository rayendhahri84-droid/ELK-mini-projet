"""Upload route: validate, preview, store in watched folder and register metadata."""
import io
import json
import re
from pathlib import Path

from flask import Blueprint, jsonify, request

from config import MAX_UPLOAD_MB, WATCHED_FOLDER
from services import log_parser, mongo_client

bp = Blueprint("upload", __name__)
ALLOWED = {".csv", ".json", ".txt"}
PAN_RE = re.compile(r"\b(?:\d[ -]*?){13,19}\b")


def _to_ndjson(text):
    """Convert a JSON array (or object) into one JSON document per line."""
    try:
        data = json.loads(text)
    except (ValueError, TypeError):
        return text
    if isinstance(data, list):
        return "\n".join(json.dumps(item, ensure_ascii=False) for item in data) + "\n"
    if isinstance(data, dict):
        return json.dumps(data, ensure_ascii=False) + "\n"
    return text


@bp.post("/api/v1/upload")
def upload():
    file = request.files.get("file")
    if not file or not file.filename:
        return jsonify({"error": "Aucun fichier fourni"}), 400

    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED:
        return jsonify({"error": f"Extension non autorisee : {ext}"}), 400

    content = file.read()
    if len(content) > MAX_UPLOAD_MB * 1024 * 1024:
        return jsonify({"error": f"Fichier trop volumineux (max {MAX_UPLOAD_MB} Mo)"}), 413
    if not content:
        return jsonify({"error": "Fichier vide"}), 400

    text = content.decode("utf-8", errors="replace")
    clean_text = PAN_RE.sub("[MASKED_PAN]", text)
    preview = clean_text.splitlines()[:10]

    # Logstash (codec json) lit un objet JSON par ligne : on convertit les
    # tableaux JSON en NDJSON pour que chaque event soit indexe.
    if ext == ".json":
        clean_text = _to_ndjson(clean_text)

    watched = Path(WATCHED_FOLDER)
    watched.mkdir(parents=True, exist_ok=True)
    target = watched / Path(file.filename).name
    target.write_text(clean_text, encoding="utf-8")

    # Enregistrement MongoDB : metadonnees du fichier puis chaque log
    # (texte deja masque PCI-DSS). Elasticsearch reste alimente par Logstash.
    log_count, error_count, status, mongo_warning = 0, 0, "uploaded", None
    try:
        file_id = str(mongo_client.save_file_metadata(
            name=file.filename,
            size_bytes=len(content),
            fmt=ext.lstrip("."),
            path=str(target),
        ))
    except Exception as exc:  # MongoDB indisponible en developpement local
        file_id = "local-only"
        mongo_warning = f"MongoDB indisponible : {exc}"
        print(mongo_warning, flush=True)

    if file_id != "local-only":
        try:
            docs, error_count = log_parser.parse(clean_text, ext)
            log_count = mongo_client.save_logs(file_id, docs)
            status = "stored"
        except log_parser.ParseError as exc:
            status, mongo_warning = "error", str(exc)
        except Exception as exc:
            status, mongo_warning = "error", f"Enregistrement des logs echoue : {exc}"
        try:
            mongo_client.update_file(file_id, status=status, log_count=log_count,
                                     error_count=error_count)
        except Exception as exc:
            print(f"Mise a jour du fichier impossible : {exc}", flush=True)

    body = {
        "file_id": file_id,
        "name": file.filename,
        "size_bytes": len(content),
        "status": status,
        "log_count": log_count,
        "error_count": error_count,
        "preview": preview,
    }
    if mongo_warning:
        body["warning"] = mongo_warning
    return jsonify(body), 202
