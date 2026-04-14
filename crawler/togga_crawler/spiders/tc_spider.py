from togga_crawler.spiders.base_spider import BaseDGSISpider


class TCSpider(BaseDGSISpider):
    """Spider for Tribunal Constitucional (TC)."""

    name = "tc"
    tribunal = "TC"
    base_url = "https://www.dgsi.pt/atco1.nsf"
    view_id = "904714e45043f49b802565fa004a5fd7"
