#!/usr/bin/env python3
"""Check all active alertas against new acordaos and send email notifications.

Run after the daily crawl:
    python -m scripts.check_alertas

Requires: DATABASE_URL, MEILISEARCH_URL, MEILI_MASTER_KEY, RESEND_API_KEY
"""

import asyncio
import logging
import os
import sys

import asyncpg
import meilisearch

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

MEILI_INDEX = "acordaos"


def search_new_acordaos(meili_client, query: str, tribunais: list[str] | None, since_timestamp: int) -> list[dict]:
    """Search Meilisearch for acordaos matching the query that are newer than since_timestamp."""
    index = meili_client.index(MEILI_INDEX)

    filters = [f"data_sessao >= {since_timestamp}"]
    if tribunais:
        tribunal_filter = " OR ".join(f'tribunal = "{t}"' for t in tribunais)
        filters.append(f"({tribunal_filter})")

    result = index.search(query, {
        "filter": " AND ".join(filters),
        "limit": 20,
        "sort": ["data_sessao:desc"],
        "attributesToRetrieve": ["id", "processo", "tribunal", "data_sessao_str", "sumario", "relator"],
    })

    return result.get("hits", [])


def send_alerta_email(email: str, nome: str, query: str, hits: list[dict]):
    """Send alert email via Resend."""
    resend_key = os.environ.get("RESEND_API_KEY")
    if not resend_key:
        logger.warning("RESEND_API_KEY not set — skipping email to %s", email)
        return

    try:
        import resend
        resend.api_key = resend_key
    except ImportError:
        logger.warning("resend package not installed — skipping email")
        return

    results_html = ""
    for hit in hits[:10]:
        tribunal = hit.get("tribunal", "")
        processo = hit.get("processo", "")
        data = hit.get("data_sessao_str", "")
        relator = hit.get("relator", "")
        sumario = (hit.get("sumario") or "")[:200]
        if sumario:
            sumario += "..."

        results_html += f"""
        <div style="border-left: 3px solid #e5e5e5; padding-left: 12px; margin-bottom: 16px;">
            <strong>{tribunal}</strong> — {processo}
            <span style="color: #888; font-size: 12px;">({data})</span><br/>
            <span style="color: #666; font-size: 13px;">Relator: {relator}</span><br/>
            <span style="color: #444; font-size: 13px;">{sumario}</span>
        </div>
        """

    html = f"""
    <div style="font-family: -apple-system, sans-serif; max-width: 600px; margin: 0 auto;">
        <h2 style="color: #111;">Novos acordaos para o seu alerta</h2>
        <p style="color: #555;">
            Ola {nome or 'utilizador'},<br/>
            Encontramos <strong>{len(hits)}</strong> novo(s) acordao(s) para o alerta
            <em>"{query}"</em>:
        </p>
        {results_html}
        <p style="color: #888; font-size: 12px; margin-top: 24px;">
            Pode gerir os seus alertas em togga.pt/alertas
        </p>
    </div>
    """

    email_from = os.environ.get("EMAIL_FROM", "alertas@togga.pt")

    resend.Emails.send({
        "from": f"Togga <{email_from}>",
        "to": [email],
        "subject": f"Togga — {len(hits)} novo(s) acordao(s) para \"{query}\"",
        "html": html,
    })
    logger.info("Email sent to %s for query '%s' (%d hits)", email, query, len(hits))


async def main():
    database_url = os.environ.get("DATABASE_URL")
    meili_url = os.environ.get("MEILISEARCH_URL", "http://localhost:7700")
    meili_key = os.environ.get("MEILI_MASTER_KEY", "")

    if not database_url:
        logger.error("DATABASE_URL not set.")
        sys.exit(1)

    conn = await asyncpg.connect(database_url)
    meili = meilisearch.Client(meili_url, meili_key)

    try:
        # Get all active alertas with user info
        rows = await conn.fetch("""
            SELECT a.id, a.query, a.tribunais, a.ultimo_check,
                   u.email, u.nome
            FROM alertas a
            JOIN utilizadores u ON u.id = a.user_id
            WHERE a.ativo = true
              AND u.plano = 'pro'
              AND u.plano_ativo_ate >= CURRENT_DATE
        """)

        logger.info("Found %d active alertas to check.", len(rows))

        for row in rows:
            alerta_id = row["id"]
            query = row["query"]
            tribunais = row["tribunais"]
            ultimo_check = row["ultimo_check"]

            # Convert ultimo_check to unix timestamp for Meilisearch filter
            since_ts = int(ultimo_check.timestamp())

            hits = search_new_acordaos(meili, query, tribunais, since_ts)

            if hits:
                logger.info("Alerta %d ('%s'): %d new hits", alerta_id, query, len(hits))
                send_alerta_email(row["email"], row["nome"], query, hits)
            else:
                logger.debug("Alerta %d ('%s'): no new hits", alerta_id, query)

            # Update ultimo_check
            await conn.execute(
                "UPDATE alertas SET ultimo_check = NOW() WHERE id = $1",
                alerta_id,
            )

        logger.info("Alertas check complete.")

    finally:
        await conn.close()


if __name__ == "__main__":
    asyncio.run(main())
