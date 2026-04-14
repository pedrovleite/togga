from togga_crawler.spiders.base_spider import BaseDGSISpider


class TRESpider(BaseDGSISpider):
    """Spider for Tribunal da Relação de Évora (TRE)."""

    name = "tre"
    tribunal = "TRE"
    base_url = "https://www.dgsi.pt/jtre.nsf"
    view_id = "134973db04f39bf2802579bf005f080b"
