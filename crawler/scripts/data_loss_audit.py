"""Data-loss audit cross-tribunal — quantifica %distinct.

Para cada (tribunal, source) com URLs missing, amostra N URLs aleatórias,
fetcha, parseia, compara com DB row do mesmo processo. Classifica:
- SAME: n_doc igual, data igual, len ratio > 0.9
- DISTINCT: qualquer um difere
- SKIPPED: fetch/parse fail

Calcula Wilson 95% CI sobre %distinct. Output relatório Markdown.

Uso:
    docker compose -f docker-compose.prod.yml --profile crawl run --rm \\
        -v /tmp:/audit crawler \\
        python -m scripts.data_loss_audit \\
        --n 200 --seed 42 \\
        --missing-dir /audit \\
        --output /audit/data-loss-audit-2026-05-20.md

Sample seed fixed para reprodutibilidade. Custo total ~20min wall.
"""

from __future__ import annotations

import argparse
import logging
import math
import os
import random
import sys
import time
from pathlib import Path
from typing import Optional

import psycopg2
import requests

sys.path.insert(0, "/app")
from parsers.acordao_parser import parse_acordao
from parsers.tc_parser import parse_tc_acordao

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

UA = "Mozilla/5.0 (togga data-loss audit)"

# Map de (tribunal, source) → (missing_file pattern, parser, delay).
TRIBUNAL_CONFIG = {
    ("TC", "tc_official"): ("tc_missing_v3.txt", "tc", 1.5),
    ("STA", "dgsi"):   ("sta_missing.txt", "dgsi", 1.0),
    ("STJ", "dgsi"):   ("stj_missing.txt", "dgsi", 1.0),
    ("TRP", "dgsi"):   ("trp_missing.txt", "dgsi", 1.0),
    ("TRL", "dgsi"):   ("trl_missing_v2.txt", "dgsi", 1.0),
    ("TCAN", "dgsi"):  ("tcan_missing.txt", "dgsi", 1.0),
    ("TCAS", "dgsi"):  ("tcas_missing2.txt", "dgsi", 1.0),
    ("TCON", "dgsi"):  ("tcon_missing.txt", "dgsi", 1.0),
    ("TRC", "dgsi"):   ("trc_missing.txt", "dgsi", 1.0),
    ("TRE", "dgsi"):   ("tre_missing.txt", "dgsi", 1.0),
    ("TRG", "dgsi"):   ("trg_missing.txt", "dgsi", 1.0),
    ("TC", "dgsi"):    (None, "dgsi", 1.0),  # sem missing file conhecido
}


def fetch_and_parse(url: str, tribunal: str, parser_kind: str, delay: float):
    """Fetch URL, parse. Devolve dict ou None se fail."""
    time.sleep(delay)
    try:
        r = requests.get(url, timeout=20, headers={"User-Agent": UA})
        r.raise_for_status()
    except Exception:
        return None
    if parser_kind == "tc":
        return parse_tc_acordao(r.content, url)
    return parse_acordao(r.content, tribunal)


def classify(item, db_row) -> str:
    """SAME / DISTINCT / SKIPPED."""
    if item is None:
        return "SKIPPED"
    proc = item.get("processo")
    if not proc:
        return "SKIPPED"
    if db_row is None:
        # No DB row — caso raro pois sample só pega URLs com proc em DB
        return "SKIPPED"
    ndoc_db, len_db, data_db = db_row
    ndoc_new = item.get("n_documento") or ""
    len_new = len(item.get("texto_integral") or "")
    data_new = str(item.get("data_sessao") or "")
    same_ndoc = (ndoc_db or "") == ndoc_new
    same_data = str(data_db) == data_new
    len_ratio = min(len_db or 1, len_new or 1) / max(len_db or 1, len_new or 1, 1)
    if same_ndoc and same_data and len_ratio > 0.9:
        return "SAME"
    return "DISTINCT"


def wilson_ci(successes: int, total: int, z: float = 1.96):
    """Wilson 95% CI lower/upper para proporção."""
    if total == 0:
        return 0.0, 0.0
    p = successes / total
    denom = 1 + z * z / total
    center = (p + z * z / (2 * total)) / denom
    half = (z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total))) / denom
    return max(0.0, center - half), min(1.0, center + half)


def decide_scope(distinct_upper: float, skipped_pct: float) -> str:
    """FR-A3 decision."""
    if skipped_pct > 30:
        return "RE-RUN NEEDED (incomplete sample)"
    if distinct_upper < 0.05:
        return "DEFER (drift check mensal)"
    if distinct_upper < 0.20:
        return "CROSS-TRIBUNAL LOW PRIORITY"
    return "URGENT MIGRATION + RECRAWL"


