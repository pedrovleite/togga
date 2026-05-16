#!/usr/bin/env python3
"""Auto-discover do tamanho do universo de cada tribunal DGSI.

PRD backfill-efficiency Story 1.0: o `estimated_universe_size` em
`crawl_cursor` é a fundação para calcular `coverage_pct` (que decide
delta-only mode) e ETA dinâmico. Manter este valor actualizado é
crítico — esticar demais → backfill segue tempo demais; ficar curto →
delta-only activa cedo e perdemos publicações.

Estratégia: probe HTTP ao índice DGSI em `current_estimated + 200`.
Se a página devolve hits, o universo subiu — actualiza com margem
conservadora. Se devolve 0, mantém valor anterior (universo só cresce).

Idempotente, monotónico (nunca decresce). Corre semanalmente via cron
`togga-universe-discover`.

Uso:
    DATABASE_URL=postgresql://... python discover_universe.py
    DATABASE_URL=... python discover_universe.py --dry-run
    DATABASE_URL=... python discover_universe.py --tribunal STA --dry-run
"""

from __future__ import annotations

import argparse
import logging
import os
import re
import sys
import time
from typing import NamedTuple

import psycopg2
import requests
from bs4 import BeautifulSoup

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

# Probe a ~200 acima do estimate apanha ~2 páginas de índice acima do conhecido.
PROBE_OFFSET = 200
# Margem ao actualizar — garante não subestimamos por causa de paginação.
SAFETY_MARGIN = 100
# Delay entre tribunais para respeitar DGSI robots.txt.
DELAY_BETWEEN_PROBES_S = 1.5
# Timeout em cada request.
REQUEST_TIMEOUT_S = 30


class TribunalConfig(NamedTuple):
    code: str
    base_url: str
    view_id: str


def load_tribunal_configs() -> list[TribunalConfig]:
    """Lê `tribunal`, `base_url`, `view_id` de cada spider DGSI.

    Importar os spiders directamente requer Scrapy (que importa em
    cascade); evitamos isso fazendo parse leve dos ficheiros .py com
    regex, que é suficiente porque os atributos são literais de classe.
    """
    import re
    from pathlib import Path

    spiders_dir = Path(__file__).parent.parent / "togga_crawler" / "spiders"
    configs: list[TribunalConfig] = []
    pattern = re.compile(
        r'tribunal\s*=\s*"([^"]+)".*?base_url\s*=\s*"([^"]+)".*?view_id\s*=\s*"([^"]+)"',
        re.DOTALL,
    )
    for spider_file in sorted(spiders_dir.glob("*_spider.py")):
        # tc_official não tem view_id (fonte oficial diferente do DGSI).
        if spider_file.name == "tc_official_spider.py" or spider_file.name == "base_spider.py":
            continue
        text = spider_file.read_text(encoding="utf-8")
        m = pattern.search(text)
        if not m:
            logger.warning("spider %s: missing tribunal/base_url/view_id triple", spider_file.name)
            continue
        configs.append(TribunalConfig(m.group(1), m.group(2), m.group(3)))
    return configs


def probe_index_count(base_url: str, view_id: str, start: int) -> int:
    """Faz GET ao índice DGSI e conta links de acórdãos.

    A URL DGSI segue o padrão:
        {base_url}/{view_id}?OpenView&Start={start}&Count=100

    Retorna o número de links "OpenDocument" encontrados na resposta.
    Em caso de erro (HTTP non-200, parse fail) retorna 0 — caller deve
    tratar como "incerto, manter valor anterior".
    """
    url = f"{base_url}/{view_id}?OpenView&Start={start}&Count=100"
    try:
        resp = requests.get(url, timeout=REQUEST_TIMEOUT_S, headers={
            "User-Agent": "togga-crawler/1.0 (+https://togga.pt) discover_universe",
        })
    except requests.RequestException as e:
        logger.warning("probe %s start=%d network failure: %s", base_url, start, e)
        return 0

    if resp.status_code != 200:
        logger.warning("probe %s start=%d → HTTP %d", base_url, start, resp.status_code)
        return 0

    try:
        soup = BeautifulSoup(resp.text, "lxml")
        # Match the same selector que index_parser usa.
        return sum(1 for a in soup.find_all("a", href=True) if "OpenDocument" in a["href"])
    except Exception as e:
        # Parse failure — log + treat as 0 hits (caller mantém valor anterior).
        # Apanhar Exception (não BaseException) deixa KeyboardInterrupt/SystemExit passar.
        logger.warning("probe %s start=%d parse failed: %s", base_url, start, e)
        return 0


TC_OFFICIAL_GRID_URL = (
    "https://acordaosv22.tribunalconstitucional.pt/PesquisaAcordao/ActualizaGridAcordaos"
)
TC_OFFICIAL_TOTAL_RE = re.compile(r"Resultado da pesquisa:\s*([\d\.]+)\s*registos")


def probe_tc_official_universe() -> int:
    """Probe ao site do TC oficial via POST à grid sem filtros.

    A resposta inclui um <span class="gridTotalRowCount">Resultado da
    pesquisa: NNNNN registos.</span>. Devolve 0 em caso de erro — caller
    mantém valor anterior.

    Story 5.1: backfill TC 1999-2025 popula `acordaos` mas o universo do
    site oficial nunca foi descoberto antes (Story 1.0 só fazia probe ao
    DGSI). Sem isto, `coverage_pct` do TC explodia para >100%.
    """
    try:
        resp = requests.post(
            TC_OFFICIAL_GRID_URL,
            data={"Page": "1"},
            headers={
                "User-Agent": "togga-crawler/1.0 (+https://togga.pt) discover_universe",
                "X-Requested-With": "XMLHttpRequest",
            },
            timeout=REQUEST_TIMEOUT_S,
        )
    except requests.RequestException as e:
        logger.warning("tc_official probe network failure: %s", e)
        return 0

    if resp.status_code != 200:
        logger.warning("tc_official probe → HTTP %d", resp.status_code)
        return 0

    m = TC_OFFICIAL_TOTAL_RE.search(resp.text)
    if not m:
        logger.warning("tc_official probe: total count regex didn't match — site format changed?")
        return 0

    # "29.225" ou "29225" — tirar separadores de milhares.
    return int(m.group(1).replace(".", "").replace(",", ""))


