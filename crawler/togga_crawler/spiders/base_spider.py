import logging
from urllib.parse import urljoin

import scrapy

from parsers.acordao_parser import parse_acordao
from parsers.index_parser import parse_index_page

logger = logging.getLogger(__name__)


class BaseDGSISpider(scrapy.Spider):
    """Base spider for scraping acordaos from DGSI.pt courts.

    Subclasses must define:
        name: str           - spider name
        tribunal: str       - tribunal code (e.g. "STJ")
        base_url: str       - base DGSI URL (e.g. "https://www.dgsi.pt/jstj.nsf")
        view_id: str        - DGSI view identifier for the index listing
    """

    tribunal: str = ""
    base_url: str = ""
    view_id: str = ""

    custom_settings = {
        "DOWNLOAD_DELAY": 1.0,
        "CONCURRENT_REQUESTS": 1,
        "RANDOMIZE_DOWNLOAD_DELAY": True,
    }

    def __init__(self, *args, limit=None, mode=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.limit = int(limit) if limit else None
        self.mode = mode  # "update" = only first index page
        self._count = 0

    def start_requests(self):
        """Begin crawling from the main index page."""
        url = f"{self.base_url}/{self.view_id}?SearchOrder=4&SearchMax=0&SearchCount=40"
        yield scrapy.Request(url, callback=self.parse_index, dont_filter=True)

    def parse_index(self, response):
        """Parse the index page: extract acordao links and follow pagination."""
        links = parse_index_page(response)

        for href in links:
            if self.limit and self._count >= self.limit:
                logger.info(
                    "Reached limit of %d acordaos. Stopping.", self.limit
                )
                return

            full_url = urljoin(self.base_url + "/", href)
            self._count += 1
            yield scrapy.Request(
                full_url, callback=self.parse_acordao, dont_filter=False
            )

        # Follow pagination unless in update mode
        if self.mode == "update":
            logger.info("Update mode: skipping pagination.")
            return

        if self.limit and self._count >= self.limit:
            return

        # Look for "Seguinte" (next page) link
        next_links = response.xpath(
            '//a[contains(text(), "Seguinte")]/@href'
        ).getall()
        if not next_links:
            # Also try Portuguese variations
            next_links = response.xpath(
                '//a[contains(text(), "seguinte")]/@href'
            ).getall()

        for next_href in next_links[:1]:
            next_url = urljoin(response.url, next_href)
            yield scrapy.Request(
                next_url, callback=self.parse_index, dont_filter=True
            )

    def parse_acordao(self, response):
        """Parse a single acordao page and yield an AcordaoItem."""
        from togga_crawler.items import AcordaoItem

        data = parse_acordao(response.body, self.tribunal)
        if not data:
            logger.warning("Failed to parse acordao at %s", response.url)
            return

        data["url_original"] = response.url

        item = AcordaoItem()
        for key, value in data.items():
            if key in item.fields:
                item[key] = value

        yield item