def audit_one(conn, tribunal: str, source: str, missing_file: Path,
              parser_kind: str, delay: float, n: int, seed: int) -> dict:
    """Audit 1 (tribunal, source). Devolve stats dict."""
    if not missing_file or not missing_file.exists():
        logger.warning("%s/%s: sem missing file (%s) — skip", tribunal, source, missing_file)
        return {"tribunal": tribunal, "source": source, "skipped_no_file": True}
    urls = [u.strip() for u in missing_file.read_text().splitlines() if u.strip()]
    if not urls:
        return {"tribunal": tribunal, "source": source, "skipped_no_urls": True}
    rnd = random.Random(seed)
    sample = rnd.sample(urls, min(n, len(urls)))

    same = distinct = skipped = 0
    for i, url in enumerate(sample, 1):
        item = fetch_and_parse(url, tribunal, parser_kind, delay)
        if not item:
            skipped += 1
            continue
        proc = item.get("processo")
        if not proc:
            skipped += 1
            continue
        with conn.cursor() as cur:
            cur.execute(
                "SELECT n_documento, LENGTH(texto_integral), data_sessao "
                "FROM acordaos WHERE tribunal=%s AND source=%s "
                "AND processo=%s AND removed_at IS NULL LIMIT 1",
                (tribunal, source, proc),
            )
            row = cur.fetchone()
        verdict = classify(item, row)
        if verdict == "SAME":
            same += 1
        elif verdict == "DISTINCT":
            distinct += 1
        else:
            skipped += 1
        if i % 25 == 0:
            logger.info("  %s/%s [%d/%d]: same=%d distinct=%d skipped=%d",
                        tribunal, source, i, len(sample), same, distinct, skipped)

    total_resolved = same + distinct
    skipped_pct = 100.0 * skipped / len(sample) if sample else 0.0
    distinct_pct = 100.0 * distinct / total_resolved if total_resolved else 0.0
    wilson_lower, wilson_upper = wilson_ci(distinct, total_resolved)
    decision = decide_scope(wilson_upper, skipped_pct)

    return {
        "tribunal": tribunal,
        "source": source,
        "n_samples": len(sample),
        "same": same,
        "distinct": distinct,
        "skipped": skipped,
        "distinct_pct": distinct_pct,
        "skipped_pct": skipped_pct,
        "wilson_lower_pct": wilson_lower * 100,
        "wilson_upper_pct": wilson_upper * 100,
        "decision": decision,
    }


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--n", type=int, default=200)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--missing-dir", default="/audit")
    p.add_argument("--output", default="/audit/data-loss-audit.md")
    args = p.parse_args()

    db_url = os.environ.get("DATABASE_URL")
    if not db_url:
        logger.error("DATABASE_URL not set")
        return 1

    conn = psycopg2.connect(db_url)
    missing_dir = Path(args.missing_dir)

    results = []
    started = time.time()
    for (tribunal, source), (file_name, parser_kind, delay) in TRIBUNAL_CONFIG.items():
        if not file_name:
            continue
        missing_file = missing_dir / file_name
        logger.info("=== Audit %s/%s ===", tribunal, source)
        r = audit_one(conn, tribunal, source, missing_file, parser_kind,
                      delay, args.n, args.seed)
        results.append(r)
    elapsed = time.time() - started

    # Write report
    lines = [
        f"# Data-Loss Audit Report — {time.strftime('%Y-%m-%d')}",
        "",
        f"**N por tribunal:** {args.n}",
        f"**Seed:** {args.seed}",
        f"**Wall time total:** {elapsed:.0f}s ({elapsed/60:.1f}min)",
        f"**Database:** prod via DATABASE_URL",
        "",
        "## Resultados",
        "",
        "| Tribunal | Source | N | Same | Distinct | Skipped | %distinct | Wilson 95% CI | %skipped | Decisão |",
        "|---|---|---:|---:|---:|---:|---:|---|---:|---|",
    ]
    for r in results:
        if r.get("skipped_no_file") or r.get("skipped_no_urls"):
            lines.append(
                f"| {r['tribunal']} | {r['source']} | — | — | — | — | — | — | — | NO MISSING FILE |"
            )
            continue
        ci = f"[{r['wilson_lower_pct']:.1f}%, {r['wilson_upper_pct']:.1f}%]"
        lines.append(
            f"| {r['tribunal']} | {r['source']} | {r['n_samples']} | "
            f"{r['same']} | {r['distinct']} | {r['skipped']} | "
            f"{r['distinct_pct']:.1f}% | {ci} | {r['skipped_pct']:.1f}% | {r['decision']} |"
        )

    lines += [
        "",
        "## Interpretação",
        "",
        "- **DEFER**: Wilson upper bound < 5% → não vale a pena re-crawl",
        "  agora; agendar drift check mensal.",
        "- **CROSS-TRIBUNAL LOW PRIORITY**: 5-20% distinct → migration",
        "  cross-tribunal mas re-crawl pode ser phased.",
        "- **URGENT**: ≥20% distinct → re-crawl alvo prioritário.",
        "- **RE-RUN NEEDED**: %skipped > 30% → amostra incompleta,",
        "  re-correr com rate limit menor.",
        "",
        "## Action Items",
        "",
    ]
    urgent = [r for r in results if "URGENT" in r.get("decision", "")]
    cross = [r for r in results if "CROSS-TRIBUNAL" in r.get("decision", "")]
    defer = [r for r in results if "DEFER" in r.get("decision", "")]
    if urgent:
        lines.append("**URGENT (priority re-crawl)**:")
        for r in urgent:
            lines.append(f"- {r['tribunal']}/{r['source']} — {r['distinct_pct']:.1f}% distinct")
    if cross:
        lines.append("\n**CROSS-TRIBUNAL LOW (phased re-crawl)**:")
        for r in cross:
            lines.append(f"- {r['tribunal']}/{r['source']} — {r['distinct_pct']:.1f}% distinct")
    if defer:
        lines.append("\n**DEFER (drift check)**:")
        for r in defer:
            lines.append(f"- {r['tribunal']}/{r['source']} — Wilson upper < 5%")

    Path(args.output).write_text("\n".join(lines))
    logger.info("Report → %s", args.output)
    logger.info("Total %d tribunais auditados em %.1fmin", len(results), elapsed/60)
    conn.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
