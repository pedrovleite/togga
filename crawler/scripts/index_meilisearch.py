#!/usr/bin/env python3
"""Index acordaos from PostgreSQL into Meilisearch for full-text search.

Usage:
    python -m scripts.index_meilisearch          # incremental (since watermark)
    python -m scripts.index_meilisearch --full    # full reindex (resets watermark)
"""

import argparse
import logging
import os
import sys
import time

import meilisearch
import psycopg2
import psycopg2.extras

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

INDEX_NAME = "acordaos"
INDEX_STATE_KEY = "acordaos"
BATCH_SIZE = 200
TEXTO_INTEGRAL_MAX = 5000
RETRY_MAX = 5

# Meilisearch index settings (Story 3.1)
INDEX_SETTINGS = {
    "searchableAttributes": [
        "processo",
        "descritores",
        "sumario",
        "relator",
        "texto_integral",
    ],
    "filterableAttributes": [
        "tribunal",
        "data_sessao",
        "criado_em",
        "relator",
        "area_tematica",
        "descritores",
        "meio_processual",
        "decisao_resumo",
    ],
    "sortableAttributes": [
        "data_sessao",
    ],
    # rankingRules ordering (2026-05-29):
    # `proximity` movido para posição 3, antes de `typo`. Razão: para
    # queries jurídicas multi-palavra ("exceção de não cumprimento",
    # "responsabilidade pré-contratual") a co-occorrência das palavras
    # próximas é o sinal mais forte de relevância. Typo tolerance fica
    # como tiebreaker secundário em vez de penalizar phrase matches.
    # `sort` mantém-se em 1º (já com default sort=relevance no frontend
    # via PR #186, mas user pode override para date/date_asc).
    "rankingRules": [
        "sort",
        "words",
        "proximity",
        "typo",
        "attribute",
        "exactness",
    ],
    # typoTolerance DESABILITADO (#206): a pesquisa tem de bater
    # EXATAMENTE as palavras escritas — sem tolerância a erros
    # ortográficos. Pesquisar "arrendamento" não deve trazer variantes
    # com typo; quem quiser outra ortografia faz nova pesquisa.
    #
    # ATENÇÃO DEPLOY: mudar typoTolerance força reindex completo no Meili
    # (mesmo trap do incidente synonyms 2026-05-29 → OOM). NÃO aplicar via
    # `configure_index` no índice live. Aplicar via blue-green
    # (meili_bluegreen.py importa INDEX_SETTINGS e popula um v2 limpo) com
    # o cron daily-update pausado. Ver feedback_meili_synonyms_reindex_trap.
    "typoTolerance": {
        "enabled": False,
    },
    # Synonyms: siglas e abreviaturas legais.
    #
    # NOTA HISTÓRICA (2026-05-29): foi tentado adicionar ~80 pares
    # AO45↔AO90 (excepção↔exceção, acção↔ação, ...). Aplicar via Meili
    # settings API triggered reindex completo (411k docs) → OOM →
    # crash loop. Settings reverted. Se quisermos voltar a este caminho,
    # tem que ser via blue-green (meili_bluegreen.py pattern).
    # Ver memory: feedback_meili_synonyms_reindex_trap.md
    "synonyms": {
        "stj": ["supremo tribunal de justiça", "supremo tribunal justiça"],
        "supremo tribunal de justiça": ["stj"],
        "sta": ["supremo tribunal administrativo"],
        "supremo tribunal administrativo": ["sta"],
        "tc": ["tribunal constitucional"],
        "tribunal constitucional": ["tc"],
        "cc": ["código civil"],
        "código civil": ["cc"],
        "cpc": ["código de processo civil", "código processo civil"],
        "código de processo civil": ["cpc"],
        "cpp": ["código de processo penal", "código processo penal"],
        "código de processo penal": ["cpp"],
        "art": ["artigo"],
        "artigo": ["art"],
        "dl": ["decreto-lei", "decreto lei"],
        "decreto-lei": ["dl"],
        "crp": ["constituição da república portuguesa", "constituição"],
        "constituição": ["crp"],
        "trl": ["tribunal da relação de lisboa"],
        "trp": ["tribunal da relação do porto"],
        "trc": ["tribunal da relação de coimbra"],
    },
    # Default maxTotalHits do Meilisearch é 1000 — para uma base de ~98k
    # acórdãos isso resulta em "1000 resultados" suspeito redondo em
    # queries amplas (e.g. "arrendamento"). Sobre-provisionamos para
    # nunca tocar o cap.
    "pagination": {
        "maxTotalHits": 100000,
    },
}

