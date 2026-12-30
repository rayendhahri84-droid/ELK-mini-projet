#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CERTS="$ROOT/certs"
mkdir -p "$CERTS"

if [ -f "$CERTS/es.crt" ] && [ -f "$CERTS/es.key" ] && [ -f "$CERTS/ca.crt" ]; then
  echo "Certificats déjà présents dans $CERTS"
  exit 0
fi

openssl req -x509 -newkey rsa:2048 -nodes -days 3650 \
  -keyout "$CERTS/ca.key" -out "$CERTS/ca.crt" -subj "/CN=ELK Mini Project CA"

openssl req -newkey rsa:2048 -nodes \
  -keyout "$CERTS/es.key" -out "$CERTS/es.csr" -subj "/CN=elasticsearch"

printf 'subjectAltName=DNS:elasticsearch,DNS:localhost,IP:127.0.0.1\nextendedKeyUsage=serverAuth\n' \
  > "$CERTS/es.ext"

openssl x509 -req -in "$CERTS/es.csr" -CA "$CERTS/ca.crt" -CAkey "$CERTS/ca.key" \
  -CAcreateserial -out "$CERTS/es.crt" -days 3650 -extfile "$CERTS/es.ext"

chmod 644 "$CERTS/ca.crt" "$CERTS/es.crt" "$CERTS/es.key"
chmod 600 "$CERTS/ca.key"
rm -f "$CERTS/es.csr" "$CERTS/es.srl"

echo "Certificats générés dans $CERTS"
