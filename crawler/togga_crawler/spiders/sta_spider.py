from togga_crawler.spiders.base_spider import BaseDGSISpider


class STASpider(BaseDGSISpider):
    """Spider for Supremo Tribunal Administrativo (STA)."""

    name = "sta"
    tribunal = "STA"
    base_url = "https://www.dgsi.pt/jsta.nsf"
    view_id = "35fbbbf22e1bb1e680256f8e003ea931"
