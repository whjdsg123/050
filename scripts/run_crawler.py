import argparse
import os
import sys
from pathlib import Path
from typing import List, Optional

sys.path.insert(0, str(Path(__file__).parent.parent))

from scrapy.crawler import CrawlerProcess
from scrapy.utils.project import get_project_settings

from backend.crawler import get_crawler_settings
from backend.crawler.spiders import HerbSpider, DiseaseSpider, RecipeSpider
from config import config


def parse_args():
    parser = argparse.ArgumentParser(description="运行中药材数据爬虫")

    parser.add_argument(
        "--spider",
        type=str,
        default="all",
        choices=["herb", "disease", "recipe", "all"],
        help="要运行的爬虫类型 (herb: 药材, disease: 病症, recipe: 方剂, all: 全部)",
    )
    parser.add_argument(
        "--start_urls",
        type=str,
        default=None,
        help="起始URL，多个URL用逗号分隔",
    )
    parser.add_argument(
        "--allowed_domains",
        type=str,
        default=None,
        help="允许的域名，多个域名用逗号分隔",
    )
    parser.add_argument(
        "--output_dir",
        type=str,
        default=str(config.crawler.output_dir),
        help="输出目录",
    )
    parser.add_argument(
        "--log_level",
        type=str,
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="日志级别",
    )
    parser.add_argument(
        "--save_to_neo4j",
        action="store_true",
        default=True,
        help="是否保存到Neo4j",
    )

    return parser.parse_args()


def main():
    args = parse_args()

    print("=" * 60)
    print("中药材数据爬虫")
    print("=" * 60)
    print(f"爬虫类型: {args.spider}")
    print(f"输出目录: {args.output_dir}")
    print(f"日志级别: {args.log_level}")
    print(f"保存到Neo4j: {args.save_to_neo4j}")
    print("=" * 60)

    start_urls = None
    if args.start_urls:
        start_urls = [url.strip() for url in args.start_urls.split(",")]
        print(f"起始URL: {start_urls}")

    allowed_domains = None
    if args.allowed_domains:
        allowed_domains = [domain.strip() for domain in args.allowed_domains.split(",")]
        print(f"允许域名: {allowed_domains}")

    os.makedirs(args.output_dir, exist_ok=True)

    settings = get_crawler_settings()
    settings['LOG_LEVEL'] = args.log_level

    if not args.save_to_neo4j:
        settings['ITEM_PIPELINES'] = {
            'backend.crawler.pipelines.HerbPipeline': 300,
        }

    process = CrawlerProcess(settings)

    spiders_to_run = []
    if args.spider == "all" or args.spider == "herb":
        spiders_to_run.append(HerbSpider)
    if args.spider == "all" or args.spider == "disease":
        spiders_to_run.append(DiseaseSpider)
    if args.spider == "all" or args.spider == "recipe":
        spiders_to_run.append(RecipeSpider)

    for spider_cls in spiders_to_run:
        spider_kwargs = {}
        if start_urls:
            spider_kwargs['start_urls'] = start_urls
        if allowed_domains:
            spider_kwargs['allowed_domains'] = allowed_domains

        process.crawl(spider_cls, **spider_kwargs)
        print(f"已启动爬虫: {spider_cls.name}")

    print("=" * 60)
    print("开始爬取数据...")
    print("=" * 60)

    process.start()

    print("=" * 60)
    print("爬虫完成!")
    print("=" * 60)


if __name__ == "__main__":
    main()
