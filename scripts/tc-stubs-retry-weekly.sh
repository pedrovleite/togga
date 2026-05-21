#!/bin/bash
# Retry semanal de TC tc_official empty stubs.
#
# 312 URLs (a 2026-05-21) existem no grid v22 mas com `textoacordao`
# vazio no servidor — pages stub que o TC nunca preencheu. Daily-update
# corre em modo delta e não revisita pages antigas, monthly rescan só
# corre 1×/mês. Este cron retira o gap: re-fetch semanal da lista
# known-empty; se TC preencher um stub, o parser detecta e o pipeline
# UPSERT v2 insere o acórdão.
#
# Idempotente: spider salta items já em DB (UPSERT noop), só insere
# novos. Lista cresce/encolhe naturalmente — ver `data/tc-empty-stubs.txt`.
#
# Custo: 312 URLs × 1.5s delay / 2 concurrent ≈ 4min wall.

set -e

LOG_DIR="${TOGGA_LOG_DIR:-/var/log/togga}"
mkdir -p "$LOG_DIR"
LOG_FILE="$LOG_DIR/tc-stubs-retry-$(date +%Y-%m-%d).log"

log() { echo "$@" | tee -a "$LOG_FILE"; }

LOCK="/var/lock/togga-tc-stubs-retry.lock"
exec 9>"$LOCK"
if ! flock -n 9; then
    log "$(date) tc-stubs-retry já em execução (lock $LOCK) — saindo."
    exit 0
fi

# Gate vs overnight tc_official (mesmo padrão de tc-descritores-weekly.sh).
if [ "${TC_STUBS_FORCE:-0}" != "1" ]; then
    OVERNIGHT_TC=$(docker ps --filter "name=togga-overnight-tc_official" --format '{{.Names}}' 2>/dev/null | head -1)
    if [ -n "$OVERNIGHT_TC" ]; then
        log "$(date) skipped: overnight tc_official running ($OVERNIGHT_TC)"
        exit 0
    fi
fi

cd /opt/togga

STUBS_FILE="/opt/togga/data/tc-empty-stubs.txt"
if [ ! -f "$STUBS_FILE" ]; then
    log "$(date) FATAL: $STUBS_FILE não existe"
    exit 1
fi

log "=== $(date) TC stubs retry start (lista: $(wc -l < "$STUBS_FILE") URLs) ==="

START=$(date +%s)

docker compose -f docker-compose.prod.yml --profile crawl run --rm \
    -v /opt/togga/data:/data \
    -e PIPELINE_CONFLICT_KEY=v2 \
    crawler \
    scrapy crawl tc_official \
    -a audit_urls_file=/data/tc-empty-stubs.txt \
    -s CONCURRENT_REQUESTS=2 -s DOWNLOAD_DELAY=1.5 2>&1 \
    | tee -a "$LOG_FILE" \
    | tail -10 || true

ELAPSED=$(( $(date +%s) - START ))
log "=== $(date) DONE — ${ELAPSED}s ==="

# Rotação 90 dias.
find "$LOG_DIR" -name 'tc-stubs-retry-*.log' -mtime +90 -delete 2>/dev/null || true
