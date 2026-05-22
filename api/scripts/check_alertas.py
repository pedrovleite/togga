#!/usr/bin/env python3
"""Daily email digest: 1 email/user agregando matches de TODOS os alertas.

Run hourly via cron `togga-alertas-digest`. Cada hora processa apenas
os users cujo `digest_hora` (Europe/Lisbon) corresponde à hora actual
E que ainda não receberam digest hoje.

PRD: prd-togga-alertas-email-digest.md (FR-C1, C2, C3, F1).

Requires env: DATABASE_URL, MEILISEARCH_URL, MEILI_MASTER_KEY,
RESEND_API_KEY, FRONTEND_URL.
"""

import asyncio
import logging
import os
import sys
from datetime import datetime

import asyncpg
import meilisearch

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

MEILI_INDEX = "acordaos"
MAX_HITS_PER_ALERTA = 10


def search_alerta_hits(meili_client, alerta: dict, since_ts: int) -> list[dict]:
    """Search Meili for new acordaos matching this alerta since `since_ts`."""
    index = meili_client.index(MEILI_INDEX)

    filters = [f"data_sessao >= {since_ts}"]
    if alerta.get("tribunais"):
        tribunal_filter = " OR ".join(f'tribunal = "{t}"' for t in alerta["tribunais"])
        filters.append(f"({tribunal_filter})")
    if alerta.get("area_tematica"):
        # Meili filter por substring match na área temática
        filters.append(f'area_tematica = "{alerta["area_tematica"]}"')

    result = index.search(alerta["query"], {
        "filter": " AND ".join(filters),
        "limit": MAX_HITS_PER_ALERTA,
        "sort": ["data_sessao:desc"],
        "attributesToRetrieve": [
            "id", "processo", "tribunal", "data_sessao_str", "sumario", "relator",
        ],
    })
    return result.get("hits", [])


def build_digest_html(user: dict, sections: list[dict], unsub_token: str, frontend_url: str) -> str:
    """Construct aggregated HTML email body.

    sections: list of {alerta: {...}, hits: [...]}. Apenas alertas com hits>0.
    """
    nome = user.get("nome") or "utilizador"
    total_hits = sum(len(s["hits"]) for s in sections)
    total_alertas = len(sections)

    sections_html = ""
    for sec in sections:
        a = sec["alerta"]
        hits = sec["hits"]
        header_label = a.get("nome") or f'"{a["query"]}"'
        sections_html += f"""
        <div style="margin-top: 24px; padding-top: 16px; border-top: 1px solid #e5e5e5;">
            <h3 style="margin: 0 0 8px 0; color: #111; font-size: 16px;">
                🔍 {header_label}
                <span style="color: #888; font-weight: normal; font-size: 13px;">
                    — {len(hits)} novo(s)
                </span>
            </h3>
        """
        for hit in hits:
            tribunal = hit.get("tribunal", "")
            processo = hit.get("processo", "")
            data = hit.get("data_sessao_str", "")
            relator = hit.get("relator", "")
            sumario = (hit.get("sumario") or "").strip()[:300]
            if len(hit.get("sumario", "") or "") > 300:
                sumario += "…"
            acordao_url = f"{frontend_url}/acordao/{hit.get('id', '')}"
            sections_html += f"""
            <div style="padding: 10px 0; border-bottom: 1px dashed #eee;">
                <a href="{acordao_url}" style="color: #1a56db; text-decoration: none; font-weight: 600;">
                    {tribunal} — {processo}
                </a>
                <span style="color: #888; font-size: 12px; margin-left: 8px;">({data})</span><br/>
                {f'<span style="color: #666; font-size: 13px;">Relator: {relator}</span><br/>' if relator else ''}
                {f'<span style="color: #444; font-size: 13px;">{sumario}</span>' if sumario else ''}
            </div>
            """
        sections_html += "</div>"

    unsub_url = f"{frontend_url}/alertas/unsubscribe?token={unsub_token}"
    manage_url = f"{frontend_url}/alertas"
    privacy_url = f"{frontend_url}/privacidade"

    return f"""
    <div style="font-family: -apple-system, BlinkMacSystemFont, sans-serif; max-width: 640px; margin: 0 auto; padding: 24px; background: #fff;">
        <h2 style="color: #111; margin: 0 0 4px 0;">Bom dia, {nome}</h2>
        <p style="color: #555; margin: 0 0 16px 0;">
            {total_hits} novidade(s) para {total_alertas} dos seus alertas hoje.
        </p>
        {sections_html}
        <div style="margin-top: 32px; padding-top: 16px; border-top: 1px solid #e5e5e5; font-size: 12px; color: #888; text-align: center;">
            <a href="{manage_url}" style="color: #888; text-decoration: underline;">Gerir alertas</a>
            &nbsp;·&nbsp;
            <a href="{unsub_url}" style="color: #888; text-decoration: underline;">Cancelar inscrição</a>
            &nbsp;·&nbsp;
            <a href="{privacy_url}" style="color: #888; text-decoration: underline;">Privacidade</a>
        </div>
    </div>
    """


