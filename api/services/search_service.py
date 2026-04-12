from datetime import date

from meilisearch import Client as MeiliClient

from models.acordao import AcordaoSummary, SearchFacets, SearchResponse

MEILI_INDEX = "acordaos"

SORT_MAP = {
    "relevance": None,
    "data_desc": ["data:desc"],
    "data_asc": ["data:asc"],
}


async def search_acordaos(
    meili: MeiliClient,
    q: str,
    tribunal: list[str] | None = None,
    area: str | None = None,
    relator: str | None = None,
    data_de: date | None = None,
    data_ate: date | None = None,
    page: int = 1,
    per_page: int = 20,
    sort: str = "relevance",
) -> SearchResponse:
    """Search acordaos in Meilisearch with filters, facets, and highlights."""

    # Build filter expressions
    filters: list[str] = []

    if tribunal:
        tribunal_filter = " OR ".join(f'tribunal = "{t}"' for t in tribunal)
        filters.append(f"({tribunal_filter})")

    if area:
        filters.append(f'area = "{area}"')

    if relator:
        filters.append(f'relator = "{relator}"')

    if data_de:
        filters.append(f"data_timestamp >= {int(data_de.strftime('%Y%m%d'))}")

    if data_ate:
        filters.append(f"data_timestamp <= {int(data_ate.strftime('%Y%m%d'))}")

    filter_str = " AND ".join(filters) if filters else None

    # Sort
    sort_params = SORT_MAP.get(sort)

    # Pagination (Meilisearch uses offset/limit)
    offset = (page - 1) * per_page

    search_params: dict = {
        "offset": offset,
        "limit": per_page,
        "attributesToHighlight": ["sumario", "texto_integral"],
        "highlightPreTag": "<mark>",
        "highlightPostTag": "</mark>",
        "facets": ["tribunal", "area", "ano"],
        "attributesToRetrieve": [
            "id", "processo", "tribunal", "data", "sumario",
            "relator", "area",
        ],
    }

    if filter_str:
        search_params["filter"] = filter_str

    if sort_params:
        search_params["sort"] = sort_params

    index = meili.index(MEILI_INDEX)
    result = index.search(q, search_params)

    # Parse results
    results: list[AcordaoSummary] = []
    for hit in result.get("hits", []):
        formatted = hit.get("_formatted", {})
        highlights: dict[str, str] = {}

        if formatted.get("sumario"):
            highlights["sumario"] = formatted["sumario"]
        if formatted.get("texto_integral"):
            highlights["texto_integral"] = formatted["texto_integral"]

        results.append(
            AcordaoSummary(
                id=str(hit["id"]),
                processo=hit.get("processo", ""),
                tribunal=hit.get("tribunal", ""),
                data=hit.get("data"),
                sumario=hit.get("sumario", ""),
                relator=hit.get("relator", ""),
                area=hit.get("area", ""),
                highlights=highlights,
            )
        )

    # Parse facets
    facet_distribution = result.get("facetDistribution", {})
    facets = SearchFacets(
        tribunais=facet_distribution.get("tribunal", {}),
        areas=facet_distribution.get("area", {}),
        anos=facet_distribution.get("ano", {}),
    )

    total = result.get("estimatedTotalHits", 0)

    return SearchResponse(
        total=total,
        page=page,
        per_page=per_page,
        query=q,
        facets=facets,
        results=results,
    )
