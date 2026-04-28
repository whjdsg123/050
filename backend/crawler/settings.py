import os
import sys
from pathlib import Path
from typing import Dict, Any

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from config import config


def get_crawler_settings() -> Dict[str, Any]:
    crawler_config = config.crawler

    settings = {
        'BOT_NAME': 'herb_crawler',
        'SPIDER_MODULES': ['backend.crawler.spiders'],
        'NEWSPIDER_MODULE': 'backend.crawler.spiders',
        'ROBOTSTXT_OBEY': True,
        'DOWNLOAD_DELAY': crawler_config.download_delay,
        'CONCURRENT_REQUESTS': crawler_config.concurrent_requests,
        'CONCURRENT_REQUESTS_PER_DOMAIN': 8,
        'CONCURRENT_REQUESTS_PER_IP': 8,
        'COOKIES_ENABLED': False,
        'TELNETCONSOLE_ENABLED': False,
        'DEFAULT_REQUEST_HEADERS': {
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        },
        'DOWNLOADER_MIDDLEWARES': {
            'scrapy.downloadermiddlewares.useragent.UserAgentMiddleware': None,
            'backend.crawler.middlewares.RandomUserAgentMiddleware': 400,
            'backend.crawler.middlewares.RetryMiddleware': 500,
        },
        'ITEM_PIPELINES': {
            **crawler_config.item_pipelines,
        },
        'LOG_LEVEL': 'INFO',
        'LOG_FORMAT': '%(asctime)s [%(name)s] %(levelname)s: %(message)s',
        'LOG_DATEFORMAT': '%Y-%m-%d %H:%M:%S',
        'FEEDS': {
            os.path.join(crawler_config.output_dir, 'herbs_%(time)s.json'): {
                'format': 'json',
                'encoding': 'utf-8',
                'indent': 2,
                'overwrite': True,
            },
        },
        'AUTOTHROTTLE_ENABLED': True,
        'AUTOTHROTTLE_START_DELAY': 5,
        'AUTOTHROTTLE_MAX_DELAY': 60,
        'AUTOTHROTTLE_TARGET_CONCURRENCY': 2.0,
        'AUTOTHROTTLE_DEBUG': False,
        'HTTPCACHE_ENABLED': True,
        'HTTPCACHE_EXPIRATION_SECS': 86400,
        'HTTPCACHE_DIR': 'httpcache',
        'HTTPCACHE_IGNORE_HTTP_CODES': [],
        'HTTPCACHE_STORAGE': 'scrapy.extensions.httpcache.FilesystemCacheStorage',
    }

    return settings


BOT_NAME = 'herb_crawler'
SPIDER_MODULES = ['backend.crawler.spiders']
NEWSPIDER_MODULE = 'backend.crawler.spiders'
ROBOTSTXT_OBEY = True
DOWNLOAD_DELAY = 1.0
CONCURRENT_REQUESTS = 16
COOKIES_ENABLED = False
TELNETCONSOLE_ENABLED = False
LOG_LEVEL = 'INFO'

DEFAULT_REQUEST_HEADERS = {
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
}

ITEM_PIPELINES = {
    'backend.crawler.pipelines.HerbPipeline': 300,
    'backend.crawler.pipelines.Neo4jPipeline': 400,
}