QUERY_TEMPLATE = """
    SELECT
        a.id,
        a.tribunal,
        a.processo,
        a.data_sessao,
        a.data_sessao_precisao,
        a.relator,
        a.votacao,
        a.meio_processual,
        a.decisao_resumo,
        a.area_tematica,
        a.sumario,
        a.texto_integral,
        a.url_original,
        a.criado_em,
        ARRAY_AGG(d.nome) FILTER (WHERE d.nome IS NOT NULL) AS descritores
    FROM acordaos a
    LEFT JOIN acordao_descritores ad ON a.id = ad.acordao_id
    LEFT JOIN descritores d ON ad.descritor_id = d.id
    WHERE a.removed_at IS NULL
    {where_extra}
    GROUP BY a.id
    ORDER BY a.id
"""


def configure_index(client, *, force_settings: bool = False):
    """Create and configure the Meilisearch index.

    Settings (typoTolerance, rankingRules, synonyms, ...) só são
    (re)aplicados quando o índice é criado de novo OU em full reindex
    (`force_settings=True`). Numa corrida incremental sobre um índice já
    populado NÃO reaplicamos settings: uma mudança em INDEX_SETTINGS (ex.:
    desligar typoTolerance no #206) faria o Meili reprocessar os ~98k docs
    → OOM / crash-loop (incidente synonyms 2026-05-29). Mudanças de
    settings têm de ir por `--full` ou blue-green (meili_bluegreen.py).
    """
    logger.info("Configuring Meilisearch index '%s'...", INDEX_NAME)

    created = False
    try:
        client.create_index(INDEX_NAME, {"primaryKey": "id"})
        created = True
        logger.info("Created index '%s'.", INDEX_NAME)
    except meilisearch.errors.MeilisearchApiError as e:
        if "already_exists" in str(e).lower() or "index_already_exists" in str(e).lower():
            logger.info("Index '%s' already exists.", INDEX_NAME)
        else:
            raise

    index = client.index(INDEX_NAME)

    if created or force_settings:
        task = index.update_settings(INDEX_SETTINGS)
        logger.info("Settings update task: %s", task.task_uid)
        client.wait_for_task(task.task_uid, timeout_in_ms=30000)
        logger.info("Index settings applied.")
    else:
        logger.info(
            "Skipping settings update (incremental run, index already "
            "populated). Mudanças de settings têm de ir por --full ou "
            "blue-green para evitar reindex completo / OOM."
        )

    return index


def get_watermark(conn):
    """Read last_indexed_at from meili_index_state. Returns None if absent."""
    with conn.cursor() as cur:
        cur.execute(
            "SELECT last_indexed_at FROM meili_index_state WHERE index_name = %s",
            (INDEX_STATE_KEY,),
        )
        row = cur.fetchone()
    return row[0] if row else None


