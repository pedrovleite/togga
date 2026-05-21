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
#
# `set -eo pipefail`: -e aborta em erro não-tratado, pipefail propaga
# exit code de pipes (caso contrário `cmd | tee` mascara falha de cmd).
set -eo pipefail

LOG_DIR="${TOGGA_LOG_DIR:-/var/log/togga}"
mkdir -p "$LOG_DIR"
LOG_FILE="$LOG_DIR/delta-$(date +%Y-%m-%d).log"

log() { echo "$@" | tee -a "$LOG_FILE"; }

# Lock simples para evitar overlap com outro delta-run.
LOCK="/var/lock/togga-delta.lock"
exec 9>"$LOCK"
if ! flock -n 9; then
    log "$(date) delta-update já em execução (lock $LOCK) — saindo."
    exit 0
fi

# FR-B5: gate vs overnight em curso. Daily-update e overnight competem
# pela mesma crawler pool (mesmo profile docker-compose). Race produz
# items perdidos por scheduler thrash e lock contention no DB.
# Override em emergência via DAILY_UPDATE_FORCE=1.
if [ "${DAILY_UPDATE_FORCE:-0}" != "1" ]; then
    OVERNIGHT=$(docker ps --filter "name=togga-overnight-" --format '{{.Names}}' 2>/dev/null | head -1)
    if [ -n "$OVERNIGHT" ]; then
        log "$(date) skipped: overnight em curso ($OVERNIGHT) — daily aguarda próximo slot"
        exit 0
    fi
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

# FR-C1: parallelize 3 spiders concurrent via xargs -P3. DGSI tolera
# 7 paralel em overnight; daily com 3 fica polite (~3 req/s total
# combinado). tc_official corre em paralel via servidor diferente, sem
# disputa.
#
# Status per spider escrito em /tmp/daily-status-$$/$spider para
# coletar failures cross-process após `xargs` terminar.
SPIDER_TIMEOUT="${SPIDER_TIMEOUT:-30m}"
PARALLEL="${PARALLEL:-3}"
STATUS_DIR="/tmp/daily-status-$$"
mkdir -p "$STATUS_DIR"
trap 'rm -rf "$STATUS_DIR"' EXIT

# Runner: timeout 30m + retry 1× + status file output. Exported para
# xargs poder invocar via bash -c.
run_spider() {
    local s="$1"
    local timeout_val="$2"
    local delta_pages="$3"
    local log_file="$4"
    local status_dir="$5"
    local attempt=1
    while [ $attempt -le 2 ]; do
        echo "--- $(date) $s (delta_pages=$delta_pages, attempt=$attempt/2) ---" >> "$log_file"
        if timeout "$timeout_val" docker compose -f docker-compose.prod.yml --profile crawl run --rm crawler \
            scrapy crawl "$s" -a "delta_pages=$delta_pages" \
            >> "$log_file" 2>&1; then
            echo "OK" > "$status_dir/$s"
            return 0
        fi
        local rc=$?
        if [ "$rc" -eq 124 ]; then
            echo "--- $(date) $s timeout após $timeout_val (attempt=$attempt) ---" >> "$log_file"
        else
            echo "--- $(date) $s failed rc=$rc (attempt=$attempt) ---" >> "$log_file"
        fi
        attempt=$((attempt + 1))
    done
    echo "FAILED" > "$status_dir/$s"
    return 1
}
export -f run_spider

printf '%s\n' "${SPIDERS[@]}" \
    | xargs -n1 -P"$PARALLEL" -I {} bash -c \
        'run_spider "$@"' _ {} "$SPIDER_TIMEOUT" "$DELTA_PAGES" "$LOG_FILE" "$STATUS_DIR" \
    || true  # xargs exit non-zero se algum spider falhar; recolhemos via files

FAILED_SPIDERS=()
for s in "${SPIDERS[@]}"; do
    if [ -f "$STATUS_DIR/$s" ] && grep -q "FAILED" "$STATUS_DIR/$s"; then
        FAILED_SPIDERS+=("$s")
    fi
done
if [ "${#FAILED_SPIDERS[@]}" -gt 0 ]; then
    log "=== $(date) $((${#FAILED_SPIDERS[@]}))/${#SPIDERS[@]} spider(s) FAILED após retry: ${FAILED_SPIDERS[*]} ==="
fi

log "=== $(date) Re-indexing Meilisearch (incremental) ==="
# FR-B4: fail-loud no Meili re-index. Não usar `|| true` — falhas em
# Meili significam search degradada e merecem alerta.
docker compose -f docker-compose.prod.yml --profile crawl run --rm crawler \
  python -m scripts.index_meilisearch 2>&1 | tee -a "$LOG_FILE" | tail -10

ELAPSED=$(( $(date +%s) - START ))
# FR-B4: fail-loud no DB count. Sem `|| true` — falha aqui significa
# DB problem e devíamos saber.
COUNT_AFTER=$(docker compose -f docker-compose.prod.yml exec -T db psql -U postgres -d togga -t -A -c "SELECT COUNT(*) FROM acordaos;" | tr -d '[:space:]')
NOVOS=$(( COUNT_AFTER - COUNT_BEFORE ))
log "=== $(date) DONE — total ${ELAPSED}s ($((ELAPSED/60)) min), +${NOVOS} novos ==="

docker compose -f docker-compose.prod.yml exec -T db psql -U postgres -d togga -c \
  "INSERT INTO admin_audit_log (admin_id, acao, detalhes) VALUES (NULL, 'system_delta_update', '{\"duracao_seg\": $ELAPSED, \"novos\": $NOVOS, \"total\": $COUNT_AFTER, \"delta_pages\": $DELTA_PAGES}'::jsonb);" \
  > /dev/null 2>&1 || true

# Rotação 30 dias
find "$LOG_DIR" -name 'delta-*.log' -mtime +30 -delete 2>/dev/null || true
