#!/bin/bash
# Backfill noturno: corre cada spider sem limit dentro da janela 22h–6h.
# Conservador (delay 2s ≈ 30 items/min) para não saturar o DGSI.
# Sequencial entre spiders (paralelo dá hangs).
#
# Cron: 0 22 * * * /opt/togga/scripts/overnight-crawl.sh
set -e

HC_URL="${HC_PING_URL:-}"
[ -n "$HC_URL" ] && curl -fsS -m 10 --retry 3 -o /dev/null "$HC_URL/start" || true
trap '_rc=$?; [ -n "$HC_URL" ] && curl -fsS -m 10 --retry 3 -o /dev/null "$HC_URL/$_rc" || true' EXIT

cd /opt/togga

SPIDERS=(stj sta tc tcon trl trp trc trg tre tcas tcan)

# Calcular segundos até às 6h da manhã seguinte
NOW=$(date +%s)
END=$(date -d "tomorrow 06:00" +%s)
TOTAL=$((END - NOW))
PER_SPIDER=$((TOTAL / ${#SPIDERS[@]}))

START=$(date +%s)
COUNT_BEFORE=$(docker compose -f docker-compose.prod.yml exec -T db psql -U postgres -d togga -t -A -c "SELECT COUNT(*) FROM acordaos;" | tr -d '[:space:]')

echo "=== $(date) Overnight crawl: janela total ${TOTAL}s ($((TOTAL/60)) min), ~${PER_SPIDER}s ($((PER_SPIDER/60)) min) por spider — db: $COUNT_BEFORE acórdãos ==="

for s in "${SPIDERS[@]}"; do
  NOW=$(date +%s)
  if [ $NOW -ge $END ]; then
    echo "=== $(date) Tempo esgotado antes de $s; saltar ==="
    continue
  fi
  REMAINING=$((END - NOW))
  # Timeout: o menor entre PER_SPIDER e tempo restante (último spider apanha o resto)
  TIMEOUT=$PER_SPIDER
  [ $REMAINING -lt $TIMEOUT ] && TIMEOUT=$REMAINING

  echo "--- $(date) $s (timeout ${TIMEOUT}s ≈ $((TIMEOUT/60)) min) ---"
  docker compose -f docker-compose.prod.yml --profile crawl run --rm crawler \
    scrapy crawl "$s" \
    -s CLOSESPIDER_TIMEOUT=$TIMEOUT \
    -s DOWNLOAD_DELAY=2.0 \
    -s CONCURRENT_REQUESTS=4 \
    2>&1 | grep -E 'item_scraped_count|finish_reason|Failed to process' | head -3
done

echo "=== $(date) Re-indexing Meilisearch (incremental) ==="
docker compose -f docker-compose.prod.yml --profile crawl run --rm crawler \
  python -m scripts.index_meilisearch 2>&1 | tail -3

ELAPSED=$(( $(date +%s) - START ))
COUNT_AFTER=$(docker compose -f docker-compose.prod.yml exec -T db psql -U postgres -d togga -t -A -c "SELECT COUNT(*) FROM acordaos;" | tr -d '[:space:]')
NOVOS=$(( COUNT_AFTER - COUNT_BEFORE ))

echo "=== $(date) DONE — total ${ELAPSED}s, +${NOVOS} novos (db: $COUNT_AFTER) ==="

docker compose -f docker-compose.prod.yml exec -T db psql -U postgres -d togga -c \
  "INSERT INTO admin_audit_log (admin_id, acao, detalhes) VALUES (NULL, 'system_overnight_crawl', '{\"duracao_seg\": $ELAPSED, \"novos\": $NOVOS, \"total\": $COUNT_AFTER}'::jsonb);" \
  > /dev/null 2>&1 || true
