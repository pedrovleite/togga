import asyncpg
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from dependencies import get_db, require_auth

router = APIRouter()


class NoteBody(BaseModel):
    texto: str
    cor: str = "amarelo"


@router.get("")
async def list_notes(
    user: dict = Depends(require_auth),
    db: asyncpg.Pool = Depends(get_db),
) -> list[dict]:
    """List all notes for the current user."""
    rows = await db.fetch(
        """
        SELECT a.id, a.acordao_id, a.texto, a.cor, a.criado_em, a.atualizado_em,
               ac.processo, ac.tribunal
        FROM app.anotacoes a
        JOIN acordaos ac ON ac.id = a.acordao_id
        WHERE a.user_id = $1
        ORDER BY a.atualizado_em DESC
        """,
        user["id"],
    )

    return [
        {
            "id": row["id"],
            "acordao_id": row["acordao_id"],
            "processo": row["processo"],
            "tribunal": row["tribunal"],
            "texto": row["texto"],
            "cor": row["cor"],
            "criado_em": row["criado_em"].isoformat() if row["criado_em"] else None,
            "atualizado_em": row["atualizado_em"].isoformat() if row["atualizado_em"] else None,
        }
        for row in rows
    ]


@router.get("/acordao/{acordao_id}")
async def get_note_for_acordao(
    acordao_id: int,
    user: dict = Depends(require_auth),
    db: asyncpg.Pool = Depends(get_db),
) -> dict | None:
    """Get the note for a specific acordao, or null."""
    row = await db.fetchrow(
        """
        SELECT id, texto, cor, criado_em, atualizado_em
        FROM app.anotacoes
        WHERE user_id = $1 AND acordao_id = $2
        """,
        user["id"],
        acordao_id,
    )

    if not row:
        return None

    return {
        "id": row["id"],
        "texto": row["texto"],
        "cor": row["cor"],
        "criado_em": row["criado_em"].isoformat() if row["criado_em"] else None,
        "atualizado_em": row["atualizado_em"].isoformat() if row["atualizado_em"] else None,
    }


@router.put("/acordao/{acordao_id}")
async def upsert_note(
    acordao_id: int,
    body: NoteBody,
    user: dict = Depends(require_auth),
    db: asyncpg.Pool = Depends(get_db),
) -> dict:
    """Create or update a note for a specific acordao."""
    row = await db.fetchrow(
        """
        INSERT INTO app.anotacoes (user_id, acordao_id, texto, cor)
        VALUES ($1, $2, $3, $4)
        ON CONFLICT (user_id, acordao_id)
        DO UPDATE SET texto = EXCLUDED.texto, cor = EXCLUDED.cor, atualizado_em = NOW()
        RETURNING id, texto, cor, criado_em, atualizado_em
        """,
        user["id"],
        acordao_id,
        body.texto,
        body.cor,
    )

    return {
        "id": row["id"],
        "texto": row["texto"],
        "cor": row["cor"],
        "criado_em": row["criado_em"].isoformat() if row["criado_em"] else None,
        "atualizado_em": row["atualizado_em"].isoformat() if row["atualizado_em"] else None,
    }


@router.delete("/acordao/{acordao_id}", status_code=204)
async def delete_note(
    acordao_id: int,
    user: dict = Depends(require_auth),
    db: asyncpg.Pool = Depends(get_db),
) -> None:
    """Delete a note for a specific acordao."""
    await db.execute(
        "DELETE FROM app.anotacoes WHERE user_id = $1 AND acordao_id = $2",
        user["id"],
        acordao_id,
    )
