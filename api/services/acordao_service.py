import asyncpg

from models.acordao import AcordaoDetail, AcordaoSummary
from constants import TRIBUNAL_NOMES


async def get_acordao(db: asyncpg.Pool, acordao_id: int) -> AcordaoDetail | None:
    """Fetch a full acordao by ID, including descritores."""
    async with db.acquire() as conn:
        row = await conn.fetchrow(
            """
            SELECT id, processo, tribunal, data_sessao, sumario, texto_integral,
                   relator, area_tematica, seccao, votacao, meio_processual,
                   decisao_resumo, url_original, legislacao_nacional,
                   jurisprudencia_nacional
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
            SELECT d.nome
            FROM acordao_descritores ad
            JOIN descritores d ON d.id = ad.descritor_id
            WHERE ad.acordao_id = $1
            ORDER BY d.nome
            """,
            acordao_id,
        )

    tribunal_code = row["tribunal"]

    return AcordaoDetail(
        id=str(row["id"]),
        processo=row["processo"],
        tribunal=tribunal_code,
        tribunal_nome=TRIBUNAL_NOMES.get(tribunal_code, tribunal_code),
        data_sessao=row["data_sessao"],
        sumario=row["sumario"],
        texto_integral=row["texto_integral"],
        tem_texto_integral=bool(row["texto_integral"]),
        relator=row["relator"],
        area_tematica=row["area_tematica"],
        seccao=row["seccao"],
        votacao=row["votacao"],
        meio_processual=row["meio_processual"],
        decisao_resumo=row["decisao_resumo"],
        url_original=row["url_original"],
        legislacao_nacional=row["legislacao_nacional"],
        jurisprudencia_nacional=row["jurisprudencia_nacional"],
        descritores=[r["nome"] for r in descritores_rows],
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
            SELECT id, processo, tribunal, data_sessao, sumario, relator,
                   area_tematica, decisao_resumo, url_original
            FROM acordaos
            WHERE tribunal = $1
            ORDER BY data_sessao DESC NULLS LAST
            LIMIT $2
            """,
            tribunal.upper(),
            limit,
        )
    else:
        rows = await db.fetch(
            """
            SELECT id, processo, tribunal, data_sessao, sumario, relator,
                   area_tematica, decisao_resumo, url_original
            FROM acordaos
            ORDER BY data_sessao DESC NULLS LAST
            LIMIT $1
            """,
            limit,
        )

    return [
        AcordaoSummary(
            id=str(row["id"]),
            processo=row["processo"],
            tribunal=row["tribunal"],
            data_sessao=row["data_sessao"],
            sumario=row["sumario"] or "",
            relator=row["relator"] or "",
            area_tematica=row["area_tematica"],
            decisao_resumo=row["decisao_resumo"],
            url_original=row["url_original"],
            highlights={},
        )
        for row in rows
    ]
