#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
set -a
# shellcheck disable=SC1091
source "$ROOT/.env"
set +a

KIBANA="${KIBANA_HOST:-http://localhost:5601}"
ES="https://localhost:9200"
ELASTIC_PASS="${ELASTIC_PASSWORD:-changer_moi}"
KIBANA_PASS="${KIBANA_SYSTEM_PASSWORD:-changer_moi_kibana}"
AUTH=(-u "elastic:$ELASTIC_PASS")

echo "Attente d'Elasticsearch..."
until [ "$(curl -ks -o /dev/null -w '%{http_code}' "${AUTH[@]}" "$ES/_cluster/health")" = "200" ]; do
  sleep 5
done

echo "Initialisation du mot de passe kibana_system..."
curl -ks "${AUTH[@]}" -X POST "$ES/_security/user/kibana_system/_password" \
  -H "Content-Type: application/json" \
  -d "{\"password\":\"$KIBANA_PASS\"}" >/dev/null

echo "Attente de Kibana..."
until [ "$(curl -s -o /dev/null -w '%{http_code}' "${AUTH[@]}" "$KIBANA/api/status")" = "200" ]; do
  sleep 5
done
echo "Kibana est prêt."

echo "Vérification de l'index..."
if ! curl -ks "${AUTH[@]}" "$ES/_cat/indices" | grep -q "logs-"; then
  echo "Attention : aucun index logs-* pour l'instant. Le data view sera créé mais Discover sera vide."
fi

echo "Création du data view..."
RESPONSE=$(curl -s "${AUTH[@]}" -X POST "$KIBANA/api/data_views/data_view" \
  -H "kbn-xsrf: true" \
  -H "Content-Type: application/json" \
  -d '{"override":true,"data_view":{"id":"logs-*","title":"logs-*","name":"logs-*","timeFieldName":"@timestamp"}}')

if echo "$RESPONSE" | grep -q '"title":"logs-\*"'; then
  echo "Data view créé : logs-*"
  echo "Import du dashboard..."
  IMPORT=$(curl -s "${AUTH[@]}" -X POST "$KIBANA/api/saved_objects/_import?overwrite=true" \
    -H "kbn-xsrf: true" \
    -F "file=@$ROOT/kibana/dashboard.ndjson")
  if echo "$IMPORT" | grep -q '"success":true'; then
    echo "Dashboard importé : ELK Commerce"
    echo "Ouvre : $KIBANA/app/dashboards#/view/elk-commerce"
  else
    echo "Erreur import dashboard :"
    echo "$IMPORT"
    exit 1
  fi
else
  echo "Erreur :"
  echo "$RESPONSE"
  exit 1
fi
