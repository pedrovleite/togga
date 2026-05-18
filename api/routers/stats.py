import asyncpg
from fastapi import APIRouter, Depends

from dependencies import get_db

router = APIRouter()


@router.get("")
async def get_stats(db: asyncpg.Pool = Depends(get_db)) -> dict:
    """Return platform-wide statistics.

    Lê das materialized views `mv_stats_*` (migration 022) — refresh
    automático em `close_spider` de cada crawler run. Substitui 5 full
    table scans em `acordaos` (~326k rows, ~2.4s) por 3 SELECTs em MVs
    com unique index (~5ms).
    """
    async with db.acquire() as conn:
        totals = await conn.fetchrow(
            """
            SELECT total_acordaos, total_tribunais, total_relatores,
                   ultimo_acordao
            FROM mv_stats_totals
            WHERE id = 1
            """
        )

        # `descritores` é tabela própria, count é O(rows) mas ~10k rows
        # — barato; manter direto evita 4ª MV.
        total_descritores = await conn.fetchval(
            "SELECT COUNT(*) FROM descritores"
        )

        acordaos_por_ano = await conn.fetch(
            """
            SELECT ano, total
            FROM mv_stats_por_ano
            ORDER BY ano DESC
            """
        )

        por_tribunal = await conn.fetch(
            """
            SELECT tribunal, total
            FROM mv_stats_por_tribunal
            ORDER BY total DESC
            """
        )

    return {
        "total_acordaos": (totals["total_acordaos"] if totals else 0) or 0,
        "total_tribunais": (totals["total_tribunais"] if totals else 0) or 0,
        "total_descritores": total_descritores or 0,
        "total_relatores": (totals["total_relatores"] if totals else 0) or 0,
        "ultimo_acordao": (
            totals["ultimo_acordao"].isoformat()
            if totals and totals["ultimo_acordao"]
            else None
        ),
        "acordaos_por_ano": [
            {"ano": row["ano"], "total": row["total"]}
            for row in acordaos_por_ano
        ],
        "por_tribunal": [
            {"tribunal": row["tribunal"], "total": row["total"]}
            for row in por_tribunal
        ],
    }
