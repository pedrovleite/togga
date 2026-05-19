"""Audit coverage tc_official: compara grid v22 vs DB e identifica missing.

Análogo a `audit_coverage.py` (DGSI), mas para o `tc_official` source:
acordaosv22.tribunalconstitucional.pt usa POST por ano com count exacto
no header ("Resultado da pesquisa: N registos"). Universo é
authoritative — substitui qualquer estimativa em
`tribunal_source_universe`.

Faz:
  1. Walk anos `--year-min..--year-max` (default 1983..ano-corrente).
  2. Para cada ano: POST page=1, parse N total + URLs; depois pages
     2..ceil(N/10) para coleccionar todos os URLs.
  3. Diff com `acordaos.url_original` em DB (source=tc_official).
  4. Escreve URLs missing para ficheiro + (opcional) refresca
     `tribunal_source_universe` com o universo real.

Uso:
    docker compose -f docker-compose.prod.yml --profile crawl run --rm crawler \\
        python -m scripts.audit_coverage_tc --output /tmp/tc_missing.txt

    docker compose -f docker-compose.prod.yml --profile crawl run --rm crawler \\
        scrapy crawl tc_official -a audit_urls_file=/tmp/tc_missing.txt

Custo: ~1.5s × Σ(ceil(N_ano/10)+1) ≈ 50-60min para gama completa.
"""

from __future__ import annotations

import argparse
import datetime as dt
import logging
import os
import re
import sys
import time
import urllib.parse

import psycopg2
import requests

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

BASE_V22 = "https://acordaosv22.tribunalconstitucional.pt"
USER_AGENT = "togga-crawler/1.0 (+https://togga.pt audit)"
REQUEST_TIMEOUT = 30
DEFAULT_DELAY = 1.5
PAGE_SIZE = 10  # v22 devolve 10 acórdãos por página.

# URL canónica: /tc/acordaos/YYYYNNNN.html — 8 dígitos.
_TC_URL_RE = re.compile(r"/tc/acordaos/(\d{8})\.html", re.IGNORECASE)
# Mesma regex aplicada ao href no grid (relativo ou absoluto).
_TC_HREF_RE = _TC_URL_RE
# "Resultado da pesquisa: 1.234 registos" — pontos como separador milhar.
_TOTAL_RE = re.compile(
    r"Resultado da pesquisa:\s*([\d.\s]+)\s*registos", re.IGNORECASE
)


def fetch_year_page(
    session: requests.Session, year: int, page: int
) -> requests.Response:
    data = {
        "AnoAcordaoInicio": str(year),
        "AnoAcordaoFim": str(year),
        "NumAcordaoInicio": "",
        "NumAcordaoFim": "",
        "NumProcessoInicio": "",
        "NumProcessoFim": "",
        "AnoProcessoInicio": "",
        "AnoProcessoFim": "",
        "DataAcordaoInicio": "",
        "DataAcordaoFim": "",
        "Especie": "",
        "Page": str(page),
    }
    body = urllib.parse.urlencode(data)
    return session.post(
        f"{BASE_V22}/PesquisaAcordao/ActualizaGridAcordaos",
        data=body,
        headers={
            "Content-Type": "application/x-www-form-urlencoded",
            "X-Requested-With": "XMLHttpRequest",
            "Accept": "text/html, */*; q=0.01",
            "Referer": f"{BASE_V22}/",
            "User-Agent": USER_AGENT,
        },
        timeout=REQUEST_TIMEOUT,
    )


def crawl_grid_ids(
    year_min: int,
    year_max: int,
    delay: float = DEFAULT_DELAY,
) -> tuple[set[str], dict[int, int]]:
    """Walks years e retorna (set de YYYYNNNN ids, per_year_total_dict).

    per_year_total_dict[year] = N declarado pelo grid (authoritative).
    """
    session = requests.Session()
    ids: set[str] = set()
    per_year_total: dict[int, int] = {}

    for year in range(year_max, year_min - 1, -1):
        try:
            r = fetch_year_page(session, year, 1)
            r.raise_for_status()
        except Exception as e:
            logger.warning("Ano %d page 1 falhou: %s — skipping", year, e)
            continue

        m = _TOTAL_RE.search(r.text)
        total = int(m.group(1).replace(".", "").replace(" ", "")) if m else 0
        per_year_total[year] = total

        page_ids = set(_TC_HREF_RE.findall(r.text))
        before = len(ids)
        ids.update(page_ids)
        logger.info(
            "Ano %d: total=%d, page 1 → +%d (cumulative %d)",
            year, total, len(ids) - before, len(ids),
        )

        if total == 0:
            time.sleep(delay)
            continue

        expected_pages = (total + PAGE_SIZE - 1) // PAGE_SIZE
        for page in range(2, expected_pages + 1):
            time.sleep(delay)
            try:
                r = fetch_year_page(session, year, page)
                r.raise_for_status()
            except Exception as e:
                logger.warning(
                    "Ano %d page %d falhou: %s — continuando", year, page, e
                )
                continue
            page_ids = set(_TC_HREF_RE.findall(r.text))
            before = len(ids)
            ids.update(page_ids)
            if (len(ids) - before) == 0:
                logger.debug(
                    "Ano %d page %d: 0 new (pode ser final)", year, page
                )

        time.sleep(delay)
        logger.info(
            "Ano %d feito: cumulative %d ids únicos", year, len(ids),
        )

    return ids, per_year_total


