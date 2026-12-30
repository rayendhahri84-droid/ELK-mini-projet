#!/usr/bin/env python3
"""Importe des fichiers de logs (CSV, JSON, TXT) dans MongoDB.

Meme traitement que l'upload web : masquage des numeros de carte, une entree
dans la collection `files`, puis chaque log dans la collection `logs`.

Exemples :
  docker compose exec webapp python scripts/import_to_mongo.py data/logs_transactions.csv data/logs_events.json
  docker compose exec webapp python scripts/import_to_mongo.py --replace data/*.csv
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from routes.upload import PAN_RE  # noqa: E402
from services import log_parser, mongo_client  # noqa: E402


def import_file(path, replace=False):
    ext = path.suffix.lower()
    if ext not in (".csv", ".json", ".txt"):
        print(f"  ignore {path.name} : extension {ext} non geree")
        return 0
    db = mongo_client.get_db()
    if replace:
        for old in db.files.find({"name": path.name}, {"_id": 1}):
            removed = mongo_client.delete_file_logs(old["_id"])
            db.files.delete_one({"_id": old["_id"]})
            print(f"  ancien import de {path.name} supprime ({removed} logs)")

    raw = path.read_bytes()
    text = PAN_RE.sub("[MASKED_PAN]", raw.decode("utf-8", errors="replace"))
    file_id = mongo_client.save_file_metadata(
        name=path.name, size_bytes=len(raw), fmt=ext.lstrip("."), path=str(path.resolve()))
    try:
        docs, errors = log_parser.parse(text, ext)
        count = mongo_client.save_logs(file_id, docs)
    except log_parser.ParseError as exc:
        mongo_client.update_file(file_id, status="error")
        print(f"  ERREUR {path.name} : {exc}")
        return 0
    mongo_client.update_file(file_id, status="stored", log_count=count, error_count=errors)
    print(f"  {path.name} : {count} logs enregistres, {errors} lignes invalides (file_id={file_id})")
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("files", nargs="+", type=Path, help="fichiers a importer")
    parser.add_argument("--replace", action="store_true",
                        help="supprime d'abord un import precedent du meme nom de fichier")
    args = parser.parse_args()

    total = 0
    for path in args.files:
        if not path.is_file():
            print(f"  introuvable : {path}")
            continue
        total += import_file(path, replace=args.replace)
    print(f"Total : {total} logs dans MongoDB (base {mongo_client.MONGO_DB}, collection logs)")


if __name__ == "__main__":
    main()
