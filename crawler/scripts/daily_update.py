#!/usr/bin/env python3
"""Run all spiders in update mode (only first index page).

Usage:
    python -m scripts.daily_update
    # or
    cd crawler && python scripts/daily_update.py
"""

import sys
import os

# Ensure the crawler directory is on the path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scrapy.crawler import CrawlerProcess
from scrapy.utils.project import get_project_settings

from togga_crawler.spiders.stj_spider import STJSpider
from togga_crawler.spiders.sta_spider import STASpider
from togga_crawler.spiders.tc_spider import TCSpider
from togga_crawler.spiders.tcon_spider import TConSpider
from togga_crawler.spiders.trl_spider import TRLSpider
from togga_crawler.spiders.trp_spider import TRPSpider
from togga_crawler.spiders.trc_spider import TRCSpider
from togga_crawler.spiders.trg_spider import TRGSpider
from togga_crawler.spiders.tre_spider import TRESpider
from togga_crawler.spiders.tcas_spider import TCASSpider
from togga_crawler.spiders.tcan_spider import TCANSpider

ALL_SPIDERS = [
    STJSpider,
    STASpider,
    TCSpider,
    TConSpider,
    TRLSpider,
    TRPSpider,
    TRCSpider,
    TRGSpider,
    TRESpider,
    TCASSpider,
    TCANSpider,
]


def main():
    """Run all spiders in update mode (scrapes only the first index page)."""
    settings = get_project_settings()
    process = CrawlerProcess(settings)

    for spider_cls in ALL_SPIDERS:
        process.crawl(spider_cls, mode="update")

    process.start()
    print("Daily update complete.")


if __name__ == "__main__":
    main()
