#!/usr/bin/env python3
"""Recovery one-shot: sincroniza descritores de acórdãos TC para o Meilisearch.

Problema: o tc_backfill_descritores.py não tocava em `atualizado_em`, logo
o delta-index nunca apanhava os novos links e o Meili ficava com
`descritores:[]` para acórdãos TC.

Este script faz o recovery pontual:
1. Selecciona todos os acórdãos TC com pelo menos 1 descritor na BD.
2. Faz upsert no Meili com os dados actuais (incluindo descritores).

Idempotente — pode correr mais do que uma vez sem dano.
Após a Story 1 (atualizado_em no backfill) este script não deve ser
necessário de novo; manter como utilitário de emergência.

Uso:
    DATABASE_URL=postgresql://... MEILISEARCH_URL=http://localhost:7700 \\
        MEILI_MASTER_KEY=... python -m scripts.sync_tc_descritores_meili
"""

from __future__ import annotations

import logging
import os
import sys
import time

import meilisearch
import psycopg2
import psycopg2.extras

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(_HERE))
sys.path.insert(0, _HERE)

from index_meilisearch import transform_row, BATCH_SIZE, add_documents_with_retry  # noqa: E402

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

QUERY = """
    SELECT
        a.id, a.tribunal, a.processo, a.relator,
        a.data_sessao, a.data_sessao_precisao,
        a.votacao, a.area_tematica, a.seccao,
        a.sumario, a.texto_integral,
        a.meio_processual, a.decisao_resumo,
        a.atualizado_em, a.criado_em, a.url_original,
        ARRAY_AGG(d.nome ORDER BY d.nome) AS descritores
    FROM acordaos a
    JOIN acordao_descritores ad ON ad.acordao_id = a.id
    JOIN descritores d ON d.id = ad.descritor_id
    WHERE a.tribunal = 'TC' AND a.removed_at IS NULL
    GROUP BY a.id
    ORDER BY a.id
"""


def main() -> int:
    db_url = os.environ.get("DATABASE_URL")
    meili_url = os.environ.get("MEILISEARCH_URL", "http://localhost:7700")
    meili_key = os.environ.get("MEILI_MASTER_KEY", "")
    alias = os.environ.get("MEILI_INDEX", "acordaos")

    if not db_url:
        logger.error("DATABASE_URL não definida.")
        return 1

    client = meilisearch.Client(meili_url, meili_key, timeout=30)
    index = client.index(alias)

    conn = psycopg2.connect(db_url)
    started = time.time()

    try:
        cur = conn.cursor(
            name="sync_tc_descritores",
            cursor_factory=psycopg2.extras.RealDictCursor,
        )
        cur.itersize = BATCH_SIZE
        cur.execute(QUERY)

        total = 0
        batch: list[dict] = []

        while True:
            rows = cur.fetchmany(BATCH_SIZE)
            if not rows:
                break
            for row in rows:
                batch.append(transform_row(row))
            if len(batch) >= BATCH_SIZE:
                add_documents_with_retry(index, batch)
                total += len(batch)
                logger.info("Enviados %d docs para Meili...", total)
                batch = []

        if batch:
            add_documents_with_retry(index, batch)
            total += len(batch)

        cur.close()
        logger.info(
            "Done. %d acórdãos TC actualizados no Meili em %.0fs.",
            total, time.time() - started,
        )
        return 0
    finally:
        conn.close()


if __name__ == "__main__":
    raise SystemExit(main())
