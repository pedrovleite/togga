from togga_crawler.spiders.base_spider import BaseDGSISpider


class TConSpider(BaseDGSISpider):
    """Spider for Tribunal dos Conflitos (TCon)."""

    name = "tcon"
    tribunal = "TCON"
    base_url = "https://www.dgsi.pt/jcon.nsf"
    view_id = "35fbbbf22e1bb1e680256f8e003ea931"
