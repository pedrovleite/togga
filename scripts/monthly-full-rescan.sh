#!/bin/bash
# Story 4.5 do PRD backfill-efficiency: failsafe mensal contra
# delta-only stale.
#
# Itera os 11 tribunais DGSI com:
#   - `MONTHLY_RESCAN=1` env  → pipeline flagar `last_changed_in_rescan`
#   - `start_from=1`          → cursor override, arranca em 1
#   - `force_backfill=true`   → ignora had_full_pass
#   - `two_phase=false`       → só Phase continue (sem Phase delta
#                                redundante já que start_from=1)
#
# Custo: 11 spiders × ~30min com DOWNLOAD_DELAY=1s → ~5-6h sequencial.
# Roda no 1º dia do mês 02h00 UTC. Lock próprio + gate vs overnight.
# Disponível também manualmente: `sudo /opt/togga/scripts/monthly-full-rescan.sh`.
#
# Cursor não é resetado: `_persist_cursor` usa `max(_max_start_seen,
# prev_last_start)`. Após este run, a próxima daily-update / overnight
# normal retoma onde estava.

set -e

LOG_DIR="${TOGGA_LOG_DIR:-/var/log/togga}"
mkdir -p "$LOG_DIR"
LOG_FILE="$LOG_DIR/monthly-rescan-$(date +%Y-%m).log"

log() { echo "$(date +'%Y-%m-%d %H:%M:%S') $*" | tee -a "$LOG_FILE"; }

# Lock dedicado, separado dos outros crons.
LOCK="/var/lock/togga-monthly-rescan.lock"
exec 9>"$LOCK"
if ! flock -n 9; then
    log "another monthly-rescan running — exit"
    exit 0
fi

# Gate vs overnight (mesma lógica que Story 5.5).
if [ "${MONTHLY_RESCAN_FORCE:-0}" != "1" ]; then
    OVERNIGHT_RUNNING=$(docker ps --filter "name=togga-overnight-" --format '{{.Names}}' 2>/dev/null | head -1)
    if [ -n "$OVERNIGHT_RUNNING" ]; then
        log "skipped: overnight container running ($OVERNIGHT_RUNNING)"
        exit 0
    fi
fi

cd /opt/togga

SPIDERS=(sta stj trp trl trc trg tre tcas tcan tc tcon)

log "=== mode: monthly-full-rescan ==="
log "=== $(date) monthly full re-scan: ${#SPIDERS[@]} spiders | log: $LOG_FILE ==="

COUNT_BEFORE=$(docker compose -f docker-compose.prod.yml exec -T db \
    psql -U postgres -d togga -t -A -c "SELECT COUNT(*) FROM acordaos;" \
    | tr -d '[:space:]')
log "DB acordaos antes: $COUNT_BEFORE"

START_RUN=$(date +%s)

for s in "${SPIDERS[@]}"; do
    log "--- $(date) $s — start_from=1, force_backfill, MONTHLY_RESCAN=1 ---"
    START_S=$(date +%s)
    docker compose -f docker-compose.prod.yml --profile crawl run --rm \
        -e MONTHLY_RESCAN=1 \
        -e DELTA_ONLY_ENABLED=0 \
        crawler \
        scrapy crawl "$s" \
        -a start_from=1 \
        -a force_backfill=true \
        -a two_phase=false \
        2>&1 \
        | grep -vE 'ScrapyDeprecationWarning|\[py\.warnings\] WARNING' \
        | tee -a "$LOG_FILE" \
        | grep -E 'item_scraped_count|finish_reason|cursor persisted|run stats' || true
    ELAPSED=$(( $(date +%s) - START_S ))
    log "--- $(date) $s done in ${ELAPSED}s ---"
done

TOTAL=$(( $(date +%s) - START_RUN ))
COUNT_AFTER=$(docker compose -f docker-compose.prod.yml exec -T db \
    psql -U postgres -d togga -t -A -c "SELECT COUNT(*) FROM acordaos;" \
    | tr -d '[:space:]')
RECOVERED=$((COUNT_AFTER - COUNT_BEFORE))

# Counts dos últimos updates flagged (todas as runs desta sessão).
CHANGED_THIS_RUN=$(docker compose -f docker-compose.prod.yml exec -T db \
    psql -U postgres -d togga -t -A -c \
    "SELECT COUNT(*) FROM acordaos WHERE last_changed_in_rescan >= NOW() - INTERVAL '12 hours';" \
    | tr -d '[:space:]')

log "=== done in ${TOTAL}s ($((TOTAL/60)) min) | inserts_recovered=$RECOVERED | changed_flagged=$CHANGED_THIS_RUN ==="

# Audit log para o admin UI ler o último run via /admin/crawler/monthly-rescan-status.
docker compose -f docker-compose.prod.yml exec -T db psql -U postgres -d togga -c "
INSERT INTO admin_audit_log (admin_id, acao, detalhes)
VALUES (
    NULL,
    'system_monthly_rescan',
    jsonb_build_object(
        'duration_sec', $TOTAL,
        'inserts_recovered', $RECOVERED,
        'changed_flagged', $CHANGED_THIS_RUN,
        'count_before', $COUNT_BEFORE,
        'count_after', $COUNT_AFTER
    )
);
" >> "$LOG_FILE" 2>&1 || true

# Rotação 365 dias.
find "$LOG_DIR" -name 'monthly-rescan-*.log' -mtime +365 -delete 2>/dev/null || true
