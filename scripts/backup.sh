#!/bin/bash
# Daily Postgres backup. Keeps the last 7 days, gzipped.
# Run via cron: 0 4 * * * /opt/togga/scripts/backup.sh
set -euo pipefail

BACKUP_DIR=/var/backups/togga
COMPOSE_FILE=/opt/togga/docker-compose.prod.yml
RETENTION_DAYS=7

HC_URL="${HC_PING_URL:-}"
[ -n "$HC_URL" ] && curl -fsS -m 10 --retry 3 -o /dev/null "$HC_URL/start" || true
trap '_rc=$?; [ -n "$HC_URL" ] && curl -fsS -m 10 --retry 3 -o /dev/null "$HC_URL/$_rc" || true' EXIT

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

# Sensitive content (password hashes, session tokens, user emails,
# private notes) — keep readable by root only.
chmod 600 "$OUT"

# Retention
find "$BACKUP_DIR" -name 'togga_*.sql.gz' -mtime +$RETENTION_DAYS -delete

SIZE_BYTES=$(stat -c%s "$OUT")
SIZE_HUMAN=$(du -h "$OUT" | cut -f1)
echo "[backup] OK: $OUT ($SIZE_HUMAN)"

# Audit log entry (system event, admin_id NULL)
docker compose -f "$COMPOSE_FILE" exec -T db psql -U postgres -d togga -c \
  "INSERT INTO admin_audit_log (admin_id, acao, detalhes) VALUES (NULL, 'system_backup', '{\"file\": \"$(basename "$OUT")\", \"size_bytes\": $SIZE_BYTES}'::jsonb);" \
  > /dev/null 2>&1 || true
