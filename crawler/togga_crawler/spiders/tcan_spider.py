from togga_crawler.spiders.base_spider import BaseDGSISpider


class TCANSpider(BaseDGSISpider):
    """Spider for Tribunal Central Administrativo Norte (TCAN)."""

    name = "tcan"
    tribunal = "TCAN"
    base_url = "https://www.dgsi.pt/jtcn.nsf"
    view_id = "89d1c0288c2dd49c802575c8003279c7"
