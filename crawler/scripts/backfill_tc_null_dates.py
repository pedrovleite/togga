"""One-off: re-parse data_sessao para acordaos TC com data_sessao IS NULL.

Lê `texto_integral` da DB e corre o parser actualizado (PR #120) para
extrair a data. UPDATE em batches com COMMIT por lote.

Usage:
    docker compose -f docker-compose.prod.yml --profile crawl run --rm crawler \\
        python -m scripts.backfill_tc_null_dates
"""
from __future__ import annotations

import logging
import os
import sys

import psycopg2

# Garantir que importamos a versão actualizada do parser.
sys.path.insert(0, "/app")
from parsers.tc_parser import _parse_lisboa_date  # noqa: E402

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

BATCH_SIZE = 100


def main() -> int:
    db_url = os.environ.get("DATABASE_URL")
    if not db_url:
        logger.error("DATABASE_URL not set")
        return 1

    conn = psycopg2.connect(db_url)
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, texto_integral
                FROM acordaos
                WHERE tribunal = 'TC'
                  AND source = 'tc_official'
                  AND removed_at IS NULL
                  AND data_sessao IS NULL
                  AND texto_integral IS NOT NULL
                """
            )
            rows = cur.fetchall()

        logger.info("Found %d acordaos to retry parse", len(rows))

        fixed = 0
        still_null = 0
        batch: list[tuple[str, int]] = []
        for row_id, texto in rows:
            data_sessao = _parse_lisboa_date(texto or "")
            if data_sessao:
                batch.append((data_sessao, row_id))
                fixed += 1
            else:
                still_null += 1

            if len(batch) >= BATCH_SIZE:
                _flush(conn, batch)
                logger.info("Committed batch — fixed=%d still_null=%d", fixed, still_null)
                batch = []

        if batch:
            _flush(conn, batch)

        logger.info(
            "Done. Total %d acordaos: fixed=%d still_null=%d (these need re-fetch)",
            len(rows), fixed, still_null,
        )
        return 0
    finally:
        conn.close()


def _flush(conn, batch: list[tuple[str, int]]) -> None:
    with conn.cursor() as cur:
        cur.executemany(
            "UPDATE acordaos SET data_sessao = %s WHERE id = %s",
            batch,
        )
    conn.commit()


if __name__ == "__main__":
    raise SystemExit(main())
