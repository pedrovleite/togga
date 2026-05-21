#!/bin/bash
# Hourly cron: corre o worker de email digest dos alertas Pro.
#
# O worker processa apenas users cujo `digest_hora` Lisbon matches a
# hora actual e que ainda não receberam digest hoje. A maioria das
# 24 invocações horárias termina rapidamente com 0 users a processar.
#
# Cron: 0 * * * * — em /etc/cron.d/togga-alertas-digest.
#
# PRD: prd-togga-alertas-email-digest.md (FR-D1, D2).

set -euo pipefail

LOG_DIR="${TOGGA_LOG_DIR:-/var/log/togga}"
mkdir -p "$LOG_DIR"
LOG_FILE="$LOG_DIR/alertas-digest-$(date +%Y-%m-%d).log"

log() { echo "$@" | tee -a "$LOG_FILE"; }

# Lock anti-overlap. Hourly job, normalmente termina em segundos —
# overlap só ocorre se DB ou Meili extremamente lentos.
LOCK="/var/lock/togga-alertas-digest.lock"
exec 9>"$LOCK"
if ! flock -n 9; then
    log "$(date) alertas-digest já em execução (lock $LOCK) — saindo."
    exit 0
fi

HC_URL="${ALERTAS_HC_URL:-}"
[ -n "$HC_URL" ] && curl -fsS -m 10 --retry 3 -o /dev/null "$HC_URL/start" || true
trap '_rc=$?; if [ "$_rc" -ne 0 ] && [ -n "${HC_URL:-}" ]; then curl -fsS -m 10 --retry 3 --data "crashed rc=$_rc" "$HC_URL/$_rc" || true; fi' EXIT

cd /opt/togga

# `exec` ao container api existente para evitar cold start ~12s per
# hourly invocation. Se api estiver down (deploy em curso), exec
# falha e o digest desta hora é skipped — próxima hora retoma.
log "=== $(date) alertas-digest start ==="
START=$(date +%s)
docker compose -f docker-compose.prod.yml exec -T api \
    python -m scripts.check_alertas 2>&1 | tee -a "$LOG_FILE" | tail -10
ELAPSED=$(( $(date +%s) - START ))
log "=== $(date) DONE — ${ELAPSED}s ==="

# End-of-run HC ping com summary (opcional, soft fail)
if [ -n "$HC_URL" ]; then
    LAST_LINE=$(grep -E "Digest run complete" "$LOG_FILE" | tail -1)
    curl -fsS -m 10 --retry 3 --data "${LAST_LINE:-digest done}" "$HC_URL" || true
fi

# Rotação 30 dias
find "$LOG_DIR" -name 'alertas-digest-*.log' -mtime +30 -delete 2>/dev/null || true
