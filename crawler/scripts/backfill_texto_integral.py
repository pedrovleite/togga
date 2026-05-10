#!/usr/bin/env python3
"""Backfill texto_integral para acórdãos crawled antes do fix ExpandSection.

A DGSI Lotus Notes serve a section "Texto Integral" colapsada por defeito;
até ao fix d1beff2~1 o crawler guardava só labels/sentinels. Este script
re-fetch cada URL com &ExpandSection=1 e atualiza texto_integral + hash.

Idempotente: o WHERE filtra rows já preenchidos, pode ser interrompido e
retomado. Conservador a 2s/req (igual ao spider).

Em prod corre dentro do container do crawler:

    docker compose -f docker-compose.prod.yml --profile crawl run --rm crawler \\
        python -m scripts.backfill_texto_integral --dry-run

    docker compose -f docker-compose.prod.yml --profile crawl run --rm crawler \\
        python -m scripts.backfill_texto_integral --tribunal STJ --limit 2000

Em dev local (com .venv ativo e DATABASE_URL apontando ao docker compose):

    python -m scripts.backfill_texto_integral --limit 50
"""

import argparse
import logging
import os
import sys
import time

import psycopg2
import requests

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from parsers.acordao_parser import parse_acordao  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

USER_AGENT = "togga-backfill/1.0 (+https://togga.pt)"
HTTP_TIMEOUT = 30
DEFAULT_DELAY = 2.0
DEFAULT_BATCH = 50
# Rows whose texto_integral is shorter than this are considered missing and
# eligible for refetch. ~200 covers the "S" sentinel and small label leaks.
MIN_TEXTO_LEN = 200

UPDATE_SQL = """
    UPDATE acordaos
    SET texto_integral = %s,
        hash_conteudo  = %s,
        texto_integral_unavailable = FALSE,
        atualizado_em  = NOW()
    WHERE id = %s
"""

# Marca um acordao como "DGSI confirma que não tem texto integral".
# Aplicado quando o backfill faz re-fetch e continua a apanhar
# texto curto, mas há sumário/decisão preenchidos (heurística da
# Story 11.9 — distingue "DGSI sem texto" de "parsing falhou").
MARK_UNAVAILABLE_SQL = """
    UPDATE acordaos
    SET texto_integral_unavailable = TRUE,
        atualizado_em = NOW()
    WHERE id = %s
"""


def with_expand_section(url: str) -> str:
    """Mirror of base_spider._with_expand_section to keep behaviour aligned."""
    if "ExpandSection" in url:
        return url
    sep = "&" if "?" in url else "?"
    return f"{url}{sep}ExpandSection=1"


def select_candidates(conn, tribunal=None, limit=None):
    sql = """
        SELECT id, tribunal, url_original
        FROM acordaos
        WHERE (texto_integral IS NULL OR LENGTH(COALESCE(texto_integral, '')) < %s)
    """
    params = [MIN_TEXTO_LEN]
    if tribunal:
        sql += " AND tribunal = %s"
        params.append(tribunal.upper())
    sql += " ORDER BY id"
    if limit is not None:
        sql += " LIMIT %s"
        params.append(limit)

    with conn.cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchall()


def main():
    parser = argparse.ArgumentParser(description="Backfill texto_integral.")
    parser.add_argument("--limit", type=int, default=None, help="Máximo de rows a processar.")
    parser.add_argument("--tribunal", type=str, default=None, help="Filtrar por tribunal (ex: STJ).")
    parser.add_argument("--delay", type=float, default=DEFAULT_DELAY, help="Segundos entre requests.")
    parser.add_argument("--batch", type=int, default=DEFAULT_BATCH, help="Tamanho de batch para commit.")
    parser.add_argument("--dry-run", action="store_true", help="Não escreve; só conta candidatos.")
    args = parser.parse_args()

    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        logger.error("DATABASE_URL not set.")
        sys.exit(1)

    conn = psycopg2.connect(database_url)
    conn.autocommit = False

    rows = select_candidates(conn, tribunal=args.tribunal, limit=args.limit)
    logger.info(
        "Candidatos: %d (tribunal=%s, limit=%s, delay=%.1fs, batch=%d)",
        len(rows), args.tribunal, args.limit, args.delay, args.batch,
    )

    if args.dry_run or not rows:
        conn.close()
        return

    eta_total = len(rows) * args.delay
    logger.info("ETA mínimo (puro rate-limit): %.0fs (~%.1f min)", eta_total, eta_total / 60)

    session = requests.Session()
    session.headers["User-Agent"] = USER_AGENT

    ok = failed = skipped = 0
    pending = 0
    start = time.time()

    try:
        with conn.cursor() as cur:
            for i, (id_, tribunal, url_original) in enumerate(rows, start=1):
                fetch_url = with_expand_section(url_original)
                try:
                    resp = session.get(fetch_url, timeout=HTTP_TIMEOUT)
                    resp.raise_for_status()
                    parsed = parse_acordao(resp.content, tribunal)

                    if not parsed:
                        logger.warning("[%d/%d] %s/%d: parse falhou", i, len(rows), tribunal, id_)
                        skipped += 1
                    else:
                        texto = parsed.get("texto_integral") or ""
                        sumario = parsed.get("sumario") or ""
                        decisao = parsed.get("decisao_resumo") or ""
                        if len(texto) < MIN_TEXTO_LEN:
                            # DGSI confirms there is no texto_integral. If the
                            # acordão has a non-trivial sumário/decisão we can
                            # mark it unavailable_at_source (Story 11.9) so the
                            # frontend stops apologising about it.
                            if len(sumario) >= 50 or len(decisao) >= 50:
                                cur.execute(MARK_UNAVAILABLE_SQL, (id_,))
                                logger.info(
                                    "[%d/%d] %s/%d: marked unavailable (texto=%d, sumário=%d)",
                                    i, len(rows), tribunal, id_, len(texto), len(sumario),
                                )
                                pending += 1
                            else:
                                logger.warning(
                                    "[%d/%d] %s/%d: texto curto (%d chars) e sem sumário",
                                    i, len(rows), tribunal, id_, len(texto),
                                )
                            skipped += 1
                        else:
                            cur.execute(UPDATE_SQL, (texto, parsed.get("hash_conteudo"), id_))
                            ok += 1
                            pending += 1

                            if pending >= args.batch:
                                conn.commit()
                                pending = 0
                                elapsed = time.time() - start
                                rate = i / elapsed if elapsed > 0 else 0
                                eta = (len(rows) - i) / rate if rate > 0 else 0
                                logger.info(
                                    "Progresso %d/%d (ok=%d skip=%d fail=%d) — %.2f items/s, ETA %.0fs",
                                    i, len(rows), ok, skipped, failed, rate, eta,
                                )

                except requests.exceptions.RequestException as e:
                    logger.error("[%d/%d] %s/%d: HTTP error: %s", i, len(rows), tribunal, id_, e)
                    failed += 1
                except Exception:
                    logger.exception("[%d/%d] %s/%d: erro inesperado", i, len(rows), tribunal, id_)
                    conn.rollback()
                    pending = 0
                    failed += 1

                time.sleep(args.delay)

        if pending > 0:
            conn.commit()

    finally:
        elapsed = time.time() - start
        total = ok + skipped + failed
        logger.info(
            "DONE — %d ok, %d skipped, %d failed, %.0fs (%.2f items/s)",
            ok, skipped, failed, elapsed, total / max(elapsed, 1),
        )
        conn.close()


if __name__ == "__main__":
    main()
