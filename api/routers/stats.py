import asyncpg
from fastapi import APIRouter, Depends

from dependencies import get_db

router = APIRouter()


@router.get("")
async def get_stats(db: asyncpg.Pool = Depends(get_db)) -> dict:
    """Return platform-wide statistics."""
    async with db.acquire() as conn:
        total_acordaos = await conn.fetchval("SELECT COUNT(*) FROM acordaos")

        total_tribunais = await conn.fetchval(
            "SELECT COUNT(DISTINCT tribunal) FROM acordaos"
        )

        total_descritores = await conn.fetchval("SELECT COUNT(*) FROM descritores")

        total_relatores = await conn.fetchval(
            "SELECT COUNT(DISTINCT relator) FROM acordaos WHERE relator IS NOT NULL AND relator != ''"
        )

        ultimo_acordao = await conn.fetchval(
            "SELECT MAX(data_sessao) FROM acordaos"
        )

        acordaos_por_ano = await conn.fetch(
            """
            SELECT EXTRACT(YEAR FROM data_sessao)::int AS ano, COUNT(*) AS total
            FROM acordaos
            WHERE data_sessao IS NOT NULL
            GROUP BY ano
            ORDER BY ano DESC
            LIMIT 20
            """
        )

        por_tribunal = await conn.fetch(
            """
            SELECT tribunal, COUNT(*) AS total
            FROM acordaos
            GROUP BY tribunal
            ORDER BY total DESC
            """
        )

    return {
        "total_acordaos": total_acordaos or 0,
        "total_tribunais": total_tribunais or 0,
        "total_descritores": total_descritores or 0,
        "total_relatores": total_relatores or 0,
        "ultimo_acordao": ultimo_acordao.isoformat() if ultimo_acordao else None,
        "acordaos_por_ano": [
            {"ano": row["ano"], "total": row["total"]}
            for row in acordaos_por_ano
        ],
        "por_tribunal": [
            {"tribunal": row["tribunal"], "total": row["total"]}
            for row in por_tribunal
        ],
    }