def send_digest_email(email: str, subject: str, html: str) -> bool:
    """Send via Resend. Returns True on success, False on failure."""
    resend_key = os.environ.get("RESEND_API_KEY")
    if not resend_key:
        logger.warning("RESEND_API_KEY not set — skipping email to %s", email)
        return False
    try:
        import resend
        resend.api_key = resend_key
    except ImportError:
        logger.error("resend package not installed")
        return False

    email_from = os.environ.get("EMAIL_FROM", "Togga <alertas@togga.pt>")
    try:
        resend.Emails.send({
            "from": email_from,
            "to": [email],
            "subject": subject,
            "html": html,
        })
        return True
    except Exception as e:
        logger.exception("Failed to send digest to %s: %s", email, e)
        return False


async def process_user(conn, meili, user: dict, frontend_url: str) -> int:
    """Process digest for one user. Returns count of hits sent.

    Steps:
    1. Determine `since_ts` (last digest ou hoje 00:00 Lisbon se NULL)
    2. Fetch active alertas
    3. Search Meili para cada
    4. Aggregate, send se total > 0
    5. Update ultimo_digest_em
    """
    user_id = user["id"]
    ultimo = user["ultimo_digest_em"]
    if ultimo:
        since_ts = int(ultimo.timestamp())
    else:
        # Primeiro digest: olhar para últimas 24h
        since_ts = int((datetime.utcnow().timestamp())) - 86400

    rows = await conn.fetch(
        """
        SELECT id, nome, query, tribunais, area_tematica
        FROM app.alertas
        WHERE user_id = $1 AND ativo = true
        ORDER BY criado_em ASC
        """,
        user_id,
    )

    sections = []
    for row in rows:
        alerta = dict(row)
        hits = search_alerta_hits(meili, alerta, since_ts)
        if hits:
            sections.append({"alerta": alerta, "hits": hits})

    total_hits = sum(len(s["hits"]) for s in sections)

    if total_hits == 0:
        logger.info("User %s (%s): 0 hits, skip email", user_id, user["email"])
    else:
        html = build_digest_html(user, sections, str(user["digest_unsub_token"]), frontend_url)
        subject = f"Togga — {total_hits} novidade(s) nos teus alertas"
        ok = send_digest_email(user["email"], subject, html)
        if ok:
            logger.info("User %s (%s): sent digest with %d hits", user_id, user["email"], total_hits)
        else:
            logger.error("User %s (%s): failed to send digest", user_id, user["email"])

    # Update watermark independente de send (avoids infinite retries)
    await conn.execute(
        "UPDATE utilizadores SET ultimo_digest_em = NOW() WHERE id = $1",
        user_id,
    )
    return total_hits


async def main():
    database_url = os.environ.get("DATABASE_URL")
    meili_url = os.environ.get("MEILISEARCH_URL", "http://localhost:7700")
    meili_key = os.environ.get("MEILI_MASTER_KEY", "")
    frontend_url = os.environ.get("FRONTEND_URL", "https://togga.pt")

    if not database_url:
        logger.error("DATABASE_URL not set.")
        sys.exit(1)

    conn = await asyncpg.connect(database_url)
    meili = meilisearch.Client(meili_url, meili_key)

    try:
        # Users Pro com:
        # - digest_hora = hora actual (Europe/Lisbon)
        # - sem digest hoje (ultimo_digest_em NULL ou < hoje meia-noite Lisbon)
        # - subscrição activa
        users = await conn.fetch(
            """
            SELECT id, email, nome, digest_hora, ultimo_digest_em, digest_unsub_token
            FROM utilizadores
            WHERE plano = 'pro'
              AND plano_ativo_ate >= CURRENT_DATE
              AND digest_hora = EXTRACT(HOUR FROM NOW() AT TIME ZONE 'Europe/Lisbon')::INT
              AND (
                  ultimo_digest_em IS NULL
                  OR ultimo_digest_em < (DATE_TRUNC('day', NOW() AT TIME ZONE 'Europe/Lisbon')
                                          AT TIME ZONE 'Europe/Lisbon')
              )
            """
        )
        logger.info("Hour %d Lisbon: %d users to process",
                    int(datetime.utcnow().hour), len(users))

        emails_sent = 0
        total_hits = 0
        for user in users:
            hits = await process_user(conn, meili, dict(user), frontend_url)
            total_hits += hits
            if hits > 0:
                emails_sent += 1

        logger.info("Digest run complete: %d users, %d emails sent, %d total hits",
                    len(users), emails_sent, total_hits)

        # Audit log
        await conn.execute(
            """
            INSERT INTO admin_audit_log (admin_id, acao, detalhes)
            VALUES (NULL, 'alertas_digest', $1::jsonb)
            """,
            f'{{"users_checked": {len(users)}, "emails_sent": {emails_sent}, "total_hits": {total_hits}}}',
        )
    finally:
        await conn.close()


if __name__ == "__main__":
    asyncio.run(main())
