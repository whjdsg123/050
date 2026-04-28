import re
from datetime import datetime
from typing import Optional, List, Dict, Any

import scrapy
from scrapy.http import HtmlResponse
from loguru import logger

from backend.crawler.items import DiseaseItem


class DiseaseSpider(scrapy.Spider):
    name = "disease_spider"
    custom_settings = {
        'ITEM_PIPELINES': {
            'backend.crawler.pipelines.HerbPipeline': 300,
            'backend.crawler.pipelines.Neo4jPipeline': 400,
        }
    }

    def __init__(
        self,
        start_urls: Optional[List[str]] = None,
        allowed_domains: Optional[List[str]] = None,
        *args,
        **kwargs
    ):
        super().__init__(*args, **kwargs)
        self.start_urls = start_urls or []
        self.allowed_domains = allowed_domains or []
        self.disease_detail_patterns = [
            r'/disease/[^/]+\.html$',
            r'/bingzheng/[^/]+\.html$',
            r'\d+\.html$',
        ]

    def start_requests(self):
        if not self.start_urls:
            self.start_urls = [
                "https://www.zhongyaocai.com/bingzheng/",
            ]

        for url in self.start_urls:
            yield scrapy.Request(url, callback=self.parse, errback=self.errback)

    def parse(self, response: HtmlResponse):
        self.logger.info(f"解析病症列表页: {response.url}")

        disease_links = self._extract_disease_links(response)
        for link in disease_links:
            yield scrapy.Request(
                link,
                callback=self.parse_disease_detail,
                errback=self.errback,
            )

        next_page = self._extract_next_page(response)
        if next_page:
            yield scrapy.Request(
                next_page,
                callback=self.parse,
                errback=self.errback,
            )

    def parse_disease_detail(self, response: HtmlResponse):
        self.logger.info(f"解析病症详情页: {response.url}")

        item = DiseaseItem()
        item['source_url'] = response.url
        item['crawl_time'] = datetime.now().isoformat()

        item['name'] = self._extract_field(response, [
            '//h1/text()',
            '//h1//text()',
            '//title/text()',
        ], default="")

        if item['name']:
            item['name'] = re.sub(r'[【】\[\]()（）\-_、，,\s]+$', '', item['name']).strip()

        item['alias'] = self._extract_field(response, [
            '//*[contains(text(), "别名")]/following-sibling::text()',
            '//*[contains(text(), "别名")]/../text()',
            '//*[contains(text(), "别名")]/following::text()[1]',
        ])

        item['description'] = self._extract_field(response, [
            '//*[contains(text(), "简介")]/following-sibling::text()',
            '//*[contains(text(), "简介")]/../text()',
            '//*[contains(text(), "概述")]/following-sibling::text()',
            '//*[contains(text(), "概述")]/../text()',
            '//*[contains(text(), "描述")]/following-sibling::text()',
            '//*[contains(text(), "描述")]/../text()',
        ])

        item['symptoms'] = self._extract_field(response, [
            '//*[contains(text(), "症状")]/following-sibling::text()',
            '//*[contains(text(), "症状")]/../text()',
            '//*[contains(text(), "症状")]/following::text()[1]',
            '//*[contains(text(), "临床表现")]/following-sibling::text()',
            '//*[contains(text(), "临床表现")]/../text()',
        ])

        item['causes'] = self._extract_field(response, [
            '//*[contains(text(), "病因")]/following-sibling::text()',
            '//*[contains(text(), "病因")]/../text()',
            '//*[contains(text(), "病因")]/following::text()[1]',
            '//*[contains(text(), "原因")]/following-sibling::text()',
            '//*[contains(text(), "原因")]/../text()',
        ])

        item['related_herbs'] = self._extract_field(response, [
            '//*[contains(text(), "用药")]/following-sibling::text()',
            '//*[contains(text(), "用药")]/../text()',
            '//*[contains(text(), "常用药")]/following-sibling::text()',
            '//*[contains(text(), "常用药")]/../text()',
            '//*[contains(text(), "治疗")]/following-sibling::text()',
            '//*[contains(text(), "治疗")]/../text()',
        ])

        item['related_recipes'] = self._extract_field(response, [
            '//*[contains(text(), "方剂")]/following-sibling::text()',
            '//*[contains(text(), "方剂")]/../text()',
            '//*[contains(text(), "药方")]/following-sibling::text()',
            '//*[contains(text(), "药方")]/../text()',
            '//*[contains(text(), "方剂")]/following::text()[1]',
        ])

        if item.get('name'):
            self.logger.info(f"提取病症信息: {item['name']}")
            yield item
        else:
            self.logger.warning(f"无法提取病症名称，跳过: {response.url}")

    def _extract_field(
        self,
        response: HtmlResponse,
        xpaths: List[str],
        default: Any = ""
    ) -> str:
        for xpath in xpaths:
            try:
                result = response.xpath(xpath).getall()
                if result:
                    text = ''.join(result).strip()
                    text = re.sub(r'\s+', ' ', text)
                    if text and len(text) > 0:
                        return text
            except Exception as e:
                self.logger.debug(f"XPath解析错误 {xpath}: {e}")
                continue
        return default

    def _extract_disease_links(self, response: HtmlResponse) -> List[str]:
        links = []
        all_links = response.xpath('//a/@href').getall()

        for link in all_links:
            for pattern in self.disease_detail_patterns:
                if re.search(pattern, link):
                    full_url = response.urljoin(link)
                    if full_url not in links:
                        links.append(full_url)
                    break

        self.logger.info(f"找到 {len(links)} 个病症详情链接")
        return links

    def _extract_next_page(self, response: HtmlResponse) -> Optional[str]:
        next_page_xpaths = [
            '//a[contains(text(), "下一页")]/@href',
            '//a[contains(@class, "next")]/@href',
            '//*[contains(@class, "pagination")]//a[contains(text(), ">")]/@href',
            '//*[contains(@class, "pagination")]//a[last()]/@href',
        ]

        for xpath in next_page_xpaths:
            try:
                result = response.xpath(xpath).get()
                if result and 'javascript' not in result.lower():
                    return response.urljoin(result)
            except Exception as e:
                self.logger.debug(f"提取下一页失败: {e}")
                continue
        return None

    def errback(self, failure):
        self.logger.error(f"请求失败: {failure.value}")
        self.logger.error(f"请求URL: {failure.request.url}")
