from togga_crawler.spiders.base_spider import BaseDGSISpider


class TCASSpider(BaseDGSISpider):
    """Spider for Tribunal Central Administrativo Sul (TCAS)."""

    name = "tcas"
    tribunal = "TCAS"
    base_url = "https://www.dgsi.pt/jtca.nsf"
    view_id = "170589492546a7fb802575c3004c6d7d"
