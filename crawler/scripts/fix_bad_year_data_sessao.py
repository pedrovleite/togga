"""One-off: re-extrai data_sessao de acordãos com ano < 1000.

DGSI ocasionalmente publica datas com ano truncado tipo "0201-06-29"
em vez de "2017-06-29". A data real está nos últimos parágrafos do
texto integral, junto às assinaturas. Este script lê esses, aplica
extract_decision_date_from_text e faz UPDATE.

Idempotente: só toca em linhas com EXTRACT(YEAR FROM data_sessao) < 1000.
"""
import logging
import os
import sys

import psycopg2

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from parsers.normalizers import extract_decision_date_from_text

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)


def main():
    database_url = os.environ["DATABASE_URL"]
    conn = psycopg2.connect(database_url)
    conn.autocommit = False

    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT id, tribunal, processo, data_sessao, texto_integral
            FROM acordaos
            WHERE data_sessao IS NOT NULL
              AND EXTRACT(YEAR FROM data_sessao) < 1000
              AND removed_at IS NULL
            """
        )
        rows = cur.fetchall()

    logger.info("Found %d acordãos with mangled year", len(rows))

    fixed = 0
    skipped = 0
    for row_id, tribunal, processo, data_sessao, texto in rows:
        recovered = extract_decision_date_from_text(texto or "")
        if not recovered:
            logger.warning(
                "%s/%s (id=%s, current=%s): no date pattern found — skipping",
                tribunal, processo, row_id, data_sessao,
            )
            skipped += 1
            continue

        logger.info(
            "%s/%s (id=%s): %s → %s",
            tribunal, processo, row_id, data_sessao, recovered,
        )
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE acordaos SET data_sessao = %s, atualizado_em = NOW() WHERE id = %s",
                (recovered, row_id),
            )
        fixed += 1

    conn.commit()
    conn.close()
    logger.info("Done: %d fixed, %d skipped", fixed, skipped)


if __name__ == "__main__":
    main()
