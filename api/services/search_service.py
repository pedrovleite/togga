import hashlib
import json as json_mod
from datetime import date

import redis.asyncio as aioredis
from meilisearch import Client as MeiliClient

from models.acordao import AcordaoSummary, SearchFacets, SearchResponse

MEILI_INDEX = "acordaos"
CACHE_TTL = 300  # 5 minutes

SORT_MAP = {
    "relevance": None,
    "date": ["data_sessao:desc"],
    "date_asc": ["data_sessao:asc"],
}


async def search_acordaos(
    meili: MeiliClient,
    q: str,
    tribunal: list[str] | None = None,
    area_tematica: str | None = None,
    relator: str | None = None,
    meio_processual: str | None = None,
    data_de: date | None = None,
    data_ate: date | None = None,
    page: int = 1,
    per_page: int = 20,
    sort: str = "relevance",
    match: str = "any",
    redis_client: aioredis.Redis | None = None,
) -> SearchResponse:
    """Search acordaos in Meilisearch with filters, facets, and highlights."""

    # Check cache
    cache_key = None
    if redis_client:
        key_data = f"{q}|{tribunal}|{area_tematica}|{relator}|{meio_processual}|{data_de}|{data_ate}|{page}|{per_page}|{sort}|{match}"
        cache_key = f"search:{hashlib.md5(key_data.encode()).hexdigest()}"
        try:
            cached = await redis_client.get(cache_key)
            if cached:
                return SearchResponse.model_validate_json(cached)
        except Exception:
            pass

    # Build filter expressions
    filters: list[str] = []

    if tribunal:
        tribunal_filter = " OR ".join(f'tribunal = "{t}"' for t in tribunal)
        filters.append(f"({tribunal_filter})")

    if area_tematica:
        filters.append(f'area_tematica = "{area_tematica}"')

    if relator:
        filters.append(f'relator = "{relator}"')

    if meio_processual:
        filters.append(f'meio_processual = "{meio_processual}"')

    if data_de:
        filters.append(f'data_sessao >= "{data_de.isoformat()}"')

    if data_ate:
        filters.append(f'data_sessao <= "{data_ate.isoformat()}"')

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
        "attributesToCrop": ["texto_integral"],
        "cropLength": 200,
        "facets": ["tribunal", "area_tematica"],
        "attributesToRetrieve": [
            "id", "processo", "tribunal", "data_sessao", "data_sessao_str",
            "data_sessao_precisao",
            "sumario", "relator", "area_tematica", "decisao_resumo",
            "descritores", "meio_processual", "url_original",
        ],
    }

    # Matching strategy: "any" = OR (default), "all" = AND (intersection)
    search_params["matchingStrategy"] = "all" if match == "all" else "last"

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
                data_sessao=hit.get("data_sessao_str") or hit.get("data_sessao"),
                data_sessao_precisao=hit.get("data_sessao_precisao") or "exact",
                sumario=hit.get("sumario", ""),
                relator=hit.get("relator", ""),
                area_tematica=hit.get("area_tematica"),
                decisao_resumo=hit.get("decisao_resumo"),
                descritores=hit.get("descritores") or [],
                meio_processual=hit.get("meio_processual"),
                url_original=hit.get("url_original"),
                highlights=highlights,
            )
        )

    # Parse facets
    facet_distribution = result.get("facetDistribution", {})
    facets = SearchFacets(
        tribunais=facet_distribution.get("tribunal", {}),
        areas=facet_distribution.get("area_tematica", {}),
    )

    total = result.get("estimatedTotalHits", 0)

    response = SearchResponse(
        total=total,
        page=page,
        per_page=per_page,
        query=q,
        facets=facets,
        results=results,
    )

    # Write to cache
    if redis_client and cache_key:
        try:
            await redis_client.set(cache_key, response.model_dump_json(), ex=CACHE_TTL)
        except Exception:
            pass

    return response
