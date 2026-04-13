from togga_crawler.spiders.base_spider import BaseDGSISpider


class TRCSpider(BaseDGSISpider):
    """Spider for Tribunal da Relação de Coimbra (TRC)."""

    name = "trc"
    tribunal = "TRC"
    base_url = "https://www.dgsi.pt/jtrc.nsf"
    view_id = "8fe0e606d8f56b22802576c0005637dc"
