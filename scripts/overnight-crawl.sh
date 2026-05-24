#!/bin/bash
# Backfill paralelo: corre até MAX_PARALLEL spiders em simultâneo,
# cada um a retomar do crawl_cursor (Story 11.1).
#
# Modos:
# - Normal: 22:00 → 06:00 (8h), MAX_PARALLEL=4, delay=1s no settings.py
#   Cron: 0 22 * * * /opt/togga/scripts/overnight-crawl.sh
# - Aggressive (sprint 2026-05-13 → 2026-05-20): roda 4×/dia com janela 5h
#   Cron: 0 0,6,12,18 * * * OVERNIGHT_HOURS=5 /opt/togga/scripts/overnight-crawl.sh
#
# Flock evita overlap se uma run anterior ainda estiver activa.
# Em emergência: `MAX_PARALLEL=1 ./scripts/overnight-crawl.sh`
set -e

LOG_DIR="${TOGGA_LOG_DIR:-/var/log/togga}"
mkdir -p "$LOG_DIR"
LOG_FILE="$LOG_DIR/overnight-$(date +%Y-%m-%d).log"

log() { echo "$@" | tee -a "$LOG_FILE"; }

# Lock simples para evitar overlap entre runs consecutivas (modo aggressive).
LOCK="/var/lock/togga-overnight.lock"
exec 9>"$LOCK"
if ! flock -n 9; then
    log "$(date) overnight já em execução (lock $LOCK) — saindo."
    exit 0
fi

HC_URL="${HC_PING_URL:-}"
[ -n "$HC_URL" ] && curl -fsS -m 10 --retry 3 -o /dev/null "$HC_URL/start" || true

cd /opt/togga

# Pre-flight: probe ambos servidores fonte. Sem isto, slot inteiro (4.5h)
# é queimado em retries silenciosos quando DGSI cai (observado 11/05, 16/05,
# 24/05). Daily-update já fazia este probe; adicionado ao overnight em
# 2026-05-24 após perda de slot 10:00 UTC.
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
    log "=== $(date) Ambos os servers fonte inacessíveis — overnight skipped ==="
    exit 0
fi

# Story 12.3: ordem dinâmica para rotação justa. Tribunais ainda em
# backfill (full_pass NULL) primeiro, depois por staleness ascendente.
# Override com SPIDERS_OVERRIDE="stj sta tc ..." em emergência.
#
# PRD backfill US-4.3: tc_official integrado como spider extra
# (partilha tribunal=TC com o tc DGSI mas mecanismo próprio — não
# usa crawl_cursor; por defeito corre só o ano corrente).
SPIDERS_FALLBACK=(stj sta tc tcon trl trp trc trg tre tcas tcan tc_official)

# Story 1.2 do PRD backfill-efficiency: a decisão de quais spiders
# correr foi extraída para `crawler/scripts/compute_focus_spiders.py`
# (Python). Bash apenas consome a linha space-separated do stdout.
#
# Comportamento:
#   - SPIDERS_OVERRIDE="stj sta ..."         → bypass total, usa lista (emergência)
#   - FOCUS_TRIBUNAIS_OVERRIDE="sta trl"     → bypass do cálculo dinâmico (passa ao helper)
#   - default                                → helper calcula via DB (cov + staleness)
#
# Fallback estático se o helper falhar (DB indisponível, etc.).
if [ -n "${SPIDERS_OVERRIDE:-}" ]; then
    read -ra SPIDERS <<< "$SPIDERS_OVERRIDE"
    log "=== FOCUS: SPIDERS_OVERRIDE in effect (${SPIDERS[*]}) ==="
