"""Endpoint `/api/processos/{processo}` — retorna lista de acórdãos.

Após PRD multi-acórdão (migration 023), múltiplas rows podem partilhar
o mesmo `processo` (ex: decisão sumária + plenário no TC). Este
endpoint substitui a assumption antiga "1 processo = 1 acórdão" e
retorna sempre uma lista paginada.

Backward compat: header `Accept: application/vnd.togga.v1+json` retorna
o primeiro item como single object (clientes legacy).

Story 4.1 do PRD multi-acórdão.
"""

from datetime import date

import asyncpg
from fastapi import APIRouter, Depends, Header, HTTPException, Query

from dependencies import get_db

router = APIRouter()


@router.get("/{processo}")
async def get_processo(
    processo: str,
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    accept: str | None = Header(default=None),
    db: asyncpg.Pool = Depends(get_db),
):
    """Retorna lista de acórdãos para um processo.

    Ordenação: `data_sessao DESC NULLS LAST, n_documento DESC`.
    Campo `primary: true` no row com maior data_sessao (tie-break por
    LENGTH(texto_integral)) — para FR-D5 canonical link.
    """
    offset = (page - 1) * per_page

    rows = await db.fetch(
        """
        SELECT
            id,
            tribunal,
            source,
            processo,
            n_documento,
            data_sessao,
            relator,
            seccao,
            url_original,
            LEFT(texto_integral, 200) AS texto_snippet,
            LENGTH(texto_integral) AS texto_len
        FROM acordaos
        WHERE processo = $1 AND removed_at IS NULL
        ORDER BY data_sessao DESC NULLS LAST, n_documento DESC NULLS LAST
        LIMIT $2 OFFSET $3
        """,
        processo, per_page, offset,
    )

    if not rows and page == 1:
        raise HTTPException(status_code=404, detail="Processo não encontrado")

    # Total count para paginação (separate query — fast com index em
    # `acordaos_tribunal_processo_idx` que mantemos como índice plain).
    total = await db.fetchval(
        "SELECT COUNT(*) FROM acordaos WHERE processo=$1 AND removed_at IS NULL",
        processo,
    )

    # primary: row com maior data_sessao, tie-break por texto_len.
    items = [dict(r) for r in rows]
    if items:
        primary = max(
            items,
            key=lambda r: (
                r["data_sessao"] or date.min,
                r["texto_len"] or 0,
            ),
        )
        primary_id = primary["id"]
        for it in items:
            it["primary"] = it["id"] == primary_id
            # Don't leak texto_len in payload
            it.pop("texto_len", None)

    # Backward compat: legacy clients podem aceitar single object
    if accept and "application/vnd.togga.v1+json" in accept:
        return items[0] if items else None

    return {
        "processo": processo,
        "total": total,
        "page": page,
        "per_page": per_page,
        "items": items,
    }
