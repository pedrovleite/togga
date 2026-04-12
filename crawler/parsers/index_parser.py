import logging
from typing import List

from bs4 import BeautifulSoup

from parsers.encoding_utils import decode_response

logger = logging.getLogger(__name__)


def parse_index_page(response) -> List[str]:
    """Extract acordao document links from a DGSI index page.

    DGSI index pages display a table of results. Each row contains a link
    to an individual acordao page. Links typically point to URLs like:
        /jstj.nsf/<view_id>/<doc_id>?OpenDocument

    Args:
        response: Scrapy response object.

    Returns:
        List of relative href strings for acordao detail pages.
    """
    # Try using Scrapy selectors first (faster, no extra decoding needed)
    links = []

    # DGSI uses table-based layouts; acordao links contain "OpenDocument"
    hrefs = response.xpath('//a[contains(@href, "OpenDocument")]/@href').getall()

    if hrefs:
        links = hrefs
    else:
        # Fallback: parse with BeautifulSoup if Scrapy selectors fail
        # (e.g. badly formed HTML)
        html = decode_response(response.body)
        soup = BeautifulSoup(html, "lxml")

        for a_tag in soup.find_all("a", href=True):
            href = a_tag["href"]
            if "OpenDocument" in href:
                links.append(href)

    logger.info("Found %d acordao links on index page.", len(links))
    return links
