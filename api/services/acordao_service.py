import asyncpg

from models.acordao import AcordaoDetail, AcordaoSummary
from routers.acordaos import TRIBUNAL_NOMES


async def get_acordao(db: asyncpg.Pool, acordao_id: int) -> AcordaoDetail | None:
    """Fetch a full acordao by ID, including descritores and legislacao_citada."""
    async with db.acquire() as conn:
        row = await conn.fetchrow(
            """
            SELECT id, processo, tribunal, data, sumario, texto_integral,
                   relator, area, seccao, votacao, url_original
            FROM acordaos
            WHERE id = $1
            """,
            acordao_id,
        )

        if row is None:
            return None

        # Fetch descritores
        descritores_rows = await conn.fetch(
            """
            SELECT d.id, d.nome
            FROM acordao_descritores ad
            JOIN descritores d ON d.id = ad.descritor_id
            WHERE ad.acordao_id = $1
            ORDER BY d.nome
            """,
            acordao_id,
        )

        # Fetch legislacao citada
        legislacao_rows = await conn.fetch(
            """
            SELECT l.id, l.referencia
            FROM acordao_legislacao al
            JOIN legislacao l ON l.id = al.legislacao_id
            WHERE al.acordao_id = $1
            ORDER BY l.referencia
            """,
            acordao_id,
        )

    tribunal_code = row["tribunal"]

    return AcordaoDetail(
        id=str(row["id"]),
        processo=row["processo"],
        tribunal=tribunal_code,
        tribunal_nome=TRIBUNAL_NOMES.get(tribunal_code, tribunal_code),
        data=row["data"],
        sumario=row["sumario"] or "",
        texto_integral=row["texto_integral"],
        tem_texto_integral=row["texto_integral"] is not None
        and len(row["texto_integral"]) > 0,
        relator=row["relator"] or "",
        area=row["area"] or "",
        seccao=row["seccao"],
        votacao=row["votacao"],
        url_original=row["url_original"],
        descritores=[
            {"id": r["id"], "nome": r["nome"]} for r in descritores_rows
        ],
        legislacao_citada=[
            {"id": r["id"], "referencia": r["referencia"]}
            for r in legislacao_rows
        ],
    )


async def get_acordaos_recentes(
    db: asyncpg.Pool,
    tribunal: str | None = None,
    limit: int = 20,
) -> list[AcordaoSummary]:
    """Fetch the most recent acordaos, optionally filtered by tribunal."""
    if tribunal:
        rows = await db.fetch(
            """
            SELECT id, processo, tribunal, data, sumario, relator, area
            FROM acordaos
            WHERE tribunal = $1
            ORDER BY data DESC
            LIMIT $2
            """,
            tribunal.upper(),
            limit,
        )
    else:
        rows = await db.fetch(
            """
            SELECT id, processo, tribunal, data, sumario, relator, area
            FROM acordaos
            ORDER BY data DESC
            LIMIT $1
            """,
            limit,
        )

    return [
        AcordaoSummary(
            id=str(row["id"]),
            processo=row["processo"],
            tribunal=row["tribunal"],
            data=row["data"],
            sumario=row["sumario"] or "",
            relator=row["relator"] or "",
            area=row["area"] or "",
            highlights={},
        )
        for row in rows
    ]
