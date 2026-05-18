import asyncpg
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from dependencies import get_db, require_auth

router = APIRouter()


class CollectionBody(BaseModel):
    nome: str
    descricao: str = ""


@router.get("")
async def list_collections(
    user: dict = Depends(require_auth),
    db: asyncpg.Pool = Depends(get_db),
) -> list[dict]:
    """List collections with acordao count."""
    rows = await db.fetch(
        """
        SELECT c.id, c.nome, c.descricao, c.criado_em,
               COUNT(ca.acordao_id) AS total
        FROM app.colecoes c
        LEFT JOIN app.colecao_acordaos ca ON ca.colecao_id = c.id
        WHERE c.user_id = $1
        GROUP BY c.id
        ORDER BY c.criado_em DESC
        """,
        user["id"],
    )

    return [
        {
            "id": row["id"],
            "nome": row["nome"],
            "descricao": row["descricao"],
            "total": row["total"],
            "criado_em": row["criado_em"].isoformat() if row["criado_em"] else None,
        }
        for row in rows
    ]


@router.post("", status_code=201)
async def create_collection(
    body: CollectionBody,
    user: dict = Depends(require_auth),
    db: asyncpg.Pool = Depends(get_db),
) -> dict:
    """Create a new collection."""
    row = await db.fetchrow(
        """
        INSERT INTO app.colecoes (user_id, nome, descricao)
        VALUES ($1, $2, $3)
        RETURNING id, nome, descricao, criado_em
        """,
        user["id"],
        body.nome,
        body.descricao,
    )

    return {
        "id": row["id"],
        "nome": row["nome"],
        "descricao": row["descricao"],
        "total": 0,
        "criado_em": row["criado_em"].isoformat() if row["criado_em"] else None,
    }


@router.get("/{collection_id}")
async def get_collection(
    collection_id: int,
    user: dict = Depends(require_auth),
    db: asyncpg.Pool = Depends(get_db),
) -> dict:
    """Get a collection with its acordaos."""
    col = await db.fetchrow(
        "SELECT id, nome, descricao, criado_em FROM app.colecoes WHERE id = $1 AND user_id = $2",
        collection_id,
        user["id"],
    )
    if not col:
        raise HTTPException(status_code=404, detail="Coleção não encontrada")

    acordaos = await db.fetch(
        """
        SELECT a.id, a.processo, a.tribunal, a.data_sessao,
               a.data_sessao_precisao, a.relator,
               a.sumario, ca.adicionado_em
        FROM app.colecao_acordaos ca
        JOIN acordaos a ON a.id = ca.acordao_id
        WHERE ca.colecao_id = $1
        ORDER BY ca.adicionado_em DESC
        """,
        collection_id,
    )

    return {
        "id": col["id"],
        "nome": col["nome"],
        "descricao": col["descricao"],
        "criado_em": col["criado_em"].isoformat() if col["criado_em"] else None,
        "acordaos": [
            {
                "id": row["id"],
                "processo": row["processo"],
                "tribunal": row["tribunal"],
                "data_sessao": str(row["data_sessao"]) if row["data_sessao"] else None,
                "data_sessao_precisao": row["data_sessao_precisao"] or "exact",
                "relator": row["relator"],
                "sumario": (row["sumario"] or "")[:200],
                "adicionado_em": row["adicionado_em"].isoformat() if row["adicionado_em"] else None,
            }
            for row in acordaos
        ],
    }


@router.put("/{collection_id}")
async def update_collection(
    collection_id: int,
    body: CollectionBody,
    user: dict = Depends(require_auth),
    db: asyncpg.Pool = Depends(get_db),
) -> dict:
    """Update collection name/description."""
    row = await db.fetchrow(
        """
        UPDATE app.colecoes SET nome = $1, descricao = $2
        WHERE id = $3 AND user_id = $4
        RETURNING id, nome, descricao
        """,
        body.nome,
        body.descricao,
        collection_id,
        user["id"],
    )
    if not row:
        raise HTTPException(status_code=404, detail="Coleção não encontrada")

    return {"id": row["id"], "nome": row["nome"], "descricao": row["descricao"]}


@router.delete("/{collection_id}", status_code=204)
async def delete_collection(
    collection_id: int,
    user: dict = Depends(require_auth),
    db: asyncpg.Pool = Depends(get_db),
) -> None:
    """Delete a collection and all its links."""
    await db.execute(
        "DELETE FROM app.colecoes WHERE id = $1 AND user_id = $2",
        collection_id,
        user["id"],
    )


@router.post("/{collection_id}/acordaos/{acordao_id}", status_code=201)
async def add_acordao(
    collection_id: int,
    acordao_id: int,
    user: dict = Depends(require_auth),
    db: asyncpg.Pool = Depends(get_db),
) -> dict:
    """Add an acordao to a collection."""
    # Verify ownership
    owner = await db.fetchval(
        "SELECT user_id FROM app.colecoes WHERE id = $1",
        collection_id,
    )
    if owner != user["id"]:
        raise HTTPException(status_code=404, detail="Coleção não encontrada")

    await db.execute(
        """
        INSERT INTO app.colecao_acordaos (colecao_id, acordao_id)
        VALUES ($1, $2)
        ON CONFLICT DO NOTHING
        """,
        collection_id,
        acordao_id,
    )

    return {"message": "Adicionado"}


@router.delete("/{collection_id}/acordaos/{acordao_id}", status_code=204)
async def remove_acordao(
    collection_id: int,
    acordao_id: int,
    user: dict = Depends(require_auth),
    db: asyncpg.Pool = Depends(get_db),
) -> None:
    """Remove an acordao from a collection."""
    owner = await db.fetchval(
        "SELECT user_id FROM app.colecoes WHERE id = $1",
        collection_id,
    )
    if owner != user["id"]:
        raise HTTPException(status_code=404, detail="Coleção não encontrada")

    await db.execute(
        "DELETE FROM app.colecao_acordaos WHERE colecao_id = $1 AND acordao_id = $2",
        collection_id,
        acordao_id,
    )
