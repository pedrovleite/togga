from datetime import date as date_type

from pydantic import BaseModel


class AcordaoSummary(BaseModel):
    """Acordao summary returned in search results."""

    id: str
    processo: str
    tribunal: str
    data: date_type | None = None
    sumario: str
    relator: str
    area: str
    highlights: dict[str, str] = {}


class AcordaoDetail(BaseModel):
    """Full acordao detail."""

    id: str
    processo: str
    tribunal: str
    tribunal_nome: str
    data: date_type | None = None
    sumario: str
    texto_integral: str | None = None
    tem_texto_integral: bool = False
    relator: str
    area: str
    seccao: str | None = None
    votacao: str | None = None
    url_original: str | None = None
    descritores: list[dict] = []
    legislacao_citada: list[dict] = []


class SearchFacets(BaseModel):
    """Facet counts returned with search results."""

    tribunais: dict[str, int] = {}
    areas: dict[str, int] = {}
    anos: dict[str, int] = {}


class SearchResponse(BaseModel):
    """Paginated search response."""

    total: int
    page: int
    per_page: int
    query: str
    facets: SearchFacets
    results: list[AcordaoSummary]
