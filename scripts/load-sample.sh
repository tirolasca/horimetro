#!/usr/bin/env sh
# Carrega os CSVs de exemplo na API (padrão: http://localhost:8000).
API="${API_URL:-http://localhost:8000}"
DIR="$(dirname "$0")/../sample-data"

echo "Importando orçamento..."
curl -fsS -F "file=@$DIR/orcamento.csv" "$API/import/budgets"; echo
echo "Importando apontamentos..."
curl -fsS -F "file=@$DIR/apontamentos.csv" "$API/import/time-entries"; echo
