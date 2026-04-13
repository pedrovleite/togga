from togga_crawler.spiders.base_spider import BaseDGSISpider


class TRGSpider(BaseDGSISpider):
    """Spider for Tribunal da Relação de Guimarães (TRG)."""

    name = "trg"
    tribunal = "TRG"
    base_url = "https://www.dgsi.pt/jtrg.nsf"
    view_id = "86c25a698e4e7cb7802579ec004d3832"
