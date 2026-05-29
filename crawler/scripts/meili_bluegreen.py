"""Meilisearch blue/green re-index para PRD multi-acórdão.

Cria index v2 sem tocar no v1, popula completamente, e faz swap
atómico de alias. 0 downtime de search.

Workflow:
  1. Pausar daily-update cron (operador, fora do script)
  2. Create acordaos_v2 com mesma config do acordaos current
  3. Populate full do DB
  4. Verify count v2 vs DB
  5. Swap alias acordaos → acordaos_v2 (atómico)
  6. Run delta-sync para apanhar rows criados durante o re-index
  7. Drop acordaos_v1 (legacy)
  8. Re-arrancar daily-update cron (operador)

Story 5.1 do PRD multi-acórdão.
"""

from __future__ import annotations

import argparse
import logging
import os
import sys
import time

import meilisearch
import psycopg2
import psycopg2.extras

# Add parent + scripts dirs to path (scripts/ não é package).
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(_HERE))  # crawler/
sys.path.insert(0, _HERE)                   # crawler/scripts/

# Reusar funções do index_meilisearch.py. Função canónica é
# `transform_row` (legacy naming).
from index_meilisearch import (  # noqa: E402
    INDEX_SETTINGS,
    transform_row as build_document,
    BATCH_SIZE,
    add_documents_with_retry,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)


def create_v2_index(client, v2_name: str):
    """Cria index v2 com mesma config."""
    try:
        client.create_index(v2_name, {"primaryKey": "id"})
        logger.info("Created index %s", v2_name)
    except meilisearch.errors.MeilisearchApiError as e:
        if "index_already_exists" in str(e):
            logger.info("%s already exists — clearing for fresh populate", v2_name)
            client.index(v2_name).delete_all_documents()
        else:
            raise
    index = client.index(v2_name)
    index.update_settings(INDEX_SETTINGS)
    logger.info("Settings applied to %s", v2_name)
    return index


def populate_v2(index, conn, batch_size: int = BATCH_SIZE):
    """Popula v2 com todas as rows acordaos não-deleted."""
    cur = conn.cursor(name="meili_bluegreen_cursor",
                      cursor_factory=psycopg2.extras.RealDictCursor)
    cur.itersize = batch_size
    cur.execute(
        """
        SELECT a.id, a.tribunal, a.processo, a.relator, a.data_sessao,
               a.data_sessao_precisao, a.votacao,
               a.area_tematica, a.seccao, a.sumario, a.texto_integral,
               a.meio_processual, a.decisao_resumo, a.atualizado_em,
               a.url_original, a.criado_em,
               ARRAY(SELECT d.nome FROM acordao_descritores ad
                     JOIN descritores d ON d.id = ad.descritor_id
                     WHERE ad.acordao_id = a.id) AS descritores
        FROM acordaos a
        WHERE a.removed_at IS NULL
        ORDER BY a.id
        """
    )
    batch = []
    total = 0
    started = time.time()
    for row in cur:
        batch.append(build_document(row))
        if len(batch) >= batch_size:
            add_documents_with_retry(index, batch)
            total += len(batch)
            if total % 5000 == 0:
                logger.info("  %d docs indexed (%.0fs elapsed)",
                            total, time.time() - started)
            batch = []
    if batch:
        index.add_documents(batch)
        total += len(batch)
    cur.close()
    logger.info("Populated v2 with %d docs (%.0fs)", total, time.time() - started)
    return total


def wait_for_tasks(client, max_wait_s: int = 600):
    """Espera tarefas pendentes do Meili terminarem."""
    logger.info("Waiting for Meili tasks to complete...")
    elapsed = 0
    while elapsed < max_wait_s:
        tasks = client.get_tasks({"statuses": "enqueued,processing", "limit": 1})
        if tasks.results == []:
            logger.info("All tasks done.")
            return True
        time.sleep(2)
        elapsed += 2
    logger.warning("Timeout (%ds) waiting for tasks — proceeding cautiously", max_wait_s)
    return False


def swap_alias(client, alias: str, target: str):
    """Swap alias atómico via Meili API.

    Meili 1.x não tem aliases nativos — usamos o pattern "rename":
    1. Delete old index com nome=alias (mas keep target=alias)
    2. swap_indexes para trocar nomes

    Em vez disso, mais simples: usar swap_indexes API que existe em
    Meili 1.x+.
    """
    logger.info("Swapping %s ↔ %s atomically...", alias, target)
    client.swap_indexes([{"indexes": [alias, target]}])
    wait_for_tasks(client)
    logger.info("Swap done. Old %s data now no longer the primary.", alias)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--alias", default="acordaos", help="Alias name")
    p.add_argument("--v2", default="acordaos_v2", help="Target v2 index")
    p.add_argument("--batch-size", type=int, default=BATCH_SIZE)
    p.add_argument("--skip-drop-v1", action="store_true",
                   help="Keep old v1 index after swap (safety)")
    args = p.parse_args()

    db_url = os.environ.get("DATABASE_URL")
    meili_url = os.environ.get("MEILISEARCH_URL", "http://localhost:7700")
    meili_key = os.environ.get("MEILI_MASTER_KEY", "")
    if not db_url:
        logger.error("DATABASE_URL not set")
        return 1

    client = meilisearch.Client(meili_url, meili_key, timeout=30)
    conn = psycopg2.connect(db_url)

    try:
        logger.info("=== Blue/Green re-index ===")
        logger.info("alias=%s target=%s", args.alias, args.v2)

        # Step 1: create + populate v2
        v2_index = create_v2_index(client, args.v2)
        total = populate_v2(v2_index, conn, args.batch_size)
        wait_for_tasks(client)

        # Step 2: count check
        v2_stats = v2_index.get_stats()
        v2_count = v2_stats.number_of_documents
        with conn.cursor() as c:
            c.execute("SELECT COUNT(*) FROM acordaos WHERE removed_at IS NULL")
            db_count = c.fetchone()[0]
        logger.info("v2 docs=%d, db active rows=%d, populate total=%d",
                    v2_count, db_count, total)
        if v2_count < db_count * 0.95:
            logger.error("v2 count %d < 95%% of DB count %d — abort swap",
                         v2_count, db_count)
            return 1

        # Step 3: swap
        swap_alias(client, args.alias, args.v2)

        # Step 4: drop old v1 (now named acordaos_v2 after swap)
        if not args.skip_drop_v1:
            try:
                client.index(args.v2).delete()
                logger.info("Dropped old v1 index (now named %s)", args.v2)
            except Exception:
                logger.warning("Failed to drop old v1 — manual cleanup", exc_info=True)

        logger.info("=== Blue/green done ===")
        logger.info("Next step: run meili_resync.py to catch rows created during reindex")
        return 0
    finally:
        conn.close()


if __name__ == "__main__":
    raise SystemExit(main())
