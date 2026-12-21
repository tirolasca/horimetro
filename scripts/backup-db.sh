#!/usr/bin/env sh
# Backup do PostgreSQL da stack de produção:  ./scripts/backup-db.sh  ->  backups/horimetro-AAAAMMDD-HHMM.sql.gz
set -e
mkdir -p backups
OUT="backups/horimetro-$(date +%Y%m%d-%H%M).sql.gz"
docker compose -f docker-compose.prod.yml exec -T db pg_dump -U horimetro horimetro | gzip > "$OUT"
echo "Backup salvo em $OUT"
