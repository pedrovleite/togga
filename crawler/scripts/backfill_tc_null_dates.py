"""One-off: backfill data_sessao para acordaos TC com data_sessao IS NULL.

Estratégia em 2 passos:
1. Re-parse `texto_integral` com parser actualizado (PRs #120, #122, #123)
   — extrai date signature quando existe → precisão 'exact'
2. Fallback ao ano extraído do URL (`/tc/acordaos/YYYYNNNN.html`) quando
   texto não tem signature — guarda `YYYY-01-01` + precisão 'year_only'.

Migration 020 adiciona `data_sessao_precisao` para distinguir.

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
from parsers.tc_parser import _parse_lisboa_date, _year_from_url  # noqa: E402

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
                SELECT id, texto_integral, url_original
                FROM acordaos
                WHERE tribunal = 'TC'
                  AND source = 'tc_official'
                  AND removed_at IS NULL
                  AND data_sessao IS NULL
                """
            )
            rows = cur.fetchall()

        logger.info("Found %d acordaos to backfill", len(rows))

        exact = 0
        year_only = 0
        still_null = 0
        batch: list[tuple[str, str, int]] = []  # (date, precisao, id)
        for row_id, texto, url in rows:
            data_sessao = _parse_lisboa_date(texto or "")
            if data_sessao:
                batch.append((data_sessao, "exact", row_id))
                exact += 1
            else:
                # Fallback: ano do URL → YYYY-01-01 + precisão year_only
                year = _year_from_url(url or "")
                if year:
                    batch.append((f"{year:04d}-01-01", "year_only", row_id))
                    year_only += 1
                else:
                    still_null += 1

            if len(batch) >= BATCH_SIZE:
                _flush(conn, batch)
                logger.info(
                    "Committed batch — exact=%d year_only=%d still_null=%d",
                    exact, year_only, still_null,
                )
                batch = []

        if batch:
            _flush(conn, batch)

        logger.info(
            "Done. Total %d acordaos: exact=%d year_only=%d still_null=%d",
            len(rows), exact, year_only, still_null,
        )
        return 0
    finally:
        conn.close()


def _flush(conn, batch: list[tuple[str, str, int]]) -> None:
    with conn.cursor() as cur:
        cur.executemany(
            "UPDATE acordaos SET data_sessao = %s, data_sessao_precisao = %s WHERE id = %s",
            batch,
        )
    conn.commit()


if __name__ == "__main__":
    raise SystemExit(main())
