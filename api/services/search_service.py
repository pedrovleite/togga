import hashlib
from datetime import date, datetime, timezone

import redis.asyncio as aioredis
from meilisearch import Client as MeiliClient

from models.acordao import AcordaoSummary, SearchFacets, SearchResponse


def _date_to_epoch(d: date) -> int:
    """Convert a date to Unix epoch seconds at 00:00 UTC.

    Meili armazena `data_sessao` como integer epoch (ver
    `crawler/scripts/index_meilisearch.py::_date_to_timestamp`). Logo
    filtros em `data_sessao` têm de ser numéricos, não strings ISO —
    senão Meili devolve `invalid float literal`.
    """
    return int(datetime(d.year, d.month, d.day, tzinfo=timezone.utc).timestamp())

MEILI_INDEX = "acordaos"
CACHE_TTL = 300  # 5 minutes
CACHE_VERSION = "v3"  # bump para invalidar cache antiga após pesquisa directa (#206)

# Pesquisa simples (feedback Mariana, 2026-07-03): só há ordenação por
# data. Valores legados/desconhecidos (e.g. sort=relevance em bookmarks
# antigos) caem para mais-recentes via SORT_MAP.get(...) or default.
SORT_MAP = {
    "date": ["data_sessao:desc"],
    "date_asc": ["data_sessao:asc"],
}
DEFAULT_SORT = "date"


def _build_search_params(
    filter_str: str | None,
    sort_params: list[str] | None,
    *,
    limit: int,
    offset: int = 0,
) -> dict:
    """Construct Meili search params."""
    params: dict = {
        "offset": offset,
        "limit": limit,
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
        # Pesquisa directa (#206): todas as palavras da query têm de
        # aparecer no doc. "last" deixava o Meili descartar termos.
        "matchingStrategy": "all",
    }
    if filter_str:
        params["filter"] = filter_str
    if sort_params:
        params["sort"] = sort_params
    return params


def _user_wrote_phrase(q: str) -> bool:
    """User já meteu aspas a envolver toda a query? Aí Meili nativamente
    faz phrase search; nós não devemos adicionar mais aspas (geraria
    `""..."` mal-formada) nem fazer fusion (duplica esforço e marca
    phrase_match incorrecto)."""
    s = q.strip()
    # `""` (degenerate) não é phrase legítima.
    if len(s) < 3 or not s.startswith('"') or not s.endswith('"'):
        return False
    # Garante 1 par único (não `"foo" "bar"` que tem 4 aspas).
    return s.count('"') == 2


def _hit_to_summary(hit: dict, *, phrase_match: bool = False) -> AcordaoSummary:
    """Map Meili hit → AcordaoSummary com highlights extraídos."""
    formatted = hit.get("_formatted", {})
    highlights: dict[str, str] = {}
    if formatted.get("sumario"):
        highlights["sumario"] = formatted["sumario"]
    if formatted.get("texto_integral"):
        highlights["texto_integral"] = formatted["texto_integral"]
    return AcordaoSummary(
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
        phrase_match=phrase_match,
    )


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
    sort: str = DEFAULT_SORT,
    redis_client: aioredis.Redis | None = None,
) -> SearchResponse:
    """Search acordaos in Meilisearch with filters, facets, and highlights.

    Pesquisa directa (#206): single-pass com matchingStrategy=all — todos
    os termos da query têm de aparecer no doc. Aspas a envolver a query
    fazem phrase search nativa do Meili (hits marcados phrase_match=True).
    Ordenação é sempre por data (desc por omissão); não há relevance.
    """
    cache_key = None
    if redis_client:
        key_data = (
            f"{CACHE_VERSION}|{q}|{tribunal}|{area_tematica}|{relator}|"
            f"{meio_processual}|{data_de}|{data_ate}|{page}|{per_page}|{sort}"
        )
        cache_key = f"search:{hashlib.md5(key_data.encode()).hexdigest()}"
        try:
            cached = await redis_client.get(cache_key)
            if cached:
                return SearchResponse.model_validate_json(cached)
        except Exception:
            pass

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
        filters.append(f"data_sessao >= {_date_to_epoch(data_de)}")
    if data_ate:
        filters.append(f"data_sessao <= {_date_to_epoch(data_ate)}")
    filter_str = " AND ".join(filters) if filters else None

    sort_params = SORT_MAP.get(sort) or SORT_MAP[DEFAULT_SORT]
    index = meili.index(MEILI_INDEX)

    # Quando user escreve aspas, Meili faz phrase nativa — todos os
    # hits têm a frase exacta por construção, logo todos são
    # phrase_match=True. Sem aspas, é matching all-words normal e
    # phrase_match=False.
    is_user_phrase = _user_wrote_phrase(q)
    offset = (page - 1) * per_page
    params = _build_search_params(
        filter_str, sort_params, limit=per_page, offset=offset,
    )
    result = index.search(q, params)
    results = [
        _hit_to_summary(h, phrase_match=is_user_phrase)
        for h in result.get("hits", [])
    ]
    facet_distribution = result.get("facetDistribution", {})
    total = result.get("estimatedTotalHits", 0)

    facets = SearchFacets(
        tribunais=facet_distribution.get("tribunal", {}),
        areas=facet_distribution.get("area_tematica", {}),
    )

    # Sugestão "tentar sem aspas" só faz sentido quando user pôs aspas
    # explicitamente AND a phrase não devolveu hits — caso típico:
    # phrase exacta não existe no corpus, sugerir bag.
    suggestion_strip_quotes: str | None = None
    if total == 0 and _user_wrote_phrase(q):
        suggestion_strip_quotes = q.strip().strip('"').strip()

    response = SearchResponse(
        total=total,
        page=page,
        per_page=per_page,
        query=q,
        facets=facets,
        results=results,
        suggestion_strip_quotes=suggestion_strip_quotes,
    )

    if redis_client and cache_key:
        try:
            await redis_client.set(cache_key, response.model_dump_json(), ex=CACHE_TTL)
        except Exception:
            pass

    return response
