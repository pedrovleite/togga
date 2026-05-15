#!/bin/bash
# Story 4.4: re-activar delta-only após rollback.
#
# Define `DELTA_ONLY_ENABLED=1` no `.env` de prod e reinicia api.
# Crawler retoma delta-only automaticamente no próximo cron tick.
# `crawl_cursor.last_start` foi preservado durante o rollback, portanto
# os spiders continuam exactamente onde estavam.
#
# Uso (na VPS):
#     sudo /opt/togga/scripts/enable-delta-only.sh

set -euo pipefail

REPO=/opt/togga
ENV_FILE="$REPO/.env"

if [ ! -f "$ENV_FILE" ]; then
    echo "ERRO: $ENV_FILE não existe." >&2
    exit 1
fi

cd "$REPO"

if grep -q "^DELTA_ONLY_ENABLED=" "$ENV_FILE"; then
    sed -i 's/^DELTA_ONLY_ENABLED=.*/DELTA_ONLY_ENABLED=1/' "$ENV_FILE"
else
    echo "DELTA_ONLY_ENABLED=1" >> "$ENV_FILE"
fi

echo "→ .env updated: DELTA_ONLY_ENABLED=1"
grep "^DELTA_ONLY_ENABLED=" "$ENV_FILE"

echo
echo "→ restarting api"
docker compose -f docker-compose.prod.yml up -d api

echo
echo "✅ Delta-only reactivado. Spiders voltam a delta no próximo cron tick."
