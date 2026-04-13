import asyncpg
from fastapi import APIRouter, Depends, HTTPException

from constants import TRIBUNAL_NOMES
from dependencies import get_db
from models.acordao import AcordaoDetail
from services.acordao_service import get_acordao, get_citacoes_cruzadas

router = APIRouter()


@router.get("/{acordao_id}", response_model=AcordaoDetail)
async def get_acordao_detail(
    acordao_id: int,
    db: asyncpg.Pool = Depends(get_db),
) -> AcordaoDetail:
    """Return full acordao with descritores and legislacao_citada."""
    acordao = await get_acordao(db, acordao_id)

    if acordao is None:
        raise HTTPException(status_code=404, detail="Acórdão não encontrado")

    return acordao


@router.get("/{acordao_id}/citacoes")
async def get_citacoes(
    acordao_id: int,
    db: asyncpg.Pool = Depends(get_db),
) -> list[dict]:
    """Return acordaos cited in this acordao's text."""
    return await get_citacoes_cruzadas(db, acordao_id)
