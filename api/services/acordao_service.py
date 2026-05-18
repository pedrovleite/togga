import re

import asyncpg

from models.acordao import AcordaoDetail, AcordaoSummary
from constants import TRIBUNAL_NOMES

PROCESSO_REF_PATTERN = re.compile(r'(\d+/\d+\.\d[A-Z0-9]+(?:\.[A-Z0-9]+)*)')


async def get_acordao(db: asyncpg.Pool, acordao_id: int) -> AcordaoDetail | None:
    """Fetch a full acordao by ID, including descritores."""
    async with db.acquire() as conn:
        row = await conn.fetchrow(
            """
            SELECT id, processo, tribunal, data_sessao, data_sessao_precisao,
                   sumario, texto_integral,
                   relator, area_tematica, seccao, votacao, meio_processual,
                   decisao_resumo, url_original, legislacao_nacional,
                   jurisprudencia_nacional, texto_integral_unavailable
            FROM acordaos
            WHERE id = $1 AND removed_at IS NULL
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
        data_sessao_precisao=row["data_sessao_precisao"] or "exact",
        sumario=row["sumario"],
        texto_integral=row["texto_integral"],
        tem_texto_integral=bool(row["texto_integral"]),
        texto_integral_unavailable=bool(row["texto_integral_unavailable"]),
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
            SELECT id, processo, tribunal, data_sessao, data_sessao_precisao,
                   sumario, relator,
                   area_tematica, decisao_resumo, url_original
            FROM acordaos
            WHERE tribunal = $1 AND removed_at IS NULL
            ORDER BY data_sessao DESC NULLS LAST
            LIMIT $2
            """,
            tribunal.upper(),
            limit,
        )
    else:
        rows = await db.fetch(
            """
            SELECT id, processo, tribunal, data_sessao, data_sessao_precisao,
                   sumario, relator,
                   area_tematica, decisao_resumo, url_original
            FROM acordaos
            WHERE removed_at IS NULL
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
            data_sessao_precisao=row["data_sessao_precisao"] or "exact",
            sumario=row["sumario"] or "",
            relator=row["relator"] or "",
            area_tematica=row["area_tematica"],
            decisao_resumo=row["decisao_resumo"],
            url_original=row["url_original"],
            highlights={},
        )
        for row in rows
    ]


async def get_citacoes_cruzadas(
    db: asyncpg.Pool,
    acordao_id: int,
) -> list[dict]:
    """Find acordaos cited in this acordao's text, and acordaos that cite this one."""
    # Get the current acordao's processo and text
    row = await db.fetchrow(
        "SELECT processo, texto_integral, sumario FROM acordaos WHERE id = $1",
        acordao_id,
    )
    if not row:
        return []

    processo_atual = row["processo"]
    texto = (row["texto_integral"] or "") + "\n" + (row["sumario"] or "")

    # Extract processo references from text
    refs = set(PROCESSO_REF_PATTERN.findall(texto))
    refs.discard(processo_atual)  # Remove self-reference

    if not refs:
        return []

    # Find matching acordaos in the DB
    rows = await db.fetch(
        """
        SELECT id, processo, tribunal, data_sessao, data_sessao_precisao, relator
        FROM acordaos
        WHERE processo = ANY($1::text[]) AND removed_at IS NULL
        ORDER BY data_sessao DESC NULLS LAST
        LIMIT 20
        """,
        list(refs),
    )

    return [
        {
            "id": r["id"],
            "processo": r["processo"],
            "tribunal": r["tribunal"],
            "data_sessao": str(r["data_sessao"]) if r["data_sessao"] else None,
            "data_sessao_precisao": r["data_sessao_precisao"] or "exact",
            "relator": r["relator"],
        }
        for r in rows
    ]
