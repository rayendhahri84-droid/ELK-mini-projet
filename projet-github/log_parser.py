"""Transforme le contenu d'un fichier uploade en documents de logs.

Utilise par la route d'upload (enregistrement MongoDB) et par
scripts/import_to_mongo.py. Les regles suivent l'analyse fonctionnelle :
- CSV : colonnes @timestamp, level, service, message obligatoires ;
- JSON : objet, tableau d'objets ou NDJSON (un objet par ligne) ;
- TXT : une ligne = un log generique ;
- une ligne invalide est ignoree et comptee dans error_count.
"""
import csv
import io
import json
from datetime import datetime, timezone

REQUIRED_CSV_COLUMNS = {"@timestamp", "level", "service", "message"}
FLOAT_FIELDS = ("amount", "fraud_score")
INT_FIELDS = ("status_code", "response_time_ms")


class ParseError(ValueError):
    """Le fichier entier est inutilisable (colonnes manquantes, JSON invalide...)."""


def parse_timestamp(value):
    """Convertit une date ISO 8601 (ou epoch ms) en datetime UTC, sinon None."""
    if value in (None, ""):
        return None
    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(value / 1000, tz=timezone.utc)
    text = str(value).strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _clean_key(key):
    # MongoDB refuse les cles qui commencent par "$" ; on evite aussi les points.
    key = str(key).strip().replace(".", "_")
    return "_" + key[1:] if key.startswith("$") else key


def normalize(record):
    """Nettoie un log : types numeriques, date, valeurs vides supprimees."""
    doc = {}
    for key, value in record.items():
        if key is None or value is None or value == "":
            continue
        doc[_clean_key(key)] = value
    for field in FLOAT_FIELDS:
        if field in doc:
            try:
                doc[field] = float(doc[field])
            except (TypeError, ValueError):
                doc.pop(field)
    for field in INT_FIELDS:
        if field in doc:
            try:
                doc[field] = int(float(doc[field]))
            except (TypeError, ValueError):
                doc.pop(field)
    raw_ts = doc.pop("@timestamp", None) or doc.pop("timestamp", None)
    doc["timestamp"] = parse_timestamp(raw_ts) or datetime.now(timezone.utc)
    if "level" in doc:
        doc["level"] = str(doc["level"]).upper()
    return doc


def _parse_csv(text):
    reader = csv.DictReader(io.StringIO(text))
    columns = {c.strip() for c in (reader.fieldnames or []) if c}
    missing = REQUIRED_CSV_COLUMNS - columns
    if missing:
        raise ParseError(f"Colonnes CSV manquantes : {', '.join(sorted(missing))}")
    docs, errors = [], 0
    for row in reader:
        # Ligne avec trop de colonnes (cle None) ou date illisible -> invalide.
        if None in row or not parse_timestamp(row.get("@timestamp")):
            errors += 1
            continue
        docs.append(normalize(row))
    return docs, errors


def _parse_json(text):
    stripped = text.strip()
    if not stripped:
        return [], 0
    try:
        data = json.loads(stripped)
    except ValueError:
        data = None
    if isinstance(data, dict):
        return [normalize(data)], 0
    if isinstance(data, list):
        docs = [normalize(item) for item in data if isinstance(item, dict)]
        return docs, len(data) - len(docs)
    # NDJSON : un objet par ligne.
    docs, errors = [], 0
    for line in stripped.splitlines():
        if not line.strip():
            continue
        try:
            item = json.loads(line)
        except ValueError:
            errors += 1
            continue
        if isinstance(item, dict):
            docs.append(normalize(item))
        else:
            errors += 1
    if not docs and errors:
        raise ParseError("JSON invalide : ni objet, ni tableau d'objets, ni NDJSON")
    return docs, errors


def _parse_txt(text):
    now = datetime.now(timezone.utc)
    docs = [{"timestamp": now, "level": "INFO", "service": "upload",
             "log_type": "generic", "message": line}
            for line in text.splitlines() if line.strip()]
    return docs, 0


def parse(text, fmt):
    """Retourne (documents, nombre_de_lignes_invalides) pour csv/json/txt."""
    fmt = fmt.lower().lstrip(".")
    if fmt == "csv":
        return _parse_csv(text)
    if fmt == "json":
        return _parse_json(text)
    return _parse_txt(text)
