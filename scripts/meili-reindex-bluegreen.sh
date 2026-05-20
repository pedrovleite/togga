#!/bin/bash
# Meili blue/green re-index — wrapper que pausa cron, corre re-index
# Python, faz delta-sync e re-arranca cron. Para PRD multi-acórdão.
#
# Story 5.3 (cron pause/resume integration) + 5.1 + 5.2.
# Run em janela CON-8 (03:00-05:00 UTC) para minimizar miss window.

set -euo pipefail

REPO=/opt/togga
COMPOSE="docker compose -f $REPO/docker-compose.prod.yml"

cd "$REPO"

log() { printf '\n=== %s ===\n' "$*"; }

log "Pre-flight: pausa cron daily-update"
# `togga-daily-update` cron lê do /etc/cron.d/ — desabilitar via rename.
# Mais seguro: pausar containers cron por nome.
# (Na prática este script é executado uma vez por operador, manualmente,
# então usamos abordagem manual.)
echo "ATENÇÃO: pausar manualmente /etc/cron.d/togga-daily-update antes de prosseguir"
echo "  sudo mv /etc/cron.d/togga-daily-update{,.paused}"
echo "Press ENTER para continuar quando feito..."
read -r

log "Blue/green re-index (cria acordaos_v2, popula, swap atómico)"
$COMPOSE --profile crawl run --rm crawler \
    python -m scripts.meili_bluegreen

log "Delta-sync (apanha rows criados durante a janela)"
$COMPOSE --profile crawl run --rm crawler \
    python -m scripts.meili_resync

log "Re-arrancar cron daily-update"
echo "Re-arrancar manualmente: sudo mv /etc/cron.d/togga-daily-update{.paused,}"
echo "Press ENTER para finalizar..."
read -r

log "Done. Search continua a funcionar via alias swap."
