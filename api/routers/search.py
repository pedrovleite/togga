import re
from datetime import date
from typing import Annotated

import asyncpg
from fastapi import APIRouter, Depends, Query
from meilisearch import Client as MeiliClient

import json

from dependencies import get_current_user, get_db, get_meili, get_redis, check_search_rate_limit, require_auth
from models.acordao import AcordaoSummary, SearchFacets, SearchResponse
from services.search_service import search_acordaos

router = APIRouter()

PROCESSO_PATTERN = re.compile(r"\d+/\d+")


@router.get("/search", response_model=SearchResponse)
async def search(
    q: Annotated[str, Query(min_length=1, max_length=500)],
    tribunal: Annotated[list[str] | None, Query()] = None,
    area_tematica: str | None = None,
    relator: str | None = None,
    meio_processual: str | None = None,
    data_de: date | None = None,
    data_ate: date | None = None,
    page: Annotated[int, Query(ge=1)] = 1,
    per_page: Annotated[int, Query(ge=1, le=100)] = 20,
    sort: str = "relevance",
    match: str = "any",
    meili: MeiliClient = Depends(get_meili),
    db: asyncpg.Pool = Depends(get_db),
    redis=Depends(get_redis),
    user: dict | None = Depends(get_current_user),
    _rate: None = Depends(check_search_rate_limit),
) -> SearchResponse:
    """Search acordaos via Meilisearch, with fallback to PostgreSQL for processo numbers."""

    # If query looks like a processo number, use PostgreSQL search
    if PROCESSO_PATTERN.search(q):
        result = await _search_by_processo(db, q, page, per_page)
    else:
        result = await search_acordaos(
            meili=meili,
            q=q,
            tribunal=tribunal,
            area_tematica=area_tematica,
            relator=relator,
            meio_processual=meio_processual,
            data_de=data_de,
            data_ate=data_ate,
            page=page,
            per_page=per_page,
            sort=sort,
            match=match,
            redis_client=redis,
        )

    # Save to history (authenticated users, first page only)
    if user and page == 1:
        filtros = {}
        if tribunal:
            filtros["tribunal"] = tribunal
        if sort != "relevance":
            filtros["sort"] = sort
        if match != "any":
            filtros["match"] = match
        try:
            await db.execute(
                """
                INSERT INTO app.historico_pesquisas (user_id, query, filtros, total_resultados)
                VALUES ($1, $2, $3, $4)
                """,
                user["id"],
                q,
                json.dumps(filtros),
                result.total,
            )
        except Exception:
            pass  # Don't fail the search if history insert fails

    return result


async def _search_by_processo(
    db: asyncpg.Pool,
    q: str,
    page: int,
    per_page: int,
) -> SearchResponse:
    """Search by processo number using PostgreSQL ILIKE + trigram similarity."""
    offset = (page - 1) * per_page

    # Strip punctuation for flexible matching
    q_clean = re.sub(r"[^\w/.]", "", q)

    count_row = await db.fetchval(
        """
        SELECT COUNT(*)
        FROM acordaos
        WHERE processo ILIKE $1
          AND removed_at IS NULL
        """,
        f"%{q_clean}%",
    )

    rows = await db.fetch(
        """
        SELECT id, processo, tribunal, data_sessao, data_sessao_precisao,
               sumario, relator,
               area_tematica, decisao_resumo, url_original
        FROM acordaos
        WHERE processo ILIKE $1
          AND removed_at IS NULL
        ORDER BY data_sessao DESC NULLS LAST
        LIMIT $2 OFFSET $3
        """,
        f"%{q_clean}%",
        per_page,
        offset,
    )

    results = [
        AcordaoSummary(
            id=str(row["id"]),
            processo=row["processo"],
            tribunal=row["tribunal"],
            data_sessao=row["data_sessao"],
            data_sessao_precisao=row["data_sessao_precisao"] or "exact",
            sumario=row["sumario"] or "",
            relator=row["relator"] or "",
            area_tematica=row["area_tematica"],
            decisao_resumo=row["decisao_resumo"],
            url_original=row["url_original"],
            highlights={},
        )
        for row in rows
    ]

    return SearchResponse(
        total=count_row or 0,
        page=page,
        per_page=per_page,
        query=q,
        facets=SearchFacets(tribunais={}, areas={}),
        results=results,
    )


@router.get("/search/history")
async def search_history(
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    user: dict = Depends(require_auth),
    db: asyncpg.Pool = Depends(get_db),
) -> list[dict]:
    """Return the authenticated user's search history."""
    rows = await db.fetch(
        """
        SELECT id, query, filtros, total_resultados, criado_em
        FROM app.historico_pesquisas
        WHERE user_id = $1
        ORDER BY criado_em DESC
        LIMIT $2
        """,
        user["id"],
        limit,
    )

    return [
        {
            "id": row["id"],
            "query": row["query"],
            "filtros": json.loads(row["filtros"]) if row["filtros"] else {},
            "total_resultados": row["total_resultados"],
            "criado_em": row["criado_em"].isoformat() if row["criado_em"] else None,
        }
        for row in rows
    ]


@router.delete("/search/history/{entry_id}", status_code=204)
async def delete_history_entry(
    entry_id: int,
    user: dict = Depends(require_auth),
    db: asyncpg.Pool = Depends(get_db),
) -> None:
    """Delete a single search history entry."""
    await db.execute(
        "DELETE FROM app.historico_pesquisas WHERE id = $1 AND user_id = $2",
        entry_id,
        user["id"],
    )


@router.delete("/search/history", status_code=204)
async def clear_history(
    user: dict = Depends(require_auth),
    db: asyncpg.Pool = Depends(get_db),
) -> None:
    """Clear all search history for the authenticated user."""
    await db.execute(
        "DELETE FROM app.historico_pesquisas WHERE user_id = $1",
        user["id"],
    )
