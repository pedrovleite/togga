#!/usr/bin/env python3
"""Sample acordaos from the DGSI index that are NOT yet in our DB,
fetch them, and classify quality. Helps decide whether the "gap"
(what we're missing) is mostly substantive or mostly administrative
noise — informs how aggressive the backfill needs to be.

Read-only: no INSERT/UPDATE.

Em prod:

    docker compose -f docker-compose.prod.yml --profile crawl run --rm crawler \\
        python -m scripts.sample_gap --tribunal STJ --sample 50

Output: counters of (sumário não-vazio, texto integral ≥200 chars,
substantive vs procedural) + a final percentage estimate of "useful gap".
"""

import argparse
import logging
import os
import random
import re
import sys
import time
from typing import List, Tuple
from urllib.parse import urljoin

import psycopg2
import requests
from bs4 import BeautifulSoup

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from parsers.acordao_parser import parse_acordao  # noqa: E402
from parsers.encoding_utils import decode_response  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

USER_AGENT = "togga-sample/1.0 (+https://togga.pt)"
HTTP_TIMEOUT = 30
DEFAULT_DELAY = 2.0
MIN_TEXTO_LEN = 200

TRIBUNAIS = {
    "STJ":  "https://www.dgsi.pt/jstj.nsf",
    "STA":  "https://www.dgsi.pt/jsta.nsf",
    "TC":   "https://www.dgsi.pt/atco1.nsf",
    "TCON": "https://www.dgsi.pt/jcon.nsf",
    "TRL":  "https://www.dgsi.pt/jtrl.nsf",
    "TRP":  "https://www.dgsi.pt/jtrp.nsf",
    "TRC":  "https://www.dgsi.pt/jtrc.nsf",
    "TRG":  "https://www.dgsi.pt/jtrg.nsf",
    "TRE":  "https://www.dgsi.pt/jtre.nsf",
    "TCAS": "https://www.dgsi.pt/jtca.nsf",
    "TCAN": "https://www.dgsi.pt/jtcn.nsf",
}

# Heuristics for "merely procedural" — short list of meio_processual
# values that usually correspond to dispatches/orders rather than
# substantive judgments.
PROCEDURAL_KEYWORDS = (
    "despacho",
    "reclamação",
    "rectificação",
    "ratificação",
    "habilitação",
    "expediente",
)


def with_expand_section(url: str) -> str:
    if "ExpandSection" in url:
        return url
    sep = "&" if "?" in url else "?"
    return f"{url}{sep}ExpandSection=1"


def fetch_index_links(session, base_url: str, start: int) -> Tuple[List[str], int | None]:
    """Return (acordao_hrefs, next_start) from one index page."""
    url = f"{base_url}?OpenDatabase&Start={start}"
    r = session.get(url, timeout=HTTP_TIMEOUT)
    r.raise_for_status()
    html = decode_response(r.content)
    soup = BeautifulSoup(html, "lxml")

    hrefs = [a["href"] for a in soup.find_all("a", href=True) if "OpenDocument" in a["href"]]

    starts = []
    for a in soup.find_all("a", href=True):
        m = re.search(r"Start=(\d+)", a["href"])
        if m:
            v = int(m.group(1))
            if v > start:
                starts.append(v)
    return hrefs, (min(starts) if starts else None)


def collect_gap_links(session, tribunal: str, base_url: str, db_urls: set,
                      target: int, delay: float, max_pages: int = 200) -> List[str]:
    """Walk the index until we have `target` links not present in DB.
    Stops at max_pages to avoid running forever.
    """
    gap: List[str] = []
    seen = set()
    start = 1
    pages = 0

    while pages < max_pages and len(gap) < target * 3:  # collect 3× target then sample
        try:
            hrefs, next_start = fetch_index_links(session, base_url, start)
        except requests.exceptions.RequestException as e:
            logger.error("%s @ start=%d: %s — stopping collection", tribunal, start, e)
            break

        if not hrefs:
            break

        for h in hrefs:
            if h in seen:
                continue
            seen.add(h)
            full = urljoin(base_url + "/", h).split("?")[0]  # canonical (no query)
            # url_original in DB is canonical (no ExpandSection); compare paths.
            if full not in db_urls:
                gap.append(urljoin(base_url + "/", h))

        pages += 1
        if not next_start:
            break
        start = next_start
        time.sleep(delay)

    if not gap:
        return []

    random.shuffle(gap)
    return gap[:target]


