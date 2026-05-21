"""Audit coverage: compara grid DGSI vs DB e identifica items missing.

Motivação: a paginação Lotus Notes do DGSI não é estável — items podem
deslizar entre `Start=N` windows entre crawls, ficando invisíveis ao
spider que avança o cursor sequencialmente. Resultado: ~1-2% dos
acordaos podem ficar permanentemente missing mesmo após múltiplas
recovery runs (visto em TRG 1.3% gap após 2× force_backfill de 12h).

Este script faz:
  1. Probe completo do grid de um tribunal (todos os Start values).
  2. Coleciona o set de hex IDs únicos (`a4eb25dd2ed...` no URL).
  3. Compara com hex IDs já presentes na BD (`url_original` field).
  4. Escreve URLs missing num ficheiro, prontos para o spider apanhar.

Uso:
    docker compose -f docker-compose.prod.yml --profile crawl run --rm crawler \\
        python -m scripts.audit_coverage --tribunal TRG --output /tmp/missing.txt

    docker compose -f docker-compose.prod.yml --profile crawl run --rm crawler \\
        scrapy crawl trg -a audit_urls_file=/tmp/missing.txt

Saída inclui counts: grid_total, db_total, missing.
"""

from __future__ import annotations

import argparse
import importlib
import logging
import os
import re
import sys
import time
from typing import Optional

import psycopg2
import requests

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

# Lotus Notes hex IDs (32 hex chars) no URL: `/<view_id>/<doc_id>?OpenDocument`.
_HEX_ID_RE = re.compile(r"([0-9a-f]{32})", re.IGNORECASE)

PAGE_SIZE = 100
REQUEST_TIMEOUT = 30
USER_AGENT = "Mozilla/5.0 (Togga-audit)"


def get_spider_config(tribunal: str) -> tuple[str, str]:
    """Carrega base_url + view_id do spider correspondente.

    Evita re-hardcoded e mantém audit alinhado com o spider real.
    """
    code = tribunal.lower()
    module = importlib.import_module(f"togga_crawler.spiders.{code}_spider")
    # Spider class é o único que herda BaseDGSISpider no módulo.
    for name in dir(module):
        obj = getattr(module, name)
        if (
            isinstance(obj, type)
            and getattr(obj, "name", None) == code
            and hasattr(obj, "base_url")
            and hasattr(obj, "view_id")
        ):
            return obj.base_url, obj.view_id
    raise RuntimeError(f"Não encontrei classe spider para tribunal={tribunal}")


def crawl_grid_ids(
    base_url: str,
    view_id: str,
    delay: float = 1.5,
    max_start: Optional[int] = None,
    min_start_floor: Optional[int] = None,
    max_http_fails: int = 5,
) -> set[str]:
    """Varrer grid sequencialmente até obter 2 páginas vazias consecutivas.

    Separa "página real vazia" (HTTP 200 + 0 novos IDs) de "fetch
    falhado" (timeout / 5xx / connection reset). Só `consecutive_real_empty
    >= 2` aborta o probe — HTTP fails só logam e contam num counter
    separado. Aborta hard se `consecutive_http_fail >= max_http_fails`
    (problema de conectividade, não fim do grid).

    `min_start_floor`: blinda contra abort prematuro quando o universe
    declarado em `tribunal_source_universe` é maior do que o `Start`
    actual. Útil para tribunais com gaps internos no grid Lotus Notes.

    Retorna set de hex IDs únicos encontrados.
    """
    ids: set[str] = set()
    start = 1
    consecutive_real_empty = 0
    consecutive_http_fail = 0
    pages = 0

    while True:
        if max_start and start > max_start:
            logger.info("max_start cap reached at %d", start)
            break

        url = f"{base_url}/{view_id}?OpenView&Start={start}&Count={PAGE_SIZE}"
        fetch_ok = True
        try:
            r = requests.get(
                url,
                timeout=REQUEST_TIMEOUT,
                headers={"User-Agent": USER_AGENT},
                allow_redirects=True,
            )
            r.raise_for_status()
            # IDs aparecem múltiplas vezes no HTML (links + form actions);
            # set() collapsa.
            page_ids = set(_HEX_ID_RE.findall(r.text))
            # Filtrar o próprio view_id que aparece sempre como hex de 32.
            page_ids.discard(view_id.lower())
        except Exception as e:
            fetch_ok = False
            page_ids = set()
            consecutive_http_fail += 1
            logger.warning(
                "Start=%d HTTP fail (%d/%d): %s",
                start, consecutive_http_fail, max_http_fails, e,
            )
            if consecutive_http_fail >= max_http_fails:
                logger.error(
                    "%d HTTP fails seguidos — abort (não chegou ao fim do grid).",
                    consecutive_http_fail,
                )
                break
        if fetch_ok:
            consecutive_http_fail = 0

        new_ids = page_ids - ids
        if fetch_ok and not new_ids:
            consecutive_real_empty += 1
            logger.info(
                "  Start=%d: 0 new (cumulative %d, real_empty=%d)",
                start, len(ids), consecutive_real_empty,
            )
            # Floor garante que não abortamos antes do universe declarado.
            past_floor = (
                min_start_floor is None or start >= min_start_floor
            )
            if consecutive_real_empty >= 2 and past_floor:
                logger.info(
                    "2 páginas consecutivas sem IDs novos (>= floor %s) — fim do grid",
                    min_start_floor,
                )
                break
        elif fetch_ok:
            consecutive_real_empty = 0
            ids.update(new_ids)
            logger.info(
                "  Start=%d: +%d (cumulative %d)", start, len(new_ids), len(ids),
            )

        pages += 1
        start += PAGE_SIZE
        time.sleep(delay)

    logger.info("Grid scan completo: %d IDs únicos em %d pages", len(ids), pages)
    return ids


