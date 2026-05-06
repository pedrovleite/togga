#!/bin/bash
# Daily incremental update: each spider scrapes only the first index
# page (mode=update), so we pick up acórdãos published since the
# previous run. Sequential between spiders to avoid the parallel
# hangs we hit on the full crawl. Meilisearch is updated incrementally.
#
# Run via cron: 0 6 * * * /opt/togga/scripts/daily-update.sh
set -e

HC_URL="${HC_PING_URL:-}"
[ -n "$HC_URL" ] && curl -fsS -m 10 --retry 3 -o /dev/null "$HC_URL/start" || true
trap '_rc=$?; [ -n "$HC_URL" ] && curl -fsS -m 10 --retry 3 -o /dev/null "$HC_URL/$_rc" || true' EXIT

cd /opt/togga

SPIDERS=(stj sta tc tcon trl trp trc trg tre tcas tcan)
START=$(date +%s)

# Snapshot count before
COUNT_BEFORE=$(docker compose -f docker-compose.prod.yml exec -T db psql -U postgres -d togga -t -A -c "SELECT COUNT(*) FROM acordaos;" | tr -d '[:space:]')

echo "=== $(date) Daily update starting (db: $COUNT_BEFORE acórdãos) ==="

for s in "${SPIDERS[@]}"; do
  echo "--- $(date) $s (update mode) ---"
  docker compose -f docker-compose.prod.yml --profile crawl run --rm crawler \
    scrapy crawl "$s" -a mode=update \
    -s DOWNLOAD_DELAY=1.0 \
    -s CONCURRENT_REQUESTS=4 \
    2>&1 | grep -E 'item_scraped_count|finish_reason|Failed to process' | head -5
done

echo "=== $(date) Re-indexing Meilisearch (incremental) ==="
docker compose -f docker-compose.prod.yml --profile crawl run --rm crawler \
  python -m scripts.index_meilisearch 2>&1 | tail -3

ELAPSED=$(( $(date +%s) - START ))
COUNT_AFTER=$(docker compose -f docker-compose.prod.yml exec -T db psql -U postgres -d togga -t -A -c "SELECT COUNT(*) FROM acordaos;" | tr -d '[:space:]')
NOVOS=$(( COUNT_AFTER - COUNT_BEFORE ))
echo "=== $(date) DONE — total ${ELAPSED}s ($((ELAPSED/60)) min), +${NOVOS} novos ==="

docker compose -f docker-compose.prod.yml exec -T db psql -U postgres -d togga -c \
  "INSERT INTO admin_audit_log (admin_id, acao, detalhes) VALUES (NULL, 'system_daily_update', '{\"duracao_seg\": $ELAPSED, \"novos\": $NOVOS, \"total\": $COUNT_AFTER}'::jsonb);" \
  > /dev/null 2>&1 || true
