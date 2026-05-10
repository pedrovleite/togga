import logging
import re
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
        "DOWNLOAD_DELAY": 2.0,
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
        url = f"{self.base_url}?OpenDatabase&Start=1"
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
            full_url = self._with_expand_section(full_url)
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

        # Look for "Next" pagination link
        # DGSI uses ?OpenDatabase&Start=N for pagination
        next_links = response.xpath(
            '//a[contains(@href, "Start=")]/@href'
        ).getall()

        if next_links:
            import re as _re
            current_start = 1
            start_match = _re.search(r'Start=(\d+)', response.url)
            if start_match:
                current_start = int(start_match.group(1))

            # Find the smallest Start value greater than current (true next page)
            best_start = None
            best_href = None
            for href in next_links:
                m = _re.search(r'Start=(\d+)', href)
                if m:
                    start_val = int(m.group(1))
                    if start_val > current_start and (best_start is None or start_val < best_start):
                        best_start = start_val
                        best_href = href

            if best_href:
                next_url = urljoin(response.url, best_href)
                yield scrapy.Request(
                    next_url, callback=self.parse_index, dont_filter=True
                )

    @staticmethod
    def _with_expand_section(url: str) -> str:
        """Append ExpandSection=1 to a DGSI URL if not already present.

        DGSI runs on Lotus Notes Domino, which collapses the "Texto
        Integral" section by default. The bare ?OpenDocument response
        only contains a label and a sentinel ("S"); the actual text is
        inlined when the request includes ExpandSection=1.
        """
        if "ExpandSection" in url:
            return url
        sep = "&" if "?" in url else "?"
        return f"{url}{sep}ExpandSection=1"

    @staticmethod
    def _strip_expand_section(url: str) -> str:
        """Inverse of _with_expand_section — for the canonical form
        stored in url_original (so the UNIQUE constraint matches old
        rows and "Ver original na DGSI" shows a clean URL).
        """
        out = re.sub(r"[?&]ExpandSection=\d+", "", url)
        out = re.sub(r"\?&", "?", out)
        return out.rstrip("?&")

    def parse_acordao(self, response):
        """Parse a single acordao page and yield an AcordaoItem."""
        from togga_crawler.items import AcordaoItem

        data = parse_acordao(response.body, self.tribunal)
        if not data:
            logger.warning("Failed to parse acordao at %s", response.url)
            return

        data["url_original"] = self._strip_expand_section(response.url)

        item = AcordaoItem()
        for key, value in data.items():
            if key in item.fields:
                item[key] = value

        yield item