def get_db_ids(conn, tribunal: str) -> set[str]:
    """Extrair hex IDs dos `url_original` na BD para um tribunal."""
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT url_original FROM acordaos
            WHERE tribunal = %s AND removed_at IS NULL
              AND url_original IS NOT NULL
            """,
            (tribunal,),
        )
        ids = set()
        for (url,) in cur.fetchall():
            # O view_id também é hex de 32 — apanhamos o ÚLTIMO match
            # (que é o doc_id, depois do view_id no path).
            matches = _HEX_ID_RE.findall(url)
            if matches:
                ids.add(matches[-1].lower())
    return ids


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tribunal", required=True, help="ex: TRG, TCON")
    p.add_argument("--output", default="/tmp/audit_missing.txt",
                   help="Ficheiro de saída com URLs missing")
    p.add_argument("--delay", type=float, default=1.5,
                   help="Delay entre requests grid (s, default 1.5)")
    p.add_argument("--max-start", type=int, default=None,
                   help="Cap defensivo no Start (default sem cap)")
    args = p.parse_args()

    tribunal = args.tribunal.upper()

    db_url = os.environ.get("DATABASE_URL")
    if not db_url:
        logger.error("DATABASE_URL not set")
        return 1

    try:
        base_url, view_id = get_spider_config(tribunal)
    except Exception as e:
        logger.error("Spider config não encontrada: %s", e)
        return 1

    logger.info(
        "Audit %s: base_url=%s view_id=%s", tribunal, base_url, view_id,
    )

    # Universe declarado em DB (quando existe) → blinda probe contra
    # abort prematuro por 2 transientes HTTP nas primeiras pages.
    conn = psycopg2.connect(db_url)
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT universe_size
                FROM tribunal_source_universe
                WHERE tribunal = %s AND source = 'dgsi'
                """,
                (tribunal,),
            )
            row = cur.fetchone()
            universe_floor = row[0] if row else None
        if universe_floor:
            logger.info(
                "universe floor (de tribunal_source_universe): %d",
                universe_floor,
            )
        grid_ids = crawl_grid_ids(
            base_url, view_id,
            delay=args.delay,
            max_start=args.max_start,
            min_start_floor=universe_floor,
        )
        db_ids = get_db_ids(conn, tribunal)

        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO tribunal_source_universe
                  (tribunal, source, universe_size, updated_at)
                VALUES (%s, 'dgsi', %s, NOW())
                ON CONFLICT (tribunal, source) DO UPDATE
                SET universe_size = GREATEST(
                        tribunal_source_universe.universe_size,
                        EXCLUDED.universe_size
                    ),
                    updated_at = NOW()
                """,
                (tribunal, len(grid_ids)),
            )
        conn.commit()
        logger.info("tribunal_source_universe %s/dgsi ← %d", tribunal, len(grid_ids))
    finally:
        conn.close()

    missing = grid_ids - db_ids
    extra_in_db = db_ids - grid_ids  # IDs em DB mas não no grid actual

    logger.info("=" * 60)
    logger.info("Resultado audit %s:", tribunal)
    logger.info("  Grid universe: %d", len(grid_ids))
    logger.info("  Database:      %d", len(db_ids))
    logger.info("  Missing:       %d (em grid mas não em DB)", len(missing))
    logger.info("  Extra em DB:   %d (em DB mas não no grid — soft-deleted?)",
                len(extra_in_db))
    logger.info("=" * 60)

    if missing:
        with open(args.output, "w") as f:
            for hex_id in sorted(missing):
                url = f"{base_url}/{view_id}/{hex_id}?OpenDocument"
                f.write(url + "\n")
        logger.info("URLs missing → %s", args.output)
        logger.info(
            "Apanhar com: scrapy crawl %s -a audit_urls_file=%s",
            tribunal.lower(), args.output,
        )
    else:
        logger.info("Sem missing — coverage 100%%")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
