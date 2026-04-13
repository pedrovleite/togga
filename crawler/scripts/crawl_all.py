#!/usr/bin/env python3
"""Run all DGSI spiders sequentially for a full crawl.

Usage:
    python -m scripts.crawl_all
    python -m scripts.crawl_all --limit 100   # limit per spider (for testing)
"""

import argparse
import sys
import os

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
    parser = argparse.ArgumentParser(description="Run all DGSI spiders.")
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Limit number of acordaos per spider (for testing).",
    )
    args = parser.parse_args()

    settings = get_project_settings()
    process = CrawlerProcess(settings)

    kwargs = {}
    if args.limit:
        kwargs["limit"] = str(args.limit)

    for spider_cls in ALL_SPIDERS:
        process.crawl(spider_cls, **kwargs)

    process.start()
    print(f"Full crawl complete. Ran {len(ALL_SPIDERS)} spider(s).")


if __name__ == "__main__":
    main()