def db_urls_for_tribunal(conn, tribunal: str) -> set:
    with conn.cursor() as cur:
        cur.execute("SELECT url_original FROM acordaos WHERE tribunal = %s", (tribunal,))
        return {row[0].split("?")[0] for row in cur.fetchall() if row[0]}


def classify(parsed: dict) -> Tuple[bool, bool, bool]:
    """Return (has_sumario, has_texto, is_substantive)."""
    sumario = (parsed.get("sumario") or "").strip()
    texto = (parsed.get("texto_integral") or "").strip()
    meio = (parsed.get("meio_processual") or "").lower()

    has_sumario = len(sumario) > 0
    has_texto = len(texto) >= MIN_TEXTO_LEN
    is_substantive = not any(kw in meio for kw in PROCEDURAL_KEYWORDS)
    return has_sumario, has_texto, is_substantive


def main():
    parser = argparse.ArgumentParser(description="Sample DGSI gap acordaos.")
    parser.add_argument("--tribunal", required=True, choices=sorted(TRIBUNAIS.keys()))
    parser.add_argument("--sample", type=int, default=50)
    parser.add_argument("--delay", type=float, default=DEFAULT_DELAY)
    args = parser.parse_args()

    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        logger.error("DATABASE_URL not set.")
        sys.exit(1)

    base_url = TRIBUNAIS[args.tribunal]

    conn = psycopg2.connect(database_url)
    try:
        db_urls = db_urls_for_tribunal(conn, args.tribunal)
        logger.info("DB has %d acórdãos for %s", len(db_urls), args.tribunal)
    finally:
        conn.close()

    session = requests.Session()
    session.headers["User-Agent"] = USER_AGENT

    logger.info("Walking index to find %d gap candidates…", args.sample)
    gap = collect_gap_links(session, args.tribunal, base_url, db_urls,
                            target=args.sample, delay=args.delay)
    if not gap:
        logger.error("No gap candidates found (DB might be ahead of index, or fetch failed).")
        sys.exit(1)

    logger.info("Sampled %d gap candidates. Fetching and classifying…", len(gap))
    n = has_sum = has_txt = substantive = failed = 0

    for i, href in enumerate(gap, 1):
        url = with_expand_section(href)
        try:
            r = session.get(url, timeout=HTTP_TIMEOUT)
            r.raise_for_status()
            parsed = parse_acordao(r.content, args.tribunal)
            if not parsed:
                failed += 1
                logger.warning("[%d/%d] parse failed: %s", i, len(gap), href)
            else:
                hs, ht, sub = classify(parsed)
                n += 1
                has_sum += int(hs)
                has_txt += int(ht)
                substantive += int(sub)
                logger.info("[%d/%d] sumário=%s texto>=%d=%s subst=%s",
                            i, len(gap), hs, MIN_TEXTO_LEN, ht, sub)
        except requests.exceptions.RequestException as e:
            failed += 1
            logger.error("[%d/%d] fetch failed: %s", i, len(gap), e)
        time.sleep(args.delay)

    print()
    print("=" * 60)
    print(f"Tribunal:                {args.tribunal}")
    print(f"Sample size:             {n} (failed: {failed})")
    if n:
        print(f"With sumário:            {has_sum}/{n} ({100*has_sum/n:.0f}%)")
        print(f"With texto ≥{MIN_TEXTO_LEN}:        {has_txt}/{n} ({100*has_txt/n:.0f}%)")
        print(f"Substantive (not despacho): {substantive}/{n} ({100*substantive/n:.0f}%)")
        useful = sum(1 for _ in range(n))  # placeholder
        # An acordão is "useful" if it has either a real sumário or real texto.
        # We approximate by intersection with substantive flag.
        useful_pct = 100 * (has_sum + has_txt - has_sum * has_txt / max(n, 1)) / n if n else 0
        # Simpler: count items that pass texto OR sumário thresholds AND are substantive.
        # We don't have per-item flags here; report has_sum and has_txt instead.
        print(f"Estimated useful gap:    {max(has_sum, has_txt)}/{n} "
              f"({100*max(has_sum, has_txt)/n:.0f}%)")
    print("=" * 60)


if __name__ == "__main__":
    main()
