from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from dependencies import get_db, require_pro

router = APIRouter()

MAX_ALERTAS_PRO = 10


class AlertaCreate(BaseModel):
    query: str
    nome: str | None = None
    tribunais: list[str] | None = None
    area_tematica: str | None = None


class AlertaOut(BaseModel):
    id: int
    nome: str | None
    query: str
    tribunais: list[str] | None
    area_tematica: str | None
    ativo: bool
    criado_em: str


@router.get("")
async def list_alertas(
    user: dict = Depends(require_pro),
    db=Depends(get_db),
) -> list[AlertaOut]:
    rows = await db.fetch(
        """
        SELECT id, nome, query, tribunais, area_tematica, ativo, criado_em::text
        FROM app.alertas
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
    # FR-F1: soft gate — Pro user precisa verificar email antes de criar
    # alertas. Email digest depende de email válido + DKIM signing.
    if user.get("email_verified_em") is None:
        raise HTTPException(
            status_code=403,
            detail="Verifica o teu email antes de criar alertas",
        )

    count = await db.fetchval(
        "SELECT COUNT(*) FROM app.alertas WHERE user_id = $1 AND ativo = true",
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

    nome = (body.nome or "").strip() or None
    area_tematica = (body.area_tematica or "").strip() or None

    row = await db.fetchrow(
        """
        INSERT INTO app.alertas (user_id, nome, query, tribunais, area_tematica)
        VALUES ($1, $2, $3, $4, $5)
        RETURNING id, nome, query, tribunais, area_tematica, ativo, criado_em::text
        """,
        user["id"],
        nome,
        query,
        body.tribunais,
        area_tematica,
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
        UPDATE app.alertas SET ativo = NOT ativo
        WHERE id = $1 AND user_id = $2
        RETURNING id, nome, query, tribunais, area_tematica, ativo, criado_em::text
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
        "DELETE FROM app.alertas WHERE id = $1 AND user_id = $2",
        alerta_id,
        user["id"],
    )
    if result == "DELETE 0":
        raise HTTPException(status_code=404, detail="Alerta não encontrado")