else
    # stderr do helper (incl. linha [FOCUS] overall=...) flui directo
    # para o log file; stdout (linha space-separated de spiders) fica
    # capturado para a var.
    FOCUS_LIST=$(docker compose -f docker-compose.prod.yml --profile crawl run --rm \
        -e FOCUS_TRIBUNAIS_OVERRIDE="${FOCUS_TRIBUNAIS_OVERRIDE:-${FOCUS_TRIBUNAIS:-}}" \
        crawler python -m scripts.compute_focus_spiders 2>>"$LOG_FILE" || true)

    if [ -n "$FOCUS_LIST" ]; then
        read -ra SPIDERS <<< "$FOCUS_LIST"
        log "=== FOCUS: ${SPIDERS[*]} ==="
    else
        SPIDERS=("${SPIDERS_FALLBACK[@]}")
        log "=== FOCUS: fallback estático (helper failed) — ${SPIDERS[*]} ==="
    fi
fi

# Aplicar filtro DGSI_UP / TC_UP do pre-flight probe — remove spiders
# de servers down.
FILTERED=()
for s in "${SPIDERS[@]}"; do
    if [ "$s" = "tc_official" ]; then
        if [ "$TC_UP" -eq 1 ]; then
            FILTERED+=("$s")
        fi
    else
        # Tudo o resto é DGSI (stj, sta, tc, tcon, trl, trp, trc, trg, tre, tcas, tcan)
        if [ "$DGSI_UP" -eq 1 ]; then
            FILTERED+=("$s")
        fi
    fi
done
if [ "${#FILTERED[@]}" -eq 0 ]; then
    log "=== $(date) Filter pre-flight removeu todos os spiders — overnight skipped ==="
    exit 0
fi
if [ "${#FILTERED[@]}" -lt "${#SPIDERS[@]}" ]; then
    log "=== Pre-flight filter: ${#FILTERED[@]} de ${#SPIDERS[@]} spiders correm (DGSI_UP=$DGSI_UP TC_UP=$TC_UP) ==="
fi
SPIDERS=("${FILTERED[@]}")

# PRD backfill US-3.2: 4 spiders paralelos (vs 3). Combinado com
# CONCURRENT_REQUESTS=2 dá ~8 req/s teóricos mas AUTOTHROTTLE recua se
# o DGSI responder lento ou 429. Override `MAX_PARALLEL=N` env var
# para emergência (ex.: voltar a 3 se detectarmos ban).
MAX_PARALLEL="${MAX_PARALLEL:-4}"
WATCHDOG_STALL_MIN="${WATCHDOG_STALL_MIN:-40}"
OVERNIGHT_HOURS="${OVERNIGHT_HOURS:-8}"
# OVERNIGHT_SECONDS overrides OVERNIGHT_HOURS quando definido — permite
# valores fraccionários (ex.: 16200s = 4.5h) impossíveis em integer
# bash. Usado para garantir que o slot termina ANTES do próximo cron
# firing, deixando buffer para post-tasks (Meilisearch reindex etc.).
OVERNIGHT_SECONDS="${OVERNIGHT_SECONDS:-}"

# Janela configurável via OVERNIGHT_HOURS ou OVERNIGHT_SECONDS.
# Default 8h (modo nocturno). No modo aggressive cron usa 4.5h via
# OVERNIGHT_SECONDS=16200 para evitar overlap com slot seguinte.
NOW=$(date +%s)
if [ -n "$OVERNIGHT_SECONDS" ]; then
    END=$(( NOW + OVERNIGHT_SECONDS ))
else
    END=$(( NOW + OVERNIGHT_HOURS * 3600 ))
fi
TOTAL=$((END - NOW))

START=$(date +%s)
COUNT_BEFORE=$(docker compose -f docker-compose.prod.yml exec -T db psql -U postgres -d togga -t -A -c "SELECT COUNT(*) FROM acordaos;" | tr -d '[:space:]')

log "=== mode: overnight (backfill only, two_phase=false) ==="
log "=== $(date) Overnight crawl: ${TOTAL}s ($((TOTAL/60)) min) | parallel=$MAX_PARALLEL | stall=${WATCHDOG_STALL_MIN}min | db: $COUNT_BEFORE | log: $LOG_FILE ==="
log "=== order: ${SPIDERS[*]} ==="

