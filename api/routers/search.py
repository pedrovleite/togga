import re
from datetime import date
from typing import Annotated

import asyncpg
from fastapi import APIRouter, Depends, Query
from meilisearch import Client as MeiliClient

from dependencies import get_db, get_meili, check_search_rate_limit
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
    _rate: None = Depends(check_search_rate_limit),
) -> SearchResponse:
    """Search acordaos via Meilisearch, with fallback to PostgreSQL for processo numbers."""

    # If query looks like a processo number, use PostgreSQL search
    if PROCESSO_PATTERN.search(q):
        return await _search_by_processo(db, q, page, per_page)

    return await search_acordaos(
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
    )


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
        """,
        f"%{q_clean}%",
    )

    rows = await db.fetch(
        """
        SELECT id, processo, tribunal, data_sessao, sumario, relator,
               area_tematica, decisao_resumo, url_original
        FROM acordaos
        WHERE processo ILIKE $1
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
