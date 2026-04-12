from togga_crawler.spiders.base_spider import BaseDGSISpider


class STJSpider(BaseDGSISpider):
    """Spider for Supremo Tribunal de Justica (STJ)."""

    name = "stj"
    tribunal = "STJ"
    base_url = "https://www.dgsi.pt/jstj.nsf"
    view_id = "954f0ce6ad9dd8b980256b5f003fa814"
