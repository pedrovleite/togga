#!/usr/bin/env python3
"""Computa a ordem dinâmica de spiders para `scripts/overnight-crawl.sh`.

Story 1.2 do PRD backfill-efficiency. O bash consome **stdout**
(linha space-separated de spider names); stderr leva log informativo.

Uso (via crawler container):
    DATABASE_URL=... python -m scripts.compute_focus_spiders
    DATABASE_URL=... FOCUS_TRIBUNAIS_OVERRIDE="sta trl" python -m scripts.compute_focus_spiders

Saída exemplo:
    stderr: [FOCUS] overall=24.2% (97940/404268) — 4 spiders + 1 extras
    stdout: sta stj trl trp tc_official
"""

from __future__ import annotations

import os
import sys

import psycopg2

from togga_crawler.focus_logic import (
    EXTRA_SPIDERS,
    compute_focused_spiders,
)


def main():
    override = os.environ.get("FOCUS_TRIBUNAIS_OVERRIDE", "").strip()
    if override:
        spiders = override.split()
        sys.stderr.write(f"[FOCUS] override env: {spiders}\n")
        print(" ".join(spiders))
        return

    db_url = os.environ.get("DATABASE_URL")
    if not db_url:
        sys.stderr.write("DATABASE_URL not set — falling back to extras only\n")
        print(" ".join(EXTRA_SPIDERS))
        return

    conn = psycopg2.connect(db_url)
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT cc.tribunal,
                       cc.estimated_universe_size,
                       cc.last_completed_full_pass_at IS NOT NULL,
                       EXTRACT(EPOCH FROM cc.last_run_finished_at),
                       (SELECT COUNT(*) FROM acordaos a
                          WHERE a.tribunal = cc.tribunal
                            AND a.removed_at IS NULL)
                FROM crawl_cursor cc
                """
            )
            raw_rows = cur.fetchall()

        rows = []
        total_in_db = 0
        total_universe = 0
        for r in raw_rows:
            universe = r[1] or 0
            count = r[4] or 0
            pct = (count / universe * 100.0) if universe > 0 else 0.0
            rows.append({
                "tribunal": r[0],
                "coverage_pct": pct,
                "had_full_pass": bool(r[2]),
                "last_run_finished_at_epoch": float(r[3]) if r[3] else None,
            })
            total_in_db += count
            total_universe += universe

        overall = (total_in_db / total_universe * 100.0) if total_universe else 0.0
        spiders = compute_focused_spiders(rows, overall)
        sys.stderr.write(
            f"[FOCUS] overall={overall:.1f}% ({total_in_db}/{total_universe}) — "
            f"{len(spiders) - len(EXTRA_SPIDERS)} from-cursor + "
            f"{len(EXTRA_SPIDERS)} extras\n"
        )
        print(" ".join(spiders))
    finally:
        conn.close()


if __name__ == "__main__":
    main()
