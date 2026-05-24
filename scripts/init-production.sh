#!/bin/bash
set -e

echo "=== Togga — Inicialização de produção ==="
echo ""

# 1. Start core services
echo "[1/4] A levantar serviços base..."
docker compose -f docker-compose.prod.yml up -d db meilisearch redis
echo "A aguardar que os serviços fiquem healthy..."
sleep 10

# 2. Start API and frontend
echo "[2/4] A levantar API e frontend..."
docker compose -f docker-compose.prod.yml up -d api frontend nginx
sleep 5

# 3. Run initial scrape (STJ only, 100 acordaos for quick start)
echo "[3/4] Scrape inicial (STJ, 100 acórdãos para arrancar)..."
docker compose -f docker-compose.prod.yml --profile crawl run --rm crawler \
  scrapy crawl stj -a limit=100

# 4. Index in Meilisearch
echo "[4/4] A indexar no Meilisearch..."
docker compose -f docker-compose.prod.yml --profile crawl run --rm crawler \
  python -m scripts.index_meilisearch --full

echo ""
echo "=== Togga está live! ==="
echo "Para scrape completo em background:"
echo "  docker compose -f docker-compose.prod.yml --profile crawl run -d crawler python -m scripts.crawl_all"
echo ""
echo "Para re-indexar (correr periodicamente):"
echo "  docker compose -f docker-compose.prod.yml --profile crawl run --rm crawler python -m scripts.index_meilisearch"
