#!/bin/bash
# Story 4.3 wrapper: corre o detector dentro do container crawler.

set -e

cd /opt/togga

# Source .env para HC_PING_RESCAN_WATCHDOG_URL se existir.
ENV_FILE="/opt/togga/.env"
if [ -f "$ENV_FILE" ]; then
    set -a
    . "$ENV_FILE"
    set +a
fi

docker compose -f docker-compose.prod.yml --profile crawl run --rm \
    -e HC_PING_RESCAN_WATCHDOG_URL="${HC_PING_RESCAN_WATCHDOG_URL:-}" \
    crawler python scripts/watchdog_rescan.py
