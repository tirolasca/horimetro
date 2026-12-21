#!/usr/bin/env sh
# Carrega os CSVs de exemplo na API.
#   HORIMETRO_EMAIL=admin@horimetro.local HORIMETRO_PASSWORD=horimetro-dev-123 ./scripts/load-sample.sh
# (esses são os dados de desenvolvimento do docker-compose.yml)
set -e
API="${API_URL:-http://localhost:8000}"
EMAIL="${HORIMETRO_EMAIL:-admin@horimetro.local}"
PASSWORD="${HORIMETRO_PASSWORD:-horimetro-dev-123}"
DIR="$(dirname "$0")/../sample-data"

TOKEN=$(curl -fsS -H 'Content-Type: application/json' \
  -d "{\"email\":\"$EMAIL\",\"password\":\"$PASSWORD\"}" "$API/auth/login" \
  | sed -n 's/.*"access_token":"\([^"]*\)".*/\1/p')
[ -n "$TOKEN" ] || { echo "Falha no login"; exit 1; }

echo "Importando orçamento..."
curl -fsS -H "Authorization: Bearer $TOKEN" -F "file=@$DIR/orcamento.csv" "$API/import/budgets"; echo
echo "Importando apontamentos..."
curl -fsS -H "Authorization: Bearer $TOKEN" -F "file=@$DIR/apontamentos.csv" "$API/import/time-entries"; echo
