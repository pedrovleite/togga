import re
from datetime import date
from typing import Annotated

import asyncpg
from fastapi import APIRouter, Depends, Query
from meilisearch import Client as MeiliClient

from dependencies import get_db, get_meili
from models.acordao import AcordaoSummary, SearchFacets, SearchResponse
from services.search_service import search_acordaos

router = APIRouter()

PROCESSO_PATTERN = re.compile(r"\d+/\d+")


@router.get("/search", response_model=SearchResponse)
async def search(
    q: Annotated[str, Query(min_length=1, max_length=500)],
    tribunal: Annotated[list[str] | None, Query()] = None,
    area: str | None = None,
    relator: str | None = None,
    data_de: date | None = None,
    data_ate: date | None = None,
    page: Annotated[int, Query(ge=1)] = 1,
    per_page: Annotated[int, Query(ge=1, le=100)] = 20,
    sort: str = "relevance",
    meili: MeiliClient = Depends(get_meili),
    db: asyncpg.Pool = Depends(get_db),
) -> SearchResponse:
    """Search acordaos via Meilisearch, with fallback to PostgreSQL for processo numbers."""

    # If query looks like a processo number, use PostgreSQL trigram search
    if PROCESSO_PATTERN.search(q):
        return await _search_by_processo(db, q, page, per_page)

    return await search_acordaos(
        meili=meili,
        q=q,
        tribunal=tribunal,
        area=area,
        relator=relator,
        data_de=data_de,
        data_ate=data_ate,
        page=page,
        per_page=per_page,
        sort=sort,
    )


async def _search_by_processo(
    db: asyncpg.Pool,
    q: str,
    page: int,
    per_page: int,
) -> SearchResponse:
    """Fallback search by processo number using PostgreSQL trigram similarity."""
    offset = (page - 1) * per_page

    count_row = await db.fetchval(
        """
        SELECT COUNT(*)
        FROM acordaos
        WHERE processo % $1 OR processo ILIKE $2
        """,
        q,
        f"%{q}%",
    )

    rows = await db.fetch(
        """
        SELECT id, processo, tribunal, data, sumario, relator, area,
               similarity(processo, $1) AS sim
        FROM acordaos
        WHERE processo % $1 OR processo ILIKE $2
        ORDER BY sim DESC, data DESC
        LIMIT $3 OFFSET $4
        """,
        q,
        f"%{q}%",
        per_page,
        offset,
    )

    results = [
        AcordaoSummary(
            id=str(row["id"]),
            processo=row["processo"],
            tribunal=row["tribunal"],
            data=row["data"],
            sumario=row["sumario"] or "",
            relator=row["relator"] or "",
            area=row["area"] or "",
            highlights={},
        )
        for row in rows
    ]

    return SearchResponse(
        total=count_row or 0,
        page=page,
        per_page=per_page,
        query=q,
        facets=SearchFacets(tribunais={}, areas={}, anos={}),
        results=results,
    )
