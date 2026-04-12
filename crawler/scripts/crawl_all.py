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

# Add new spider imports here as they are created:
# from togga_crawler.spiders.trl_spider import TRLSpider
# from togga_crawler.spiders.trc_spider import TRCSpider
# from togga_crawler.spiders.tre_spider import TRESpider
# from togga_crawler.spiders.trp_spider import TRPSpider
# from togga_crawler.spiders.tca_sul_spider import TCASulSpider
# from togga_crawler.spiders.tca_norte_spider import TCANorteSpider
# from togga_crawler.spiders.sta_spider import STASpider
# from togga_crawler.spiders.tconflitos_spider import TConflitosSpider
# from togga_crawler.spiders.tconstitucional_spider import TConstitucionalSpider

ALL_SPIDERS = [
    STJSpider,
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
