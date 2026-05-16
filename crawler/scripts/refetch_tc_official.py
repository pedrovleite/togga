#!/usr/bin/env python3
"""Re-fetch tc_official acórdãos directamente via `url_original`.

O `tc_official_spider` descobre acórdãos via grid v22, que ficou
rate-limited em 2026-05-16 (503 sustentado). Este one-off ataca o
servidor diferente `www.tribunalconstitucional.pt/tc/acordaos/X.html`
usando as URLs já em DB, ignorando o grid.

Objectivo: re-parse com `tc_parser` actual (após PR #102 + #103 que
corrigiram block boundaries + Word soft-wrap) para que
`texto_integral` na DB tenha parágrafos `\\n\\n` em vez de um bloco
único. Hash diff dispara UPDATE no pipeline normal.

Idempotente: WHERE `removed_at IS NULL`, ordem por id, commit em
batches de 25. Pode ser interrompido e retomado via --start-id.

Em prod:

    docker compose -f docker-compose.prod.yml --profile crawl run --rm \\
        crawler python -m scripts.refetch_tc_official --limit 5 --dry-run

    docker compose -f docker-compose.prod.yml --profile crawl run --rm \\
        crawler python -m scripts.refetch_tc_official
"""

import argparse
import logging
import os
import sys
import time

import psycopg2
import requests

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from parsers.tc_parser import parse_tc_acordao  # noqa: E402

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s"
)
logger = logging.getLogger(__name__)

USER_AGENT = "togga-crawler/1.0 (+https://togga.pt)"
HTTP_TIMEOUT = 30
DEFAULT_DELAY = 2.5
DEFAULT_BATCH = 25
# Backoff exponencial em 429. Bump conservador porque o TC tem o
# servidor `www.tribunalconstitucional.pt` mais frágil que o v22.
BACKOFF_INITIAL = 30
BACKOFF_MAX = 600


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--limit", type=int, default=None, help="Limita Nº de acórdãos.")
    p.add_argument("--start-id", type=int, default=0, help="Retoma a partir deste id (exclusivo).")
    p.add_argument("--delay", type=float, default=DEFAULT_DELAY)
    p.add_argument("--dry-run", action="store_true")
    args = p.parse_args()

    db_url = os.environ.get("DATABASE_URL")
    if not db_url:
        logger.error("DATABASE_URL não definida.")
        sys.exit(1)

    conn = psycopg2.connect(db_url)
    conn.autocommit = False
    cur = conn.cursor()
    cur.execute(
        """
        SELECT id, processo, url_original, hash_conteudo
        FROM acordaos
        WHERE source = 'tc_official'
          AND removed_at IS NULL
          AND url_original IS NOT NULL
          AND id > %s
        ORDER BY id
        """ + (" LIMIT %s" if args.limit else ""),
        ((args.start_id, args.limit) if args.limit else (args.start_id,)),
    )
    rows = cur.fetchall()
    cur.close()
    total = len(rows)
    logger.info("Total a processar: %d (start-id > %d)", total, args.start_id)
    if not rows:
        return

    session = requests.Session()
    session.headers["User-Agent"] = USER_AGENT

    updated = 0
    unchanged = 0
    errors = 0
    skipped = 0
    pending_commit = 0
    started = time.time()

    backoff = 0
    for i, (aid, processo, url, old_hash) in enumerate(rows, start=1):
        # Sleep BEFORE request, não depois — assim qualquer `continue`
        # acima ainda paga o delay e o ritmo respeitado mesmo em runs
        # com muitos skip/erros.
        if i > 1:
            time.sleep(args.delay)

        try:
            r = session.get(url, timeout=HTTP_TIMEOUT)
            if r.status_code == 429:
                wait = max(BACKOFF_INITIAL, backoff * 2 or BACKOFF_INITIAL)
                wait = min(wait, BACKOFF_MAX)
                logger.warning(
                    "[%d/%d] id=%d %s: HTTP 429 — backoff %ds",
                    i, total, aid, processo, wait,
                )
                time.sleep(wait)
                backoff = wait
                errors += 1
                continue
            else:
                backoff = 0  # reset on non-429
            if r.status_code == 404:
                logger.warning("[%d/%d] id=%d %s: 404 — skipping", i, total, aid, processo)
                skipped += 1
                continue
            if r.status_code != 200:
                logger.warning(
                    "[%d/%d] id=%d %s: HTTP %d — skipping",
                    i, total, aid, processo, r.status_code,
                )
                errors += 1
                continue

            item = parse_tc_acordao(r.content, url)
            if item is None:
                logger.warning("[%d/%d] id=%d %s: parser devolveu None", i, total, aid, processo)
                errors += 1
                continue

            new_hash = item["hash_conteudo"]
            if new_hash == old_hash:
                unchanged += 1
            else:
                if args.dry_run:
                    logger.info(
                        "[%d/%d] id=%d %s: WOULD UPDATE (hash %s -> %s, %d chars)",
                        i, total, aid, processo,
                        (old_hash or "")[:8], new_hash[:8],
                        len(item["texto_integral"] or ""),
                    )
                else:
                    cur2 = conn.cursor()
                    cur2.execute(
                        """
                        UPDATE acordaos
                        SET texto_integral = %s,
                            hash_conteudo = %s,
                            atualizado_em = NOW()
                        WHERE id = %s
                        """,
                        (item["texto_integral"], new_hash, aid),
                    )
                    cur2.close()
                    pending_commit += 1
                updated += 1

            if pending_commit >= DEFAULT_BATCH:
                conn.commit()
                elapsed = time.time() - started
                logger.info(
                    "[%d/%d] commit (updated=%d unchanged=%d err=%d skip=%d elapsed=%.0fs)",
                    i, total, updated, unchanged, errors, skipped, elapsed,
                )
                pending_commit = 0
        except requests.RequestException as e:
            logger.warning("[%d/%d] id=%d %s: %s — skipping", i, total, aid, processo, e)
            errors += 1
        except Exception:
            logger.exception("[%d/%d] id=%d %s: unexpected error", i, total, aid, processo)
            errors += 1
            try:
                conn.rollback()
            except Exception:
                pass
            pending_commit = 0

    if pending_commit > 0 and not args.dry_run:
        conn.commit()

    logger.info(
        "Done. updated=%d unchanged=%d errors=%d skipped=%d total=%d elapsed=%.0fs",
        updated, unchanged, errors, skipped, total, time.time() - started,
    )
    conn.close()


if __name__ == "__main__":
    main()
