from togga_crawler.spiders.base_spider import BaseDGSISpider


class TRPSpider(BaseDGSISpider):
    """Spider for Tribunal da Relação do Porto (TRP)."""

    name = "trp"
    tribunal = "TRP"
    base_url = "https://www.dgsi.pt/jtrp.nsf"
    view_id = "56a6e7121657f91e80257cda00381fdf"
