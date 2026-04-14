from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from dependencies import get_db, require_pro

router = APIRouter()

MAX_ALERTAS_PRO = 10


class AlertaCreate(BaseModel):
    query: str
    tribunais: list[str] | None = None


class AlertaOut(BaseModel):
    id: int
    query: str
    tribunais: list[str] | None
    ativo: bool
    criado_em: str


@router.get("")
async def list_alertas(
    user: dict = Depends(require_pro),
    db=Depends(get_db),
) -> list[AlertaOut]:
    rows = await db.fetch(
        """
        SELECT id, query, tribunais, ativo, criado_em::text
        FROM alertas
        WHERE user_id = $1
        ORDER BY criado_em DESC
        """,
        user["id"],
    )
    return [AlertaOut(**dict(r)) for r in rows]


@router.post("", status_code=201)
async def create_alerta(
    body: AlertaCreate,
    user: dict = Depends(require_pro),
    db=Depends(get_db),
) -> AlertaOut:
    count = await db.fetchval(
        "SELECT COUNT(*) FROM alertas WHERE user_id = $1 AND ativo = true",
        user["id"],
    )
    if count >= MAX_ALERTAS_PRO:
        raise HTTPException(
            status_code=400,
            detail=f"Limite de {MAX_ALERTAS_PRO} alertas atingido",
        )

    query = body.query.strip()
    if not query:
        raise HTTPException(status_code=400, detail="Query vazia")

    row = await db.fetchrow(
        """
        INSERT INTO alertas (user_id, query, tribunais)
        VALUES ($1, $2, $3)
        RETURNING id, query, tribunais, ativo, criado_em::text
        """,
        user["id"],
        query,
        body.tribunais,
    )
    return AlertaOut(**dict(row))


@router.patch("/{alerta_id}")
async def toggle_alerta(
    alerta_id: int,
    user: dict = Depends(require_pro),
    db=Depends(get_db),
) -> AlertaOut:
    row = await db.fetchrow(
        """
        UPDATE alertas SET ativo = NOT ativo
        WHERE id = $1 AND user_id = $2
        RETURNING id, query, tribunais, ativo, criado_em::text
        """,
        alerta_id,
        user["id"],
    )
    if not row:
        raise HTTPException(status_code=404, detail="Alerta não encontrado")
    return AlertaOut(**dict(row))


@router.delete("/{alerta_id}", status_code=204)
async def delete_alerta(
    alerta_id: int,
    user: dict = Depends(require_pro),
    db=Depends(get_db),
) -> None:
    result = await db.execute(
        "DELETE FROM alertas WHERE id = $1 AND user_id = $2",
        alerta_id,
        user["id"],
    )
    if result == "DELETE 0":
        raise HTTPException(status_code=404, detail="Alerta não encontrado")
