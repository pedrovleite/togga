"""Spider para acórdãos do Tribunal Constitucional via fonte oficial.

DGSI publica TC com lag e selectividade. A fonte primária é
tribunalconstitucional.pt — usa-se a BD em acordaosv22 para descobrir
URLs (paginação por ano via POST AJAX), depois pega-se a página
individual em tribunalconstitucional.pt/tc/acordaos/YYYYNNNN.html.

Pass 1 (este spider): metadata + texto integral, sem descritores.
Pass 2 (scripts/tc_backfill_descritores.py): reverse-index por descritor.
"""

import datetime as dt
import logging
import re
import urllib.parse

import scrapy

from parsers.tc_parser import parse_tc_acordao

logger = logging.getLogger(__name__)


class TCOfficialSpider(scrapy.Spider):
    name = "tc_official"
    tribunal = "TC"
    source = "tc_official"

    base_v22 = "https://acordaosv22.tribunalconstitucional.pt"
    base_tc = "https://www.tribunalconstitucional.pt"

    # Defaults conservadores; podem ser ajustados via -a.
    YEAR_MIN_DEFAULT = 1983
    # PAGE_MAX é o cap por ano. v22 devolve 10 acordaos por página.
    # Bumped 50→120 em 2026-05-17 após descobrir que anos recentes
    # têm 800+ acordaos (e.g. 2024=947). 120 pages × 10 = 1200/ano máx.
    PAGE_MAX = 120

    custom_settings = {
        # TC oficial é servidor distinto do DGSI (tribunalconstitucional.pt).
        # `concurrent=2` permite paralelizar dentro do mesmo host respeitando
        # robots.txt do TC; com `DOWNLOAD_DELAY=1.5` o throughput máximo
        # passa de ~40/min para ~80/min (na prática limitado por latência
        # do server). Testado em 2026-05-19 durante audit recovery (5,943
        # URLs) — sem 429s e sem aumento de error rate.
        "DOWNLOAD_DELAY": 1.5,
        "CONCURRENT_REQUESTS": 2,
        "CONCURRENT_REQUESTS_PER_DOMAIN": 2,
        "USER_AGENT": "togga-crawler/1.0 (+https://togga.pt)",
        "ROBOTSTXT_OBEY": True,
    }

    def __init__(
        self,
        year_min: str | None = None,
        year_max: str | None = None,
        limit: str | None = None,
        audit_urls_file: str | None = None,
        *args,
        **kwargs,
    ):
        super().__init__(*args, **kwargs)
        # year_max default = ano corrente; year_min default = 1983 (cobertura
        # completa). Override via `scrapy crawl tc_official -a year_min=2024`.
        current_year = dt.date.today().year
        self.year_min = int(year_min) if year_min else current_year
        self.year_max = int(year_max) if year_max else current_year
        # limit é por ano por segurança em smoke tests.
        self.limit_per_year = int(limit) if limit else None
        self._yielded_per_year: dict[int, int] = {}
        # Total esperado de páginas por ano, parseado a partir do
        # "Resultado da pesquisa: N registos" da página 1. Usado em
        # _maybe_next_page para não confiar no count de `.pager a`
        # (pager UI mostra só ~7 links com elipsis "1 2 3 ... N").
        self._expected_pages_per_year: dict[int, int] = {}
        # Audit mode: análogo ao base_spider.audit_urls_file. Lê URLs
        # canónicos do ficheiro e salta o grid v22 (que tem rate-limit
        # mais agressivo). Usado por `scripts.audit_coverage_tc`.
        self.audit_urls_file = audit_urls_file

    def start_requests(self):
        if self.audit_urls_file:
            try:
                with open(self.audit_urls_file) as f:
                    urls = [u.strip() for u in f if u.strip()]
            except OSError as e:
                logger.error("audit_urls_file %s: %s", self.audit_urls_file, e)
                return
            logger.info(
                "tc_official: audit mode — %d URLs queued from %s",
                len(urls), self.audit_urls_file,
            )
            for url in urls:
                yield scrapy.Request(url=url, callback=self.parse_acordao)
            return
        for year in range(self.year_max, self.year_min - 1, -1):
            yield self._grid_request(year=year, page=1)

    def _grid_request(self, year: int, page: int) -> scrapy.Request:
        # Form do `acordaosv22/PesquisaAcordao/ActualizaGridAcordaos`.
        # Os campos vazios são preservados intencionalmente (a webapp
        # ASP.NET espera todos os names, mesmo vazios).
        data = {
            "AnoAcordaoInicio": str(year),
            "AnoAcordaoFim": str(year),
            "NumAcordaoInicio": "",
            "NumAcordaoFim": "",
            "NumProcessoInicio": "",
            "NumProcessoFim": "",
            "AnoProcessoInicio": "",
            "AnoProcessoFim": "",
            "DataAcordaoInicio": "",
            "DataAcordaoFim": "",
            "Especie": "",
            "Page": str(page),
        }
        body = urllib.parse.urlencode(data)
        return scrapy.Request(
            url=f"{self.base_v22}/PesquisaAcordao/ActualizaGridAcordaos",
            method="POST",
            body=body,
            headers={
                "Content-Type": "application/x-www-form-urlencoded",
                "X-Requested-With": "XMLHttpRequest",
                "Accept": "text/html, */*; q=0.01",
                "Referer": f"{self.base_v22}/",
            },
            callback=self.parse_grid,
            meta={"year": year, "page": page},
            dont_filter=True,
        )

    def parse_grid(self, response):
        year = response.meta["year"]
        page = response.meta["page"]

        # Detect total count and pagination from response.
        total_match = re.search(
            r"Resultado da pesquisa:\s*([\d.\s]+)\s*registos",
            response.text,
            re.IGNORECASE,
        )
        if total_match and page == 1:
            total = int(total_match.group(1).replace(".", "").replace(" ", ""))
            # v22 devolve 10 acordaos/page. ceil para apanhar último page parcial.
            expected_pages = (total + 9) // 10
            self._expected_pages_per_year[year] = expected_pages
            logger.info(
                "TC %d: %d acórdãos esperados em ~%d páginas.",
                year, total, expected_pages,
            )

        # Each row has an <a> linking to tribunalconstitucional.pt/tc/acordaos/YYYYNNNN.html
        urls = response.css(
            'td a[href*="/tc/acordaos/"]::attr(href)'
        ).getall()
        if not urls and page == 1:
            logger.warning(
                "TC %d: grid não devolveu URLs (resposta inesperada).", year
            )
            return

        logger.info(
            "TC %d page %d: %d acórdãos descobertos.", year, page, len(urls)
        )

        for url in urls:
            if (self.limit_per_year is not None
                    and self._yielded_per_year.get(year, 0)
                    >= self.limit_per_year):
                return
            self._yielded_per_year[year] = (
                self._yielded_per_year.get(year, 0) + 1
            )
            yield scrapy.Request(
                url=url,
                callback=self.parse_acordao,
                meta={"year": year},
            )

        # Detect pagination: pager tem <a> com href que não é "#" só na
        # versão actual; usamos o número de páginas inferido por total/300.
        next_page = self._maybe_next_page(response, page)
        if next_page:
            yield self._grid_request(year=year, page=next_page)

    def _maybe_next_page(self, response, current_page: int):
        # Bug histórico: o pager v22 renderiza só ~7 links com elipsis
        # ("1 2 3 ... 95") para anos com muitos resultados. Contar
        # `.pager a` subestima o total de páginas e o spider parava
        # nas primeiras 70 acordaos por ano (real eram 800+).
        #
        # Fix: usar `expected_pages` parseado do "Resultado da pesquisa:
        # N registos" na página 1, capped em PAGE_MAX como safety.
        year = response.meta["year"]
        expected = self._expected_pages_per_year.get(year)
        if expected:
            if current_page < expected and current_page < self.PAGE_MAX:
                return current_page + 1
            return None

        # Fallback (defensivo): se algum ano não devolver o total
        # parseable, cair de volta ao pager-link counting + cap PAGE_MAX.
        pager_links = response.css(".pager a").getall()
        if not pager_links:
            return None
        total_pages = len(pager_links)
        if current_page < total_pages and current_page < self.PAGE_MAX:
            return current_page + 1
        return None

    def parse_acordao(self, response):
        item = parse_tc_acordao(response.body, response.url)
        if item is None:
            return
        yield item
