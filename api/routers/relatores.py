from typing import Annotated

import asyncpg
from fastapi import APIRouter, Depends, Query

from dependencies import get_db

router = APIRouter()


@router.get("")
async def search_relatores(
    q: Annotated[str, Query(max_length=200)] = "",
    tribunal: str | None = None,
    limit: Annotated[int, Query(ge=1, le=50)] = 20,
    db: asyncpg.Pool = Depends(get_db),
) -> list[dict]:
    """Search relatores by name, optionally filtered by tribunal."""
    if tribunal:
        rows = await db.fetch(
            """
            SELECT relator, COUNT(*) AS total
            FROM acordaos
            WHERE tribunal = $1
              AND relator IS NOT NULL AND relator != ''
              AND relator ILIKE $2
              AND removed_at IS NULL
            GROUP BY relator
            ORDER BY total DESC, relator ASC
            LIMIT $3
            """,
            tribunal.upper(),
            f"%{q}%",
            limit,
        )
    else:
        rows = await db.fetch(
            """
            SELECT relator, COUNT(*) AS total
            FROM acordaos
            WHERE relator IS NOT NULL AND relator != ''
              AND relator ILIKE $1
              AND removed_at IS NULL
            GROUP BY relator
            ORDER BY total DESC, relator ASC
            LIMIT $2
            """,
            f"%{q}%",
            limit,
        )

    return [
        {"nome": row["relator"], "total": row["total"]}
        for row in rows
    ]
