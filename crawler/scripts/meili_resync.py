"""Meili delta-sync: apanha rows criados entre v1 e v2 swap window.

Durante o blue/green re-index (~30min wall), novos acórdãos publicados
pela `daily-update` cron entram em DB v1 mas não no v2 (v2 só vê o
snapshot inicial). Este script compara count e adiciona os faltantes.

Estratégia: para cada `id` em DB que NÃO está no Meili, adiciona.
Custo: 1 query DB + count Meili + N inserts. Wall < 2min para < 100
rows missing.

Story 5.2 do PRD multi-acórdão.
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

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(_HERE))  # crawler/
sys.path.insert(0, _HERE)                   # crawler/scripts/

from index_meilisearch import transform_row as build_document, BATCH_SIZE  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)


def get_meili_ids(client, index_name: str, batch: int = 10000) -> set[int]:
    """Pega o set de IDs actualmente em Meili."""
    idx = client.index(index_name)
    ids: set[int] = set()
    offset = 0
    while True:
        docs = idx.get_documents({
            "limit": batch,
            "offset": offset,
            "fields": ["id"],
        })
        results = docs.results
        if not results:
            break
        for d in results:
            ids.add(int(d["id"]))
        offset += batch
        logger.info("  fetched %d IDs from %s", len(ids), index_name)
        if len(results) < batch:
            break
    return ids


def get_db_rows(conn, since_ids: set[int]):
    """Pega rows do DB cujo `id` está em `since_ids`."""
    if not since_ids:
        return []
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute(
        """
        SELECT a.id, a.tribunal, a.processo, a.relator, a.data_sessao,
               a.data_sessao_precisao, a.votacao,
               a.area_tematica, a.seccao, a.sumario, a.texto_integral,
               a.meio_processual, a.decisao_resumo, a.atualizado_em,
               a.url_original,
               ARRAY(SELECT d.nome FROM acordao_descritores ad
                     JOIN descritores d ON d.id = ad.descritor_id
                     WHERE ad.acordao_id = a.id) AS descritores
        FROM acordaos a
        WHERE a.id = ANY(%s) AND a.removed_at IS NULL
        """,
        (list(since_ids),),
    )
    rows = cur.fetchall()
    cur.close()
    return rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--alias", default="acordaos")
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
        # DB ids
        with conn.cursor() as c:
            c.execute("SELECT id FROM acordaos WHERE removed_at IS NULL")
            db_ids = {row[0] for row in c.fetchall()}
        logger.info("DB active rows: %d", len(db_ids))

        # Meili ids
        started = time.time()
        meili_ids = get_meili_ids(client, args.alias)
        logger.info("Meili %s docs: %d (fetched in %.0fs)",
                    args.alias, len(meili_ids), time.time() - started)

        # Diff
        missing = db_ids - meili_ids
        extra = meili_ids - db_ids
        logger.info("Missing in Meili (need to add): %d", len(missing))
        logger.info("Extra in Meili (orphaned, will delete): %d", len(extra))

        if not missing and not extra:
            logger.info("Already in sync — nothing to do")
            return 0

        idx = client.index(args.alias)

        # Add missing
        if missing:
            rows = get_db_rows(conn, missing)
            batch = []
            for r in rows:
                batch.append(build_document(r))
                if len(batch) >= BATCH_SIZE:
                    idx.add_documents(batch)
                    batch = []
            if batch:
                idx.add_documents(batch)
            logger.info("Added %d missing docs", len(rows))

        # Delete extras (orphaned in Meili)
        if extra:
            idx.delete_documents(list(extra))
            logger.info("Deleted %d orphaned docs", len(extra))

        logger.info("Done. Wall: %.0fs", time.time() - started)
        return 0
    finally:
        conn.close()


if __name__ == "__main__":
    raise SystemExit(main())
