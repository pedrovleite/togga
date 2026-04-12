import asyncpg
from fastapi import APIRouter, Depends, HTTPException

from dependencies import get_db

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


@router.get("")
async def list_tribunais(db: asyncpg.Pool = Depends(get_db)) -> list[dict]:
    """List all tribunais with acordao counts."""
    rows = await db.fetch(
        """
        SELECT tribunal, COUNT(*) AS total,
               MIN(data) AS primeiro_acordao,
               MAX(data) AS ultimo_acordao
        FROM acordaos
        GROUP BY tribunal
        ORDER BY total DESC
        """
    )

    return [
        {
            "codigo": row["tribunal"],
            "nome": TRIBUNAL_NOMES.get(row["tribunal"], row["tribunal"]),
            "total_acordaos": row["total"],
            "primeiro_acordao": row["primeiro_acordao"].isoformat() if row["primeiro_acordao"] else None,
            "ultimo_acordao": row["ultimo_acordao"].isoformat() if row["ultimo_acordao"] else None,
        }
        for row in rows
    ]


@router.get("/{codigo}")
async def get_tribunal(
    codigo: str,
    db: asyncpg.Pool = Depends(get_db),
) -> dict:
    """Get tribunal detail with top relatores and descritores."""
    codigo_upper = codigo.upper()

    if codigo_upper not in TRIBUNAL_NOMES:
        raise HTTPException(status_code=404, detail="Tribunal não encontrado")

    # Total count
    total = await db.fetchval(
        "SELECT COUNT(*) FROM acordaos WHERE tribunal = $1",
        codigo_upper,
    )

    if total == 0:
        raise HTTPException(status_code=404, detail="Tribunal sem acórdãos")

    # Top relatores
    relatores_rows = await db.fetch(
        """
        SELECT relator, COUNT(*) AS total
        FROM acordaos
        WHERE tribunal = $1 AND relator IS NOT NULL AND relator != ''
        GROUP BY relator
        ORDER BY total DESC
        LIMIT 20
        """,
        codigo_upper,
    )

    # Top descritores
    descritores_rows = await db.fetch(
        """
        SELECT d.nome, COUNT(*) AS total
        FROM acordao_descritores ad
        JOIN descritores d ON d.id = ad.descritor_id
        JOIN acordaos a ON a.id = ad.acordao_id
        WHERE a.tribunal = $1
        GROUP BY d.nome
        ORDER BY total DESC
        LIMIT 20
        """,
        codigo_upper,
    )

    return {
        "codigo": codigo_upper,
        "nome": TRIBUNAL_NOMES[codigo_upper],
        "total_acordaos": total,
        "top_relatores": [
            {"nome": r["relator"], "total": r["total"]}
            for r in relatores_rows
        ],
        "top_descritores": [
            {"nome": r["nome"], "total": r["total"]}
            for r in descritores_rows
        ],
    }
