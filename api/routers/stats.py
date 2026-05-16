import asyncpg
from fastapi import APIRouter, Depends

from dependencies import get_db

router = APIRouter()


@router.get("")
async def get_stats(db: asyncpg.Pool = Depends(get_db)) -> dict:
    """Return platform-wide statistics."""
    async with db.acquire() as conn:
        # Soft-deleted (`removed_at IS NOT NULL`) é exclusão lógica feita
        # quando o spider apanha 404/401 na fonte; não deve aparecer em
        # nenhum count user-facing. Admin/crawler já filtra; sem este
        # filtro a homepage divergia ~11 do admin (incidente 2026-05-16).
        total_acordaos = await conn.fetchval(
            "SELECT COUNT(*) FROM acordaos WHERE removed_at IS NULL"
        )

        total_tribunais = await conn.fetchval(
            "SELECT COUNT(DISTINCT tribunal) FROM acordaos WHERE removed_at IS NULL"
        )

        total_descritores = await conn.fetchval("SELECT COUNT(*) FROM descritores")

        total_relatores = await conn.fetchval(
            "SELECT COUNT(DISTINCT relator) FROM acordaos "
            "WHERE relator IS NOT NULL AND relator != '' AND removed_at IS NULL"
        )

        ultimo_acordao = await conn.fetchval(
            "SELECT MAX(data_sessao) FROM acordaos WHERE removed_at IS NULL"
        )

        acordaos_por_ano = await conn.fetch(
            """
            SELECT EXTRACT(YEAR FROM data_sessao)::int AS ano, COUNT(*) AS total
            FROM acordaos
            WHERE data_sessao IS NOT NULL AND removed_at IS NULL
            GROUP BY ano
            ORDER BY ano DESC
            """
        )

        por_tribunal = await conn.fetch(
            """
            SELECT tribunal, COUNT(*) AS total
            FROM acordaos
            WHERE removed_at IS NULL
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
