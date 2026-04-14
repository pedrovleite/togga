from togga_crawler.spiders.base_spider import BaseDGSISpider


class TRLSpider(BaseDGSISpider):
    """Spider for Tribunal da Relação de Lisboa (TRL)."""

    name = "trl"
    tribunal = "TRL"
    base_url = "https://www.dgsi.pt/jtrl.nsf"
    view_id = "33182fc732316039802565fa00497eec"
