#!/bin/bash
# Delta update: cada spider apanha apenas as primeiras N páginas-índice
# (delta_pages=3 ≈ 300 acórdãos mais recentes por tribunal). Não toca
# no crawl_cursor — corre paralelo ao backfill noturno.
#
# Pensado para correr 3× ao dia (8h, 14h, 20h PT) para que acórdãos
# publicados durante o dia cheguem à Togga em <8h.
#
# Cron sugerido (em /etc/crontab ou crontab -e do root):
#   0 8,14,20 * * * /opt/togga/scripts/daily-update.sh >> /var/log/togga/delta.log 2>&1
set -e

LOG_DIR="${TOGGA_LOG_DIR:-/var/log/togga}"
mkdir -p "$LOG_DIR"
LOG_FILE="$LOG_DIR/delta-$(date +%Y-%m-%d).log"

log() { echo "$@" | tee -a "$LOG_FILE"; }

# Lock simples para evitar overlap com overnight ou outro delta-run.
LOCK="/var/lock/togga-delta.lock"
exec 9>"$LOCK"
if ! flock -n 9; then
    log "$(date) delta-update já em execução (lock $LOCK) — saindo."
    exit 0
fi

HC_URL="${HC_PING_URL:-}"
[ -n "$HC_URL" ] && curl -fsS -m 10 --retry 3 -o /dev/null "$HC_URL/start" || true
trap '_rc=$?; [ -n "$HC_URL" ] && curl -fsS -m 10 --retry 3 -o /dev/null "$HC_URL/$_rc" || true' EXIT

cd /opt/togga

# Pre-flight: probe ambos os servidores fonte. Sem isto, spiders gastam
# ~4min cada em retries silenciosos quando o server está down.
# Observado em 2026-05-11: DGSI esteve down 03:29–07:14 UTC; delta das
# 06:30 demorou 44min e disparou healthcheck por exceder grace.
#
# Tolerância parcial: se UM dos dois server falhar, ainda corremos os
# spiders do outro. Só skip clean se ambos down.
DGSI_URL="https://www.dgsi.pt/"
TC_URL="https://www.tribunalconstitucional.pt/"
DGSI_UP=1
TC_UP=1
if ! curl -fsS -m 15 -o /dev/null "$DGSI_URL"; then
    log "$(date) WARNING: DGSI inacessível ($DGSI_URL)"
    DGSI_UP=0
fi
if ! curl -fsS -m 15 -o /dev/null "$TC_URL"; then
    log "$(date) WARNING: tribunalconstitucional.pt inacessível ($TC_URL)"
    TC_UP=0
fi
if [ "$DGSI_UP" -eq 0 ] && [ "$TC_UP" -eq 0 ]; then
    log "=== $(date) Ambos os servers fonte inacessíveis — delta skipped ==="
    exit 0
fi

# Build SPIDERS dinamicamente com base nos servers up.
SPIDERS=()
if [ "$DGSI_UP" -eq 1 ]; then
    SPIDERS+=(stj sta tc tcon trl trp trc trg tre tcas tcan)
fi
if [ "$TC_UP" -eq 1 ]; then
    SPIDERS+=(tc_official)
fi
log "=== $(date) Spiders a correr: ${SPIDERS[*]} (DGSI_UP=$DGSI_UP TC_UP=$TC_UP) ==="
DELTA_PAGES="${DELTA_PAGES:-3}"
START=$(date +%s)

COUNT_BEFORE=$(docker compose -f docker-compose.prod.yml exec -T db psql -U postgres -d togga -t -A -c "SELECT COUNT(*) FROM acordaos;" | tr -d '[:space:]')

log "=== mode: daily-update (top of index only, delta_pages=$DELTA_PAGES) ==="
log "=== $(date) Delta update (delta_pages=$DELTA_PAGES, db: $COUNT_BEFORE) | log: $LOG_FILE ==="

for s in "${SPIDERS[@]}"; do
  log "--- $(date) $s (delta_pages=$DELTA_PAGES) ---"
  docker compose -f docker-compose.prod.yml --profile crawl run --rm crawler \
    scrapy crawl "$s" -a "delta_pages=$DELTA_PAGES" \
    2>&1 | tee -a "$LOG_FILE" | grep -E 'item_scraped_count|finish_reason|Failed to process|Traceback' || true
done

log "=== $(date) Re-indexing Meilisearch (incremental) ==="
docker compose -f docker-compose.prod.yml --profile crawl run --rm crawler \
  python -m scripts.index_meilisearch 2>&1 | tee -a "$LOG_FILE" | tail -10 || true

ELAPSED=$(( $(date +%s) - START ))
COUNT_AFTER=$(docker compose -f docker-compose.prod.yml exec -T db psql -U postgres -d togga -t -A -c "SELECT COUNT(*) FROM acordaos;" | tr -d '[:space:]')
NOVOS=$(( COUNT_AFTER - COUNT_BEFORE ))
log "=== $(date) DONE — total ${ELAPSED}s ($((ELAPSED/60)) min), +${NOVOS} novos ==="

docker compose -f docker-compose.prod.yml exec -T db psql -U postgres -d togga -c \
  "INSERT INTO admin_audit_log (admin_id, acao, detalhes) VALUES (NULL, 'system_delta_update', '{\"duracao_seg\": $ELAPSED, \"novos\": $NOVOS, \"total\": $COUNT_AFTER, \"delta_pages\": $DELTA_PAGES}'::jsonb);" \
  > /dev/null 2>&1 || true

# Rotação 30 dias
find "$LOG_DIR" -name 'delta-*.log' -mtime +30 -delete 2>/dev/null || true
