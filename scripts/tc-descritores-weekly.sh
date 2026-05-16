#!/bin/bash
# Pass 2 do TC oficial: reverse-index dos descritores.
#
# A página individual `tribunalconstitucional.pt/tc/acordaos/...` não
# expõe descritores por acórdão. A BD acordaosv22 tem-nos indexados
# mas só os usa como filtro de pesquisa. Este script itera todos os
# 3500+ descritores via search filter e reconcilia com acórdãos
# locais (US-4.4 do PRD backfill).
#
# Custo aproximado: 3500 reqs × 1.5s DOWNLOAD_DELAY + paginação ≈ 90min.
# Idempotente — ON CONFLICT DO NOTHING em descritores e links.
#
# Sugerido cron (semanal, sábado 04:00):
#   0 4 * * 6 /opt/togga/scripts/tc-descritores-weekly.sh
#
# Lock dedicado (não colide com overnight-crawl.sh).

set -e

LOG_DIR="${TOGGA_LOG_DIR:-/var/log/togga}"
mkdir -p "$LOG_DIR"
LOG_FILE="$LOG_DIR/tc-descritores-$(date +%Y-%m-%d).log"

log() { echo "$@" | tee -a "$LOG_FILE"; }

LOCK="/var/lock/togga-tc-descritores.lock"
exec 9>"$LOCK"
if ! flock -n 9; then
    log "$(date) tc-descritores já em execução (lock $LOCK) — saindo."
    exit 0
fi

# Gate vs overnight tc_official: ambos escrevem em `acordaos` para os
# mesmos items TC e provocam DeadlockDetected em PG (32 ocorrências
# observadas em 2026-05-16). O cron semanal é idempotente — se skippar
# uma semana, recupera na próxima. Override em emergência via
# `TC_DESCRITORES_FORCE=1`.
if [ "${TC_DESCRITORES_FORCE:-0}" != "1" ]; then
    OVERNIGHT_TC=$(docker ps --filter "name=togga-overnight-tc_official" --format '{{.Names}}' 2>/dev/null | head -1)
    if [ -n "$OVERNIGHT_TC" ]; then
        log "$(date) skipped: overnight tc_official running ($OVERNIGHT_TC) — TC descritores chain awaits clear window"
        exit 0
    fi
fi

cd /opt/togga

log "=== $(date) TC descritores backfill start ==="

START=$(date +%s)

docker compose -f docker-compose.prod.yml --profile crawl run --rm crawler \
    python -m scripts.tc_backfill_descritores 2>&1 \
    | tee -a "$LOG_FILE" \
    | tail -5 || true

ELAPSED=$(( $(date +%s) - START ))
log "=== $(date) DONE — ${ELAPSED}s ==="

# Rotação 90 dias (corre 1×/semana, fica fácil).
find "$LOG_DIR" -name 'tc-descritores-*.log' -mtime +90 -delete 2>/dev/null || true
