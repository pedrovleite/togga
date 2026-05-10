#!/usr/bin/env python3
"""Audit DGSI index pages — count total acórdãos available per tribunal,
without fetching the individual acórdão pages.

Compares against current DB count to show the coverage gap. Read-only:
no INSERT/UPDATE on the database.

Em prod:

    docker compose -f docker-compose.prod.yml --profile crawl run --rm crawler \\
        python -m scripts.audit_dgsi_index

Output:

    Tribunal  index   db    gap     coverage
    STJ       12345   4521  7824    36.6%
    ...
    TOTAL     N       M     G       X%
"""

import argparse
import logging
import os
import re
import sys
import time
from typing import List, Tuple

import psycopg2
import requests
from bs4 import BeautifulSoup

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from parsers.encoding_utils import decode_response  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

USER_AGENT = "togga-audit/1.0 (+https://togga.pt)"
HTTP_TIMEOUT = 30
DEFAULT_DELAY = 2.0
# Hard cap so a runaway pagination loop can't crawl forever.
MAX_PAGES_PER_TRIBUNAL = 5000

# Mirror of crawler/togga_crawler/spiders/*_spider.py
TRIBUNAIS: List[Tuple[str, str]] = [
    ("STJ",  "https://www.dgsi.pt/jstj.nsf"),
    ("STA",  "https://www.dgsi.pt/jsta.nsf"),
    ("TC",   "https://www.dgsi.pt/atco1.nsf"),
    ("TCON", "https://www.dgsi.pt/jcon.nsf"),
    ("TRL",  "https://www.dgsi.pt/jtrl.nsf"),
    ("TRP",  "https://www.dgsi.pt/jtrp.nsf"),
    ("TRC",  "https://www.dgsi.pt/jtrc.nsf"),
    ("TRG",  "https://www.dgsi.pt/jtrg.nsf"),
    ("TRE",  "https://www.dgsi.pt/jtre.nsf"),
    ("TCAS", "https://www.dgsi.pt/jtca.nsf"),
    ("TCAN", "https://www.dgsi.pt/jtcn.nsf"),
]


def fetch_page_links(session: requests.Session, url: str) -> Tuple[List[str], List[int]]:
    """Return (acordao_hrefs, next_start_values) from one index page."""
    r = session.get(url, timeout=HTTP_TIMEOUT)
    r.raise_for_status()
    html = decode_response(r.content)
    soup = BeautifulSoup(html, "lxml")

    acordao_hrefs = [
        a["href"] for a in soup.find_all("a", href=True)
        if "OpenDocument" in a["href"]
    ]

    start_values: List[int] = []
    for a in soup.find_all("a", href=True):
        m = re.search(r"Start=(\d+)", a["href"])
        if m:
            start_values.append(int(m.group(1)))

    return acordao_hrefs, start_values


def count_tribunal(session: requests.Session, code: str, base_url: str, delay: float) -> int:
    """Walk all index pages of a tribunal; return number of unique acordao links."""
    seen: set = set()
    start = 1
    pages = 0

    while pages < MAX_PAGES_PER_TRIBUNAL:
        url = f"{base_url}?OpenDatabase&Start={start}"
        try:
            hrefs, start_values = fetch_page_links(session, url)
        except requests.exceptions.RequestException as e:
            logger.error("%s @ start=%d: %s — stopping", code, start, e)
            break

        if not hrefs:
            logger.info("%s: start=%d returned no links — done", code, start)
            break

        new = [h for h in hrefs if h not in seen]
        if not new:
            # Same links as before — DGSI wrapped around / no real pagination.
            logger.info("%s: start=%d had no new links — done", code, start)
            break

        seen.update(hrefs)
        pages += 1

        if pages % 10 == 0 or pages == 1:
            logger.info("%s: page %d (start=%d) +%d → total %d unique",
                        code, pages, start, len(new), len(seen))

        next_starts = [v for v in start_values if v > start]
        if not next_starts:
            logger.info("%s: start=%d no further pagination links — done", code, start)
            break

        start = min(next_starts)
        time.sleep(delay)

    if pages >= MAX_PAGES_PER_TRIBUNAL:
        logger.warning("%s: hit MAX_PAGES_PER_TRIBUNAL (%d) — count may be partial",
                       code, MAX_PAGES_PER_TRIBUNAL)

    return len(seen)


def db_counts(conn) -> dict:
    with conn.cursor() as cur:
        cur.execute("SELECT tribunal, COUNT(*) FROM acordaos GROUP BY tribunal")
        return {row[0]: row[1] for row in cur.fetchall()}


def main():
    parser = argparse.ArgumentParser(description="Audit DGSI index vs DB.")
    parser.add_argument("--delay", type=float, default=DEFAULT_DELAY,
                        help="Seconds between index page requests.")
    parser.add_argument("--tribunal", type=str, default=None,
                        help="Limit to one tribunal code (e.g. STJ).")
    args = parser.parse_args()

    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        logger.error("DATABASE_URL not set.")
        sys.exit(1)

    conn = psycopg2.connect(database_url)
    db = db_counts(conn)
    conn.close()

    session = requests.Session()
    session.headers["User-Agent"] = USER_AGENT

    targets = TRIBUNAIS
    if args.tribunal:
        targets = [t for t in TRIBUNAIS if t[0] == args.tribunal.upper()]
        if not targets:
            logger.error("Unknown tribunal: %s", args.tribunal)
            sys.exit(1)

    results: List[Tuple[str, int, int]] = []  # code, index_count, db_count
    start = time.time()

    for code, base in targets:
        logger.info("=== %s — %s ===", code, base)
        idx_count = count_tribunal(session, code, base, args.delay)
        db_count = db.get(code, 0)
        results.append((code, idx_count, db_count))

    elapsed = time.time() - start

    # Final report
    print()
    print("=" * 72)
    print(f"{'Tribunal':<10}{'Index':>10}{'DB':>10}{'Gap':>10}{'Coverage':>15}")
    print("-" * 72)
    total_idx = total_db = 0
    for code, idx, db_count in results:
        gap = idx - db_count
        cov = (db_count / idx * 100) if idx > 0 else 0.0
        print(f"{code:<10}{idx:>10}{db_count:>10}{gap:>10}{cov:>14.1f}%")
        total_idx += idx
        total_db += db_count
    print("-" * 72)
    total_gap = total_idx - total_db
    total_cov = (total_db / total_idx * 100) if total_idx > 0 else 0.0
    print(f"{'TOTAL':<10}{total_idx:>10}{total_db:>10}{total_gap:>10}{total_cov:>14.1f}%")
    print("=" * 72)
    print(f"Elapsed: {elapsed:.0f}s")


if __name__ == "__main__":
    main()
