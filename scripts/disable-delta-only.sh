#!/bin/bash
# Story 4.4: kill-switch para delta-only mode.
#
# Define `DELTA_ONLY_ENABLED=0` no `.env` de prod e reinicia api+frontend.
# Crawler é one-shot (corre via cron), portanto não precisa de restart —
# a próxima invocação lê a env nova directamente do `.env`.
#
# Importante: o cursor de cada spider (`crawl_cursor.last_start`) é
# preservado. Voltar a delta-only via `enable-delta-only.sh` retoma sem
# perder publicações.
#
# Uso (na VPS):
#     sudo /opt/togga/scripts/disable-delta-only.sh
#
# Verificação:
#     curl -s -H "Cookie: ..." https://togga.pt/admin/crawler-status | jq .delta_only_enabled
#     (esperado: false)

set -euo pipefail

REPO=/opt/togga
ENV_FILE="$REPO/.env"

if [ ! -f "$ENV_FILE" ]; then
    echo "ERRO: $ENV_FILE não existe." >&2
    exit 1
fi

cd "$REPO"

# Remover linha antiga (se existir) e adicionar `=0`. Garante idempotência
# mesmo que o admin tenha corrido enable/disable várias vezes.
if grep -q "^DELTA_ONLY_ENABLED=" "$ENV_FILE"; then
    sed -i 's/^DELTA_ONLY_ENABLED=.*/DELTA_ONLY_ENABLED=0/' "$ENV_FILE"
else
    echo "DELTA_ONLY_ENABLED=0" >> "$ENV_FILE"
fi

echo "→ .env updated: DELTA_ONLY_ENABLED=0"
grep "^DELTA_ONLY_ENABLED=" "$ENV_FILE"

echo
echo "→ restarting api (frontend não usa a flag, fica)"
docker compose -f docker-compose.prod.yml up -d api

echo
echo "✅ Delta-only desactivado. Spiders voltam a backfill clássico no próximo cron tick."
echo "   Para reverter: sudo /opt/togga/scripts/enable-delta-only.sh"
