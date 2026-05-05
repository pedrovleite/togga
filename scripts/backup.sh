#!/bin/bash
# Daily Postgres backup. Keeps the last 7 days, gzipped.
# Run via cron: 0 4 * * * /opt/togga/scripts/backup.sh
set -euo pipefail

BACKUP_DIR=/var/backups/togga
COMPOSE_FILE=/opt/togga/docker-compose.prod.yml
RETENTION_DAYS=7

mkdir -p "$BACKUP_DIR"

STAMP=$(date +%Y%m%d_%H%M)
OUT="$BACKUP_DIR/togga_${STAMP}.sql.gz"

docker compose -f "$COMPOSE_FILE" exec -T db \
    pg_dump -U postgres --no-owner --clean --if-exists togga \
    | gzip > "$OUT"

# Drop empty/failed dumps
if [ ! -s "$OUT" ]; then
    rm -f "$OUT"
    echo "[backup] FAIL: dump produced empty file" >&2
    exit 1
fi

# Retention
find "$BACKUP_DIR" -name 'togga_*.sql.gz' -mtime +$RETENTION_DAYS -delete

echo "[backup] OK: $OUT ($(du -h "$OUT" | cut -f1))"
