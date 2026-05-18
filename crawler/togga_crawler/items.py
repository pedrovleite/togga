import scrapy


class AcordaoItem(scrapy.Item):
    """Represents a single court decision (acordao) from DGSI."""

    tribunal = scrapy.Field()
    processo = scrapy.Field()
    data_sessao = scrapy.Field()
    data_sessao_precisao = scrapy.Field()
    relator = scrapy.Field()
    votacao = scrapy.Field()
    meio_processual = scrapy.Field()
    decisao_resumo = scrapy.Field()
    area_tematica = scrapy.Field()
    seccao = scrapy.Field()
    n_convencional = scrapy.Field()
    n_documento = scrapy.Field()
    privacidade = scrapy.Field()
    sumario = scrapy.Field()
    texto_integral = scrapy.Field()
    url_original = scrapy.Field()
    doc_id = scrapy.Field()
    hash_conteudo = scrapy.Field()
    descritores = scrapy.Field()
    legislacao_nacional = scrapy.Field()
    jurisprudencia_nacional = scrapy.Field()
    legislacao_comunitaria = scrapy.Field()