# Watchdog: SIGTERM containers cujo crawl_cursor.updated_at não avança
# em WATCHDOG_STALL_MIN. Diagnóstico Story 12.1 (Anexo A do épico)
# mostrou que DGSI pode parar de responder por horas — Scrapy não
# detecta sozinho, fica em retry loop silencioso. Watchdog liberta
# o slot para o próximo tribunal na fila.
watchdog() {
    while true; do
        sleep 60
        for container in $(docker ps --filter "name=togga-overnight-" --format '{{.Names}}' 2>/dev/null); do
            local spider
            # Permite _ no nome para spiders como tc_official.
            spider=$(echo "$container" | sed -E 's/.*togga-overnight-([a-z_]+)-[0-9]+.*/\1/')
            [ -z "$spider" ] && continue

            # Skip do watchdog para spiders fora do crawl_cursor
            # (tc_official tem mecanismo próprio com windows curtas e
            # natural exit; não há cursor para medir staleness).
            case "$spider" in
                tc_official) continue ;;
            esac

            # Excluir spiders em drain phase: já marcaram full_pass
            # nesta run e estão a terminar detalhes in-flight. Durante
            # o drain o cursor não avança mas o spider está saudável.
            local age
            age=$(docker compose -f docker-compose.prod.yml exec -T db psql -U postgres -d togga -t -A -c \
                "SELECT EXTRACT(EPOCH FROM (NOW() - updated_at))::int FROM crawl_cursor WHERE tribunal=UPPER('$spider') AND last_run_started_at IS NOT NULL AND updated_at > last_run_started_at AND (last_completed_full_pass_at IS NULL OR last_completed_full_pass_at <= last_run_started_at);" 2>/dev/null | tr -d '[:space:]')

            if [ -n "$age" ] && [ "$age" -gt $((WATCHDOG_STALL_MIN * 60)) ]; then
                log "watchdog: $spider cursor stalled $((age/60))min — SIGTERM $container"
                docker kill --signal=TERM "$container" >/dev/null 2>&1 || true
            fi
        done
    done
}

watchdog &
WATCHDOG_PID=$!
trap '_rc=$?; kill $WATCHDOG_PID 2>/dev/null || true; [ -n "$HC_URL" ] && curl -fsS -m 10 --retry 3 -o /dev/null "$HC_URL/$_rc" || true' EXIT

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
    # Filtramos deprecation warnings de Scrapy (40+ por run, pura noise)
    # antes de chegar ao log file e ao filtro stdout.
    # Story 4.1: overnight é responsável SÓ pelo backfill histórico.
    # `two_phase=false` desliga a Phase delta (Start=1, top 10 pages) que
    # cobre publicações recentes — daily-update às 06:30 cobre isso com
    # `delta_pages=3`. Resultado: zero duplicação. Aumento marginal de
    # risco caso daily-update falhe um dia (mitigado pelo rate-drop alert
    # da Story 3.3).
    # Story 1.1: propaga CURSOR_DEBUG ao container + monta /var/log/togga
    # para o cursor_debug.emit() escrever NDJSON. Sem o passthrough +
    # bind-mount o ficheiro fica preso dentro do container efémero.
    #
    # Coverage gap recovery (2026-05-17): DOWNLOAD_DELAY override 2.0→1.5
    # (robots.txt mínimo 1s, +50% headroom). +33% throughput por spider.
    # Reverter para 2.0 default quando recovery terminar.
    docker compose -f docker-compose.prod.yml --profile crawl run --rm \
        --name "$container" \
        -e "CURSOR_DEBUG=${CURSOR_DEBUG:-0}" \
        -v /var/log/togga:/var/log/togga \
        crawler \
        scrapy crawl "$s" \
        -a two_phase=false \
        -s "DOWNLOAD_DELAY=${DOWNLOAD_DELAY:-1.5}" \
        -s "DOWNLOAD_TIMEOUT=${DOWNLOAD_TIMEOUT:-60}" \
        -s "RETRY_TIMES=${RETRY_TIMES:-4}" \
        -s CLOSESPIDER_TIMEOUT=$timeout \
        2>&1 \
        | grep -vE 'ScrapyDeprecationWarning|\[py\.warnings\] WARNING' \
        | tee -a "$LOG_FILE" \
        | grep -E 'item_scraped_count|finish_reason|Failed to process|Traceback|cursor persisted|^[A-Za-z][A-Za-z.]*Error' || true
}

