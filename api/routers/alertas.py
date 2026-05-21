"""Public alertas endpoints (no auth required).

Used for unsubscribe-via-email-link flow. Authenticated CRUD lives em
`pro/alertas.py`.
"""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from dependencies import get_db

router = APIRouter()


class UnsubscribeRequest(BaseModel):
    token: str


@router.post("/unsubscribe")
async def unsubscribe(body: UnsubscribeRequest, db=Depends(get_db)) -> dict:
    """Disable ALL alertas for the user whose digest_unsub_token matches.

    Idempotente: chamadas múltiplas com o mesmo token simplesmente
    mantêm os alertas como inativos (não dão erro).
    """
    token = body.token.strip()
    if not token:
        raise HTTPException(status_code=400, detail="Token vazio")

    row = await db.fetchrow(
        "SELECT id, email FROM utilizadores WHERE digest_unsub_token::text = $1",
        token,
    )
    if not row:
        raise HTTPException(status_code=404, detail="Token inválido")

    await db.execute(
        "UPDATE app.alertas SET ativo = false WHERE user_id = $1",
        row["id"],
    )
    return {
        "message": "Inscrição cancelada. Todos os alertas foram desactivados.",
        "email": row["email"],
    }
