#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
set -a
# shellcheck disable=SC1091
source "$ROOT/.env"
set +a
ES="https://localhost:9200"
KIBANA="${KIBANA_HOST:-http://localhost:5601}"
ELASTIC_PASS="${ELASTIC_PASSWORD:-changer_moi}"
COUNT="${1:-200}"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

echo "Génération de $COUNT logs..."
python3 "$ROOT/scripts/generate_logs.py" -n "$COUNT" -o "$TMP"

python3 - "$TMP/logs_events.json" "$TMP/bulk.ndjson" <<'PY'
import json
import sys
from datetime import datetime, timedelta, timezone

source, target = sys.argv[1], sys.argv[2]
rows = json.load(open(source, encoding="utf-8"))
now = datetime.now(timezone.utc)
index = "logs-" + now.strftime("%Y.%m.%d")

with open(target, "w", encoding="utf-8") as out:
    for i, row in enumerate(rows):
        row["@timestamp"] = (now - timedelta(seconds=i * 3)).isoformat().replace("+00:00", "Z")
        out.write(json.dumps({"index": {"_index": index}}) + "\n")
        out.write(json.dumps(row, ensure_ascii=False) + "\n")

print(index, len(rows))
PY

echo "Indexation dans Elasticsearch..."
RESULT=$(curl -ks -u "elastic:$ELASTIC_PASS" -X POST "$ES/_bulk" \
  -H "Content-Type: application/x-ndjson" --data-binary @"$TMP/bulk.ndjson")
if echo "$RESULT" | grep -q '"errors":true'; then
  echo "Erreur d'indexation :"
  echo "$RESULT"
  exit 1
fi

echo "Logs ingérés : $COUNT"
bash "$ROOT/setup-kibana.sh"