def update_watermark(conn, new_watermark, docs_indexed):
    """Persist new watermark; idempotent insert/update."""
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO meili_index_state (index_name, last_indexed_at, docs_indexed, updated_at)
            VALUES (%s, %s, %s, NOW())
            ON CONFLICT (index_name) DO UPDATE
            SET last_indexed_at = EXCLUDED.last_indexed_at,
                docs_indexed = EXCLUDED.docs_indexed,
                updated_at = NOW()
            """,
            (INDEX_STATE_KEY, new_watermark, docs_indexed),
        )
    conn.commit()


def get_max_atualizado(conn, since):
    """Return MAX(atualizado_em) > since (the new watermark candidate).
    Excludes soft-deleted rows (removed_at IS NOT NULL).
    """
    with conn.cursor() as cur:
        if since is None:
            cur.execute("SELECT MAX(atualizado_em) FROM acordaos WHERE removed_at IS NULL")
        else:
            cur.execute(
                "SELECT MAX(atualizado_em) FROM acordaos "
                "WHERE atualizado_em > %s AND removed_at IS NULL",
                (since,),
            )
        row = cur.fetchone()
    return row[0]


def fetch_acordaos(conn, since=None):
    """Stream rows in batches via a server-side cursor.

    `since` (TIMESTAMP, exclusive) limits the scan to rows updated after the
    given watermark. None reads everything.
    """
    where_extra = ""
    params = ()
    if since is not None:
        where_extra = "AND a.atualizado_em > %s"
        params = (since,)

    query = QUERY_TEMPLATE.format(where_extra=where_extra)

    cursor = conn.cursor(name="acordaos_index", cursor_factory=psycopg2.extras.RealDictCursor)
    cursor.itersize = BATCH_SIZE
    cursor.execute(query, params)

    while True:
        rows = cursor.fetchmany(BATCH_SIZE)
        if not rows:
            break
        yield rows

    cursor.close()


def _date_to_timestamp(d) -> int | None:
    """Convert a date to Unix timestamp for Meilisearch numeric sorting."""
    if not d:
        return None
    from datetime import datetime, timezone
    if hasattr(d, "year"):
        return int(datetime(d.year, d.month, d.day, tzinfo=timezone.utc).timestamp())
    return None


def _datetime_to_timestamp(dt) -> int | None:
    """Convert a naive/aware datetime to Unix timestamp (UTC)."""
    if not dt:
        return None
    from datetime import timezone
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return int(dt.timestamp())


def transform_row(row):
    """Transform a database row into a Meilisearch document."""
    return {
        "id": row["id"],
        "tribunal": row["tribunal"],
        "processo": row["processo"],
        "data_sessao": _date_to_timestamp(row["data_sessao"]),
        "data_sessao_str": str(row["data_sessao"]) if row["data_sessao"] else None,
        "data_sessao_precisao": row.get("data_sessao_precisao") or "exact",
        "criado_em": _datetime_to_timestamp(row.get("criado_em")),
        "relator": row["relator"],
        "votacao": row["votacao"],
        "meio_processual": row["meio_processual"],
        "decisao_resumo": row["decisao_resumo"],
        "area_tematica": row["area_tematica"],
        "sumario": row["sumario"],
        "texto_integral": (row["texto_integral"] or "")[:TEXTO_INTEGRAL_MAX] or None,
        "url_original": row["url_original"],
        "descritores": row["descritores"] or [],
    }


def add_documents_with_retry(index, documents):
    """Send a batch with exponential backoff on transient connection errors.

    Connection reset by peer was the dominant overnight-crawl failure: a
    single dropped TCP connection killed the whole reindex. Retrying solves
    it; the index_meilisearch task is idempotent (primaryKey=id).
    """
    last_error = None
    for attempt in range(RETRY_MAX):
        try:
            return index.add_documents(documents)
        except (
            meilisearch.errors.MeilisearchCommunicationError,
            meilisearch.errors.MeilisearchTimeoutError,
        ) as e:
            last_error = e
            if attempt == RETRY_MAX - 1:
                break
            wait = 2 ** attempt
            logger.warning(
                "Meili transient error (attempt %d/%d): %s — retry in %ds",
                attempt + 1, RETRY_MAX, e, wait,
            )
            time.sleep(wait)
    raise last_error


def index_documents(index, conn, since=None):
    """Index batches into Meilisearch. Returns (total, task_uids)."""
    total = 0
    task_uids = []

    for batch in fetch_acordaos(conn, since=since):
        documents = [transform_row(row) for row in batch]
        task = add_documents_with_retry(index, documents)
        task_uids.append(task.task_uid)
        total += len(documents)
        logger.info("Queued batch of %d documents (total: %d).", len(documents), total)

    return total, task_uids


def main():
    parser = argparse.ArgumentParser(description="Index acordaos into Meilisearch.")
    parser.add_argument(
        "--full", action="store_true", help="Full reindex (clear and rebuild)."
    )
    args = parser.parse_args()

    database_url = os.environ.get("DATABASE_URL")
    meili_url = os.environ.get("MEILISEARCH_URL", "http://localhost:7700")
    meili_key = os.environ.get("MEILI_MASTER_KEY", "")

    if not database_url:
        logger.error("DATABASE_URL not set.")
        sys.exit(1)

    client = meilisearch.Client(meili_url, meili_key, timeout=30)
    conn = psycopg2.connect(database_url)

    try:
        health = client.health()
        logger.info("Meilisearch status: %s", health["status"])

        if args.full:
            try:
                client.index(INDEX_NAME).delete()
                logger.info("Deleted existing index for full reindex.")
                time.sleep(1)
            except meilisearch.errors.MeilisearchApiError:
                pass
            since = None
        else:
            since = get_watermark(conn)
            logger.info("Incremental run since watermark: %s", since)

        index = configure_index(client, force_settings=args.full)

        # Compute new watermark BEFORE indexing; if the run finishes
        # successfully we'll persist it. Doing it now means we capture
        # rows updated up to "start of run", not "end" — anything updated
        # mid-run is still picked up next time.
        new_watermark = get_max_atualizado(conn, since) or since

        start = time.time()
        total, task_uids = index_documents(index, conn, since=since)
        elapsed = time.time() - start

        logger.info("Waiting for %d indexing tasks to complete...", len(task_uids))
        for uid in task_uids:
            client.wait_for_task(uid, timeout_in_ms=120000)

        stats = index.get_stats()
        logger.info(
            "Indexing complete: %d documents sent, %d in index, %.1fs elapsed.",
            total,
            stats.number_of_documents,
            elapsed,
        )

        if new_watermark is not None and total > 0:
            update_watermark(conn, new_watermark, stats.number_of_documents)
            logger.info("Watermark advanced to %s.", new_watermark)
        elif total == 0:
            logger.info("No new documents — watermark unchanged.")

    finally:
        conn.close()


if __name__ == "__main__":
    main()