# Parallel scheduler: keep up to MAX_PARALLEL spiders running. Track
# spider PIDs explicitly so `wait` doesn't block on the watchdog.
SPIDER_PIDS=()
prune_spider_pids() {
    local new=()
    for pid in "${SPIDER_PIDS[@]}"; do
        kill -0 "$pid" 2>/dev/null && new+=("$pid")
    done
    SPIDER_PIDS=("${new[@]}")
}

for s in "${SPIDERS[@]}"; do
    while [ "${#SPIDER_PIDS[@]}" -ge "$MAX_PARALLEL" ]; do
        wait -n "${SPIDER_PIDS[@]}" 2>/dev/null || true
        prune_spider_pids
    done
    run_spider "$s" &
    SPIDER_PIDS+=($!)
    # Small stagger so they don't all hit the index page at the same instant.
    sleep 5
done

# Drain remaining spiders (not the watchdog).
for pid in "${SPIDER_PIDS[@]}"; do
    wait "$pid" 2>/dev/null || true
done

# Stop watchdog before post-processing.
kill "$WATCHDOG_PID" 2>/dev/null || true

log "=== $(date) Re-indexing Meilisearch (incremental) ==="
docker compose -f docker-compose.prod.yml --profile crawl run --rm crawler \
    python -m scripts.index_meilisearch 2>&1 | tee -a "$LOG_FILE" | tail -10 || true

ELAPSED=$(( $(date +%s) - START ))
COUNT_AFTER=$(docker compose -f docker-compose.prod.yml exec -T db psql -U postgres -d togga -t -A -c "SELECT COUNT(*) FROM acordaos;" | tr -d '[:space:]')
NOVOS=$(( COUNT_AFTER - COUNT_BEFORE ))

# Sumário do run para visibilidade rápida no log.
WATCHDOG_KILLS=$(grep -c 'watchdog:.*SIGTERM' "$LOG_FILE" 2>/dev/null || echo 0)
ERROR_COUNT=$(grep -cE '^[0-9-]+ [0-9:,]+ \[[^]]+\] ERROR' "$LOG_FILE" 2>/dev/null || echo 0)
FULL_PASS_NEW=$(docker compose -f docker-compose.prod.yml exec -T db psql -U postgres -d togga -t -A -c \
    "SELECT STRING_AGG(tribunal, ',') FROM crawl_cursor WHERE last_completed_full_pass_at > NOW() - INTERVAL '$((OVERNIGHT_HOURS + 1)) hours';" 2>/dev/null | tr -d '[:space:]')

log "=== $(date) DONE — ${ELAPSED}s, +${NOVOS} novos (db: $COUNT_AFTER) ==="
log "    Summary: watchdog_kills=$WATCHDOG_KILLS | errors=$ERROR_COUNT | full_pass marked: ${FULL_PASS_NEW:-none}"

docker compose -f docker-compose.prod.yml exec -T db psql -U postgres -d togga -c \
    "INSERT INTO admin_audit_log (admin_id, acao, detalhes) VALUES (NULL, 'system_overnight_crawl', '{\"duracao_seg\": $ELAPSED, \"novos\": $NOVOS, \"total\": $COUNT_AFTER, \"parallel\": $MAX_PARALLEL}'::jsonb);" \
    > /dev/null 2>&1 || true

# Rotação 30 dias (overnight logs + cursor-debug NDJSON da Story 1.1)
find "$LOG_DIR" -name 'overnight-*.log' -mtime +30 -delete 2>/dev/null || true
find "$LOG_DIR" -name 'cursor-debug-*.log' -mtime +30 -delete 2>/dev/null || true
