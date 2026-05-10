#!/bin/bash
# Backfill noturno paralelo: corre até MAX_PARALLEL spiders em
# simultâneo, cada um a retomar do crawl_cursor (Story 11.1).
# Cada spider mantém o seu DOWNLOAD_DELAY=2s independente; soma
# global no DGSI = MAX_PARALLEL × 0.5 req/s ≈ 1.5 req/s a 3 paralelos.
#
# Ramp recomendado: 1 noite com MAX_PARALLEL=2 antes de subir a 3.
# Em emergência: `MAX_PARALLEL=1 ./scripts/overnight-crawl.sh`
#
# Cron: 0 22 * * * /opt/togga/scripts/overnight-crawl.sh
set -e

LOG_DIR="${TOGGA_LOG_DIR:-/var/log/togga}"
mkdir -p "$LOG_DIR"
LOG_FILE="$LOG_DIR/overnight-$(date +%Y-%m-%d).log"

log() { echo "$@" | tee -a "$LOG_FILE"; }

HC_URL="${HC_PING_URL:-}"
[ -n "$HC_URL" ] && curl -fsS -m 10 --retry 3 -o /dev/null "$HC_URL/start" || true
trap '_rc=$?; [ -n "$HC_URL" ] && curl -fsS -m 10 --retry 3 -o /dev/null "$HC_URL/$_rc" || true' EXIT

cd /opt/togga

SPIDERS=(stj sta tc tcon trl trp trc trg tre tcas tcan)
MAX_PARALLEL="${MAX_PARALLEL:-2}"

# Janela 22h–06h. Spiders devem terminar antes mas damos hard-stop.
NOW=$(date +%s)
END=$(date -d "tomorrow 06:00" +%s)
TOTAL=$((END - NOW))

START=$(date +%s)
COUNT_BEFORE=$(docker compose -f docker-compose.prod.yml exec -T db psql -U postgres -d togga -t -A -c "SELECT COUNT(*) FROM acordaos;" | tr -d '[:space:]')

log "=== $(date) Overnight crawl: ${TOTAL}s ($((TOTAL/60)) min) | parallel=$MAX_PARALLEL | db: $COUNT_BEFORE | log: $LOG_FILE ==="

# Run a single spider with cursor-aware backfill mode.
# Cursor (Story 11.1) tracks where each spider stopped; the spider
# auto-stops when the index is exhausted (resets cursor to 1) or
# when CLOSESPIDER_TIMEOUT hits the global window edge.
run_spider() {
    local s=$1
    local timeout=$(( END - $(date +%s) ))
    if [ $timeout -le 60 ]; then
        log "--- $(date) $s skipped (no time left in window) ---"
        return 0
    fi

    local container="togga-overnight-$s-$(date +%s)"
    log "--- $(date) $s (timeout ${timeout}s ≈ $((timeout/60)) min) ---"
    docker compose -f docker-compose.prod.yml --profile crawl run --rm \
        --name "$container" crawler \
        scrapy crawl "$s" \
        -s CLOSESPIDER_TIMEOUT=$timeout \
        2>&1 | tee -a "$LOG_FILE" | grep -E 'item_scraped_count|finish_reason|Failed to process|Traceback|cursor persisted|^[A-Za-z][A-Za-z.]*Error' || true
}

# Parallel scheduler with bash `wait -n` — keep up to MAX_PARALLEL
# spiders running concurrently.
running=0
for s in "${SPIDERS[@]}"; do
    while [ "$running" -ge "$MAX_PARALLEL" ]; do
        wait -n || true
        running=$((running - 1))
    done
    run_spider "$s" &
    running=$((running + 1))
    # Small stagger so they don't all hit the index page at the same instant.
    sleep 5
done

# Drain remaining
wait

log "=== $(date) Re-indexing Meilisearch (incremental) ==="
docker compose -f docker-compose.prod.yml --profile crawl run --rm crawler \
    python -m scripts.index_meilisearch 2>&1 | tee -a "$LOG_FILE" | tail -10 || true

ELAPSED=$(( $(date +%s) - START ))
COUNT_AFTER=$(docker compose -f docker-compose.prod.yml exec -T db psql -U postgres -d togga -t -A -c "SELECT COUNT(*) FROM acordaos;" | tr -d '[:space:]')
NOVOS=$(( COUNT_AFTER - COUNT_BEFORE ))

log "=== $(date) DONE — total ${ELAPSED}s, +${NOVOS} novos (db: $COUNT_AFTER) ==="

docker compose -f docker-compose.prod.yml exec -T db psql -U postgres -d togga -c \
    "INSERT INTO admin_audit_log (admin_id, acao, detalhes) VALUES (NULL, 'system_overnight_crawl', '{\"duracao_seg\": $ELAPSED, \"novos\": $NOVOS, \"total\": $COUNT_AFTER, \"parallel\": $MAX_PARALLEL}'::jsonb);" \
    > /dev/null 2>&1 || true

# Rotação 30 dias
find "$LOG_DIR" -name 'overnight-*.log' -mtime +30 -delete 2>/dev/null || true
