#!/bin/bash
# Daily incremental update: each spider scrapes only the first index
# page (mode=update), so we pick up acórdãos published since the
# previous run. Sequential between spiders to avoid the parallel
# hangs we hit on the full crawl. Meilisearch is updated incrementally.
#
# Run via cron: 0 6 * * * /opt/togga/scripts/daily-update.sh
set -e

cd /opt/togga

SPIDERS=(stj sta tc tcon trl trp trc trg tre tcas tcan)
START=$(date +%s)

echo "=== $(date) Daily update starting ==="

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
echo "=== $(date) DONE — total ${ELAPSED}s ($((ELAPSED/60)) min) ==="
