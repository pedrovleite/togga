from typing import Annotated

import asyncpg
from fastapi import APIRouter, Depends, Query

from dependencies import get_db

router = APIRouter()


@router.get("")
async def autocomplete_descritores(
    q: Annotated[str, Query(min_length=1, max_length=200)],
    limit: Annotated[int, Query(ge=1, le=50)] = 10,
    db: asyncpg.Pool = Depends(get_db),
) -> list[dict]:
    """Autocomplete descritores by prefix."""
    rows = await db.fetch(
        """
        SELECT id, nome, COUNT(ad.acordao_id) AS total
        FROM descritores d
        LEFT JOIN acordao_descritores ad ON ad.descritor_id = d.id
        WHERE d.nome ILIKE $1
        GROUP BY d.id, d.nome
        ORDER BY total DESC, d.nome ASC
        LIMIT $2
        """,
        f"{q}%",
        limit,
    )

    return [
        {"id": row["id"], "nome": row["nome"], "total": row["total"]}
        for row in rows
    ]
