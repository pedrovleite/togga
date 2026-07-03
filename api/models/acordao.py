from datetime import date as date_type
from typing import Literal

from pydantic import BaseModel

DataSessaoPrecisao = Literal["exact", "year_only"]


class AcordaoSummary(BaseModel):
    """Acordao summary returned in search results."""

    id: str
    processo: str
    tribunal: str
    data_sessao: date_type | None = None
    data_sessao_precisao: DataSessaoPrecisao = "exact"
    sumario: str | None = None
    relator: str | None = None
    area_tematica: str | None = None
    decisao_resumo: str | None = None
    descritores: list[str] = []
    meio_processual: str | None = None
    url_original: str | None = None
    highlights: dict[str, str] = {}
    # True quando o user pesquisou com aspas (phrase search nativa do
    # Meili) e o doc contém a frase exacta. Frontend destaca com badge
    # "frase exacta".
    phrase_match: bool = False


class AcordaoDetail(BaseModel):
    """Full acordao detail."""

    id: str
    processo: str
    tribunal: str
    tribunal_nome: str
    data_sessao: date_type | None = None
    data_sessao_precisao: DataSessaoPrecisao = "exact"
    relator: str | None = None
    votacao: str | None = None
    meio_processual: str | None = None
    decisao_resumo: str | None = None
    area_tematica: str | None = None
    seccao: str | None = None
    sumario: str | None = None
    texto_integral: str | None = None
    tem_texto_integral: bool = False
    # Distingue "DGSI nunca publicou texto integral" (TC, STA antigos)
    # de "ainda não temos" — frontend mostra mensagens diferentes.
    texto_integral_unavailable: bool = False
    descritores: list[str] = []
    legislacao_nacional: str | None = None
    jurisprudencia_nacional: str | None = None
    url_original: str | None = None


class SearchFacets(BaseModel):
    """Facet counts returned with search results."""

    tribunais: dict[str, int] = {}
    areas: dict[str, int] = {}


class SearchResponse(BaseModel):
    """Paginated search response."""

    total: int
    page: int
    per_page: int
    query: str
    facets: SearchFacets
    results: list[AcordaoSummary]
    # Quando user pesquisa uma phrase com aspas que devolve 0 hits
    # (frase exacta não existe), sugerimos a versão sem aspas para a
    # UI mostrar como botão "tentar sem aspas". Null quando não aplicável.
    suggestion_strip_quotes: str | None = None