def upsert_source_universe(conn, tribunal: str, source: str, size: int, dry_run: bool) -> None:
    """Idempotente: UPSERT no `tribunal_source_universe`."""
    if dry_run:
        logger.info("[DRY-RUN] %s/%s: would upsert universe=%d", tribunal, source, size)
        return
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO tribunal_source_universe (tribunal, source, universe_size, updated_at)
            VALUES (%s, %s, %s, NOW())
            ON CONFLICT (tribunal, source) DO UPDATE
            SET universe_size = GREATEST(tribunal_source_universe.universe_size, EXCLUDED.universe_size),
                updated_at = NOW()
            """,
            (tribunal, source, size),
        )
    conn.commit()


def read_current(conn, tribunal: str) -> tuple[int | None, str | None]:
    with conn.cursor() as cur:
        cur.execute(
            "SELECT estimated_universe_size, universe_updated_at FROM crawl_cursor WHERE tribunal = %s",
            (tribunal,),
        )
        row = cur.fetchone()
        if not row:
            return (None, None)
        return (row[0], str(row[1]) if row[1] else None)


def update_estimate(conn, tribunal: str, new_size: int, dry_run: bool) -> None:
    if dry_run:
        logger.info("[DRY-RUN] %s: would update to %d", tribunal, new_size)
        return
    with conn.cursor() as cur:
        cur.execute(
            """
            UPDATE crawl_cursor
            SET estimated_universe_size = %s,
                universe_updated_at = NOW(),
                updated_at = NOW()
            WHERE tribunal = %s
            """,
            (new_size, tribunal),
        )
    conn.commit()


def discover_for(conn, cfg: TribunalConfig, dry_run: bool) -> tuple[int, int, str]:
    """Returns (old_size, new_size, action)."""
    current_size, current_ts = read_current(conn, cfg.code)
    if current_size is None:
        logger.warning("%s: no row in crawl_cursor — skipping", cfg.code)
        return (0, 0, "skip_no_row")

    probe_start = current_size + PROBE_OFFSET
    hit_count = probe_index_count(cfg.base_url, cfg.view_id, probe_start)

    if hit_count == 0:
        logger.info("%s: probe @%d → 0 hits, universe ≤ %d (unchanged, last_updated=%s)",
                    cfg.code, probe_start, current_size, current_ts)
        return (current_size, current_size, "unchanged")

    # Universo subiu — `probe_start + hit_count + SAFETY_MARGIN` é o nosso
    # novo lower bound conservador (sobrestima ligeiramente, prefer over).
    new_size = max(current_size, probe_start + hit_count + SAFETY_MARGIN)
    logger.info("%s: probe @%d → %d hits, universe grew %d → %d (+%d)",
                cfg.code, probe_start, hit_count, current_size, new_size, new_size - current_size)
    update_estimate(conn, cfg.code, new_size, dry_run)
    # Story 5.1: mirror para a nova tabela source-aware. Mantém-se
    # `crawl_cursor.estimated_universe_size` por back-compat (spider
    # lê-o em `_read_cursor_full`).
    upsert_source_universe(conn, cfg.code, "dgsi", new_size, dry_run)
    return (current_size, new_size, "grew")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true", help="não escreve em DB")
    parser.add_argument("--tribunal", help="só este tribunal (e.g. STA)")
    args = parser.parse_args()

    db_url = os.environ.get("DATABASE_URL")
    if not db_url:
        logger.error("DATABASE_URL not set")
        sys.exit(2)

    conn = psycopg2.connect(db_url)
    try:
        configs = load_tribunal_configs()
        if not configs:
            logger.error("no spider configs found — aborting")
            sys.exit(2)
        if args.tribunal:
            configs = [c for c in configs if c.code == args.tribunal.upper()]
            if not configs:
                logger.error("unknown tribunal: %s", args.tribunal)
                sys.exit(2)

        summary: list[tuple[str, int, int, str]] = []
        for cfg in configs:
            old_size, new_size, action = discover_for(conn, cfg, args.dry_run)
            summary.append((cfg.code, old_size, new_size, action))
            time.sleep(DELAY_BETWEEN_PROBES_S)

        # Story 5.1: probe TC oficial só quando estamos a percorrer
        # todos os tribunais (sem --tribunal filter).
        if not args.tribunal:
            tc_official_size = probe_tc_official_universe()
            if tc_official_size > 0:
                logger.info("TC/tc_official: probe → universe=%d", tc_official_size)
                upsert_source_universe(conn, "TC", "tc_official", tc_official_size, args.dry_run)
            else:
                logger.warning("TC/tc_official: probe falhou ou devolveu 0 — manter valor anterior")

        logger.info("=== Discover universe summary ===")
        for code, old_size, new_size, action in summary:
            delta = new_size - old_size
            sign = "+" if delta > 0 else ("=" if delta == 0 else "−")
            logger.info("  %-5s %s%-6d → %d (%s)", code, sign, abs(delta), new_size, action)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
