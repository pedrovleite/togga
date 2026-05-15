#!/bin/bash
# Story 4.4: kill-switch para delta-only mode.
#
# Define `DELTA_ONLY_ENABLED=0` no `.env` de prod e reinicia o api.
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

# Early-exit se já está no estado pretendido — evita restart desnecessário
# do api que cortaria as sessions web por uns segundos.
if grep -q "^DELTA_ONLY_ENABLED=0\b" "$ENV_FILE"; then
    echo "ℹ️  Delta-only já estava desactivado (.env tem DELTA_ONLY_ENABLED=0)."
    echo "    Para confirmar que o container está coerente, verifica:"
    echo "    curl -s -H \"Cookie: …\" https://togga.pt/admin/crawler-status | jq .delta_only_enabled"
    exit 0
fi

# Substituir a linha (se existir) ou adicionar `=0` no fim.
if grep -q "^DELTA_ONLY_ENABLED=" "$ENV_FILE"; then
    sed -i 's/^DELTA_ONLY_ENABLED=.*/DELTA_ONLY_ENABLED=0/' "$ENV_FILE"
else
    echo "DELTA_ONLY_ENABLED=0" >> "$ENV_FILE"
fi

echo "→ .env updated: DELTA_ONLY_ENABLED=0"
grep "^DELTA_ONLY_ENABLED=" "$ENV_FILE"

# `--force-recreate` garante que a env interpolada (=0) entra no container
# mesmo que o compose não detecte diff na config. Sem isto, há cenários
# em que o api fica com a env antiga (=1) até reboot do host.
echo
echo "→ restarting api (force-recreate para apanhar a env nova)"
docker compose -f docker-compose.prod.yml up -d --force-recreate api

echo
echo "✅ Delta-only desactivado. Spiders voltam a backfill clássico no próximo cron tick."
echo "   Para reverter: sudo /opt/togga/scripts/enable-delta-only.sh"