def get_db_ids(conn) -> set[str]:
    """Extrai YYYYNNNN dos `url_original` em DB para tc_official."""
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT url_original FROM acordaos
            WHERE tribunal='TC' AND source='tc_official'
              AND removed_at IS NULL
              AND url_original IS NOT NULL
            """
        )
        ids: set[str] = set()
        for (url,) in cur.fetchall():
            m = _TC_URL_RE.search(url or "")
            if m:
                ids.add(m.group(1))
    return ids


def upsert_universe(conn, total: int) -> None:
    """Actualiza `tribunal_source_universe` TC/tc_official com universo real."""
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO tribunal_source_universe (tribunal, source, universe_size, updated_at)
            VALUES ('TC', 'tc_official', %s, NOW())
            ON CONFLICT (tribunal, source) DO UPDATE
              SET universe_size = EXCLUDED.universe_size,
                  updated_at = EXCLUDED.updated_at
            """,
            (total,),
        )
    conn.commit()


def main() -> int:
    current_year = dt.date.today().year
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--year-min", type=int, default=1983)
    p.add_argument("--year-max", type=int, default=current_year)
    p.add_argument(
        "--output", default="/tmp/tc_official_missing.txt",
        help="Ficheiro de saída com URLs missing",
    )
    p.add_argument(
        "--delay", type=float, default=DEFAULT_DELAY,
        help=f"Delay entre requests (s, default {DEFAULT_DELAY})",
    )
    p.add_argument(
        "--update-universe", action="store_true",
        help="Refresca tribunal_source_universe TC/tc_official com o universo real",
    )
    args = p.parse_args()

    db_url = os.environ.get("DATABASE_URL")
    if not db_url:
        logger.error("DATABASE_URL not set")
        return 1

    logger.info(
        "Audit tc_official: anos %d..%d delay=%.1fs",
        args.year_min, args.year_max, args.delay,
    )

    grid_ids, per_year_total = crawl_grid_ids(
        args.year_min, args.year_max, delay=args.delay,
    )
    total_universe = sum(per_year_total.values())

    conn = psycopg2.connect(db_url)
    try:
        db_ids = get_db_ids(conn)
        if args.update_universe:
            upsert_universe(conn, total_universe)
            logger.info(
                "tribunal_source_universe TC/tc_official ← %d",
                total_universe,
            )
    finally:
        conn.close()

    missing = grid_ids - db_ids
    extra_in_db = db_ids - grid_ids

    logger.info("=" * 60)
    logger.info("Resultado audit TC/tc_official:")
    logger.info("  Grid universe (sum N anos):  %d", total_universe)
    logger.info("  Grid IDs únicos coleccionados: %d", len(grid_ids))
    logger.info("  Database (tc_official):        %d", len(db_ids))
    logger.info("  Missing:                       %d", len(missing))
    logger.info(
        "  Extra em DB:                   %d (soft-deleted / fora-do-grid?)",
        len(extra_in_db),
    )
    if total_universe != len(grid_ids):
        logger.warning(
            "  ⚠️  N declarado (%d) ≠ IDs coleccionados (%d) — gap %d",
            total_universe, len(grid_ids), total_universe - len(grid_ids),
        )
    logger.info("=" * 60)

    if missing:
        with open(args.output, "w") as f:
            for tc_id in sorted(missing):
                url = f"https://www.tribunalconstitucional.pt/tc/acordaos/{tc_id}.html"
                f.write(url + "\n")
        logger.info("URLs missing → %s", args.output)
        logger.info(
            "Apanhar com: scrapy crawl tc_official -a audit_urls_file=%s",
            args.output,
        )
    else:
        logger.info("Sem missing — coverage 100%%")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
