BOT_NAME = "togga_crawler"

SPIDER_MODULES = ["togga_crawler.spiders"]
NEWSPIDER_MODULE = "togga_crawler.spiders"

# Crawl responsibly
ROBOTSTXT_OBEY = True
USER_AGENT = "Togga/1.0 (+https://togga.pt; contacto@togga.pt)"

# Rate limiting. Reduzido a 1.0 durante o sprint de backfill agressivo
# (semana 2026-05-13 → 2026-05-20). Com MAX_PARALLEL=3 isto dá ~3 req/s
# global ao DGSI. Reverter para 2.0 após o backfill estabilizar.
DOWNLOAD_DELAY = 1.0
# CONCURRENT_REQUESTS por spider: paralelizar parsing de páginas dentro
# do mesmo spider. Combinado com DOWNLOAD_DELAY=1.0 ainda respeita o
# limite global. PRD backfill US-3.1: subido de 1 para 2 para aproveitar
# bandwidth ocioso da VPS sem aumentar pressão sustentada sobre o DGSI.
# AutoThrottle continua a recuar se o servidor responder com 429/503.
CONCURRENT_REQUESTS = 2
RANDOMIZE_DOWNLOAD_DELAY = True
DOWNLOAD_TIMEOUT = 30

# AutoThrottle: ajuste em runtime do delay com base na latência do
# servidor. Trabalha por cima do DOWNLOAD_DELAY (que é o piso); aumenta
# o delay se o DGSI ficar lento ou responder com 429/503. Conservador
# por desenho — preferimos crawl mais lento a um ban.
AUTOTHROTTLE_ENABLED = True
AUTOTHROTTLE_START_DELAY = 2.0
AUTOTHROTTLE_MAX_DELAY = 30.0
# Target concorrência segue CONCURRENT_REQUESTS — sem isto AutoThrottle
# limita a 1 mesmo com CONCURRENT_REQUESTS=2.
AUTOTHROTTLE_TARGET_CONCURRENCY = 2.0
AUTOTHROTTLE_DEBUG = False

# Retry configuration. RETRY_HTTP_CODES inclui 429 (Too Many Requests)
# e 503 (Service Unavailable) — combinado com AutoThrottle, dá-nos
# back-off exponencial e recuperação automática se o DGSI rate-limitar.
RETRY_TIMES = 3
RETRY_HTTP_CODES = [500, 502, 503, 504, 408, 429]

# HTTP cache. PRD backfill US-1.1/1.2: o default Scrapy de 24h igualava
# o intervalo entre runs, produzindo 0% cache hits em todas as runs.
# Páginas DGSI antigas são imutáveis, logo extendemos para 30 dias.
# RFC2616Policy envia If-Modified-Since / If-None-Match e aceita 304,
# poupando download mesmo quando o cache local expirou.
HTTPCACHE_ENABLED = True
HTTPCACHE_EXPIRATION_SECS = 2592000  # 30 dias
HTTPCACHE_POLICY = "scrapy.extensions.httpcache.RFC2616Policy"
HTTPCACHE_DIR = "httpcache"

# Pipelines
ITEM_PIPELINES = {
    "togga_crawler.pipelines.PostgresPipeline": 300,
}

# Logging
LOG_LEVEL = "INFO"

# Feed exports
FEEDS = {
    "output/%(name)s_%(time)s.jsonl": {
        "format": "jsonlines",
        "encoding": "utf-8",
        "overwrite": False,
    },
}

# Twisted reactor (required for Scrapy on Windows)
TWISTED_REACTOR = "twisted.internet.asyncioreactor.AsyncioSelectorReactor"

# Request fingerprinting (Scrapy 2.11+)
REQUEST_FINGERPRINTER_IMPLEMENTATION = "2.7"
