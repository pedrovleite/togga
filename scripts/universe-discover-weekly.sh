#!/bin/bash
# Auto-discover do tamanho do universo de cada tribunal DGSI.
#
# Story 1.0 do PRD backfill-efficiency. O `estimated_universe_size` em
# `crawl_cursor` é a fundação para `coverage_pct` (delta-only mode) e
# ETA dinâmico. Manter actualizado é crítico:
#   - Subestimar → delta-only activa cedo, perdem-se publicações.
#   - Sobrestimar → backfill segue tempo demais (desperdício seguro).
#
# Script monotónico (universo só cresce). Probe único por tribunal,
# ~1.5s entre probes → run total ~20s.
#
# Sugerido cron (semanal, domingo 03:00):
#   0 3 * * 0 /opt/togga/scripts/universe-discover-weekly.sh
#
# Lock dedicado.

set -e

LOG_DIR="${TOGGA_LOG_DIR:-/var/log/togga}"
mkdir -p "$LOG_DIR"
LOG_FILE="$LOG_DIR/universe-discover-$(date +%Y-%m-%d).log"

log() { echo "$@" | tee -a "$LOG_FILE"; }

LOCK="/var/lock/togga-universe-discover.lock"
exec 9>"$LOCK"
if ! flock -n 9; then
    log "$(date) universe-discover já em execução (lock $LOCK) — saindo."
    exit 0
fi

HC_URL="${HC_PING_URL:-}"
[ -n "$HC_URL" ] && curl -fsS -m 10 --retry 3 -o /dev/null "$HC_URL/start" || true

cd /opt/togga

log "=== $(date) Universe discover start ==="

START=$(date +%s)

docker compose -f docker-compose.prod.yml --profile crawl run --rm crawler \
    python -m scripts.discover_universe 2>&1 \
    | tee -a "$LOG_FILE" || true

ELAPSED=$(( $(date +%s) - START ))
log "=== $(date) DONE — ${ELAPSED}s ==="

[ -n "$HC_URL" ] && curl -fsS -m 10 --retry 3 -o /dev/null "$HC_URL" || true

# Rotação 90 dias.
find "$LOG_DIR" -name 'universe-discover-*.log' -mtime +90 -delete 2>/dev/null || true
