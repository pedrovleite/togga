#!/usr/bin/env python3
"""Story 4.3: detecta spiders em re-scan inútil e flagar para o admin.

Corre via cron `togga-rescan-watchdog` a cada 4h. Para cada tribunal:
1. Lê últimas runs (até 5) das últimas 12h em `crawl_run_stats`.
2. Calcula consecutive useless via `rescan_watchdog_logic`.
3. UPSERT em `crawl_cursor` os campos `rescan_watchdog_*`.
4. Se cruza threshold E não estava flagged antes, faz ping ao
   `HC_PING_RESCAN_WATCHDOG_URL` (env) para notificação.

Idempotente. Não termina spiders — só flagar (operador decide acção
após investigar).
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import sys
from datetime import datetime
from pathlib import Path

import psycopg2
import requests

# Importar lógica pura (script roda no container crawler com pythonpath
# já configurado).
sys.path.insert(0, str(Path(__file__).parent.parent))
from togga_crawler.rescan_watchdog_logic import RunStats, should_flag

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)


WINDOW_HOURS = 12
RUNS_LIMIT = 5


def collect_runs(conn) -> dict[str, list[RunStats]]:
    """Lê runs últimas WINDOW_HOURS por tribunal, DESC."""
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT tribunal, inserts_new, updates_changed, updates_noop,
                   skipped_url_collision
            FROM crawl_run_stats
            WHERE started_at >= NOW() - %s::INTERVAL
            ORDER BY tribunal, started_at DESC
            """,
            (f"{WINDOW_HOURS} hours",),
        )
        rows = cur.fetchall()

    out: dict[str, list[RunStats]] = {}
    for tribunal, n, c, no, sk in rows:
        if len(out.setdefault(tribunal, [])) >= RUNS_LIMIT:
            continue
        scraped = (n or 0) + (c or 0) + (no or 0) + (sk or 0)
        out[tribunal].append(RunStats(
            inserts_new=n or 0,
            updates_changed=c or 0,
            scraped=scraped,
        ))
    return out


def update_flag(conn, tribunal: str, flag: bool, consecutive: int) -> str:
    """UPSERT crawl_cursor. Devolve a transição: 'flag_on', 'flag_off',
    'still_flagged', 'still_clean'."""
    with conn.cursor() as cur:
        cur.execute(
            "SELECT rescan_watchdog_flag FROM crawl_cursor WHERE tribunal = %s",
            (tribunal,),
        )
        row = cur.fetchone()
        if row is None:
            return "no_cursor"
        was_flagged = bool(row[0])

        if flag and not was_flagged:
            cur.execute(
                """
                UPDATE crawl_cursor
                SET rescan_watchdog_flag = TRUE,
                    rescan_watchdog_since = NOW(),
                    rescan_watchdog_consecutive = %s,
                    updated_at = NOW()
                WHERE tribunal = %s
                """,
                (consecutive, tribunal),
            )
            transition = "flag_on"
        elif flag and was_flagged:
            cur.execute(
                """
                UPDATE crawl_cursor
                SET rescan_watchdog_consecutive = %s,
                    updated_at = NOW()
                WHERE tribunal = %s
                """,
                (consecutive, tribunal),
            )
            transition = "still_flagged"
        elif not flag and was_flagged:
            cur.execute(
                """
                UPDATE crawl_cursor
                SET rescan_watchdog_flag = FALSE,
                    rescan_watchdog_since = NULL,
                    rescan_watchdog_consecutive = 0,
                    updated_at = NOW()
                WHERE tribunal = %s
                """,
                (tribunal,),
            )
            transition = "flag_off"
        else:
            cur.execute(
                """
                UPDATE crawl_cursor
                SET rescan_watchdog_consecutive = %s,
                    updated_at = NOW()
                WHERE tribunal = %s
                """,
                (consecutive, tribunal),
            )
            transition = "still_clean"
    conn.commit()
    return transition


def ping_healthcheck(payload: dict) -> None:
    url = os.environ.get("HC_PING_RESCAN_WATCHDOG_URL")
    if not url:
        return
    try:
        requests.post(
            url + "/fail",
            data=json.dumps(payload),
            headers={"Content-Type": "application/json"},
            timeout=10,
        )
        logger.info("healthcheck fail ping sent: %s", payload)
    except requests.RequestException as e:
        logger.warning("healthcheck ping failed: %s", e)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    db_url = os.environ.get("DATABASE_URL")
    if not db_url:
        logger.error("DATABASE_URL not set")
        sys.exit(2)

    conn = psycopg2.connect(db_url)
    try:
        runs_by_t = collect_runs(conn)
        flag_on: list[tuple[str, int]] = []
        for tribunal, runs in sorted(runs_by_t.items()):
            flag, consecutive = should_flag(runs)
            if args.dry_run:
                logger.info(
                    "[DRY-RUN] %s: %d runs, consecutive_useless=%d, flag=%s",
                    tribunal, len(runs), consecutive, flag,
                )
                continue
            transition = update_flag(conn, tribunal, flag, consecutive)
            logger.info(
                "%s: %d runs, consecutive=%d → %s",
                tribunal, len(runs), consecutive, transition,
            )
            if transition == "flag_on":
                flag_on.append((tribunal, consecutive))

        if flag_on:
            ping_healthcheck({
                "newly_flagged": [{"tribunal": t, "consecutive": c} for t, c in flag_on],
                "at": datetime.utcnow().isoformat(),
            })
    finally:
        conn.close()


if __name__ == "__main__":
    main()
