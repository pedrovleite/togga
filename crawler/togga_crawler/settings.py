BOT_NAME = "togga_crawler"

SPIDER_MODULES = ["togga_crawler.spiders"]
NEWSPIDER_MODULE = "togga_crawler.spiders"

# Crawl responsibly
ROBOTSTXT_OBEY = True
USER_AGENT = "Togga/1.0 (+https://togga.pt; contacto@togga.pt)"

# Rate limiting
DOWNLOAD_DELAY = 1.0
CONCURRENT_REQUESTS = 1
RANDOMIZE_DOWNLOAD_DELAY = True
DOWNLOAD_TIMEOUT = 30

# Retry configuration
RETRY_TIMES = 3
RETRY_HTTP_CODES = [500, 502, 503, 504, 408, 429]

# HTTP cache (useful during development and re-crawls)
HTTPCACHE_ENABLED = True
HTTPCACHE_EXPIRATION_SECS = 86400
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
