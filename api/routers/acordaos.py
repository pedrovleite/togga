import asyncpg
from fastapi import APIRouter, Depends, HTTPException

from dependencies import get_db
from models.acordao import AcordaoDetail
from services.acordao_service import get_acordao

router = APIRouter()

TRIBUNAL_NOMES: dict[str, str] = {
    "STJ": "Supremo Tribunal de Justiça",
    "TRL": "Tribunal da Relação de Lisboa",
    "TRP": "Tribunal da Relação do Porto",
    "TRC": "Tribunal da Relação de Coimbra",
    "TRE": "Tribunal da Relação de Évora",
    "TRG": "Tribunal da Relação de Guimarães",
    "STA": "Supremo Tribunal Administrativo",
    "TCAN": "Tribunal Central Administrativo Norte",
    "TCAS": "Tribunal Central Administrativo Sul",
    "TC": "Tribunal Constitucional",
    "TEDH": "Tribunal Europeu dos Direitos Humanos",
    "TJUE": "Tribunal de Justiça da União Europeia",
    "TCO": "Tribunal de Contas",
    "TCA": "Tribunal de Conflitos",
}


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
