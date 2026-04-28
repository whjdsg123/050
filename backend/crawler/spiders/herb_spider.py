import re
import json
from datetime import datetime
from typing import Optional, List, Dict, Any

import scrapy
from scrapy.http import HtmlResponse
from loguru import logger

from backend.crawler.items import HerbItem


class HerbSpider(scrapy.Spider):
    name = "herb_spider"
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
        self.herb_list_patterns = [
            r'list_\d+\.html',
            r'/herb/',
            r'/zhongyao/',
        ]
        self.herb_detail_patterns = [
            r'\d+\.html$',
            r'/view/\d+',
            r'/herb/[^/]+\.html$',
        ]

    def start_requests(self):
        if not self.start_urls:
            self.logger.warning("没有提供起始URL，使用示例URL")
            self.start_urls = [
                "https://www.zhongyaocai.com/zhongyao/",
            ]

        for url in self.start_urls:
            yield scrapy.Request(url, callback=self.parse, errback=self.errback)

    def parse(self, response: HtmlResponse):
        self.logger.info(f"解析列表页: {response.url}")

        herb_links = self._extract_herb_links(response)
        for link in herb_links:
            yield scrapy.Request(
                link,
                callback=self.parse_herb_detail,
                errback=self.errback,
            )

        next_page = self._extract_next_page(response)
        if next_page:
            yield scrapy.Request(
                next_page,
                callback=self.parse,
                errback=self.errback,
            )

    def parse_herb_detail(self, response: HtmlResponse):
        self.logger.info(f"解析药材详情页: {response.url}")

        item = HerbItem()
        item['source_url'] = response.url
        item['crawl_time'] = datetime.now().isoformat()

        item['name'] = self._extract_field(response, [
            '//h1/text()',
            '//h1//text()',
            '//title/text()',
        ], default="")

        if item['name']:
            item['name'] = re.sub(r'[【】\[\]()（）\-_、，,\s]+$', '', item['name']).strip()

        item['pinyin'] = self._extract_field(response, [
            '//*[contains(text(), "拼音")]/following-sibling::text()',
            '//*[contains(text(), "拼音")]/../text()',
            '//*[contains(text(), "拼音")]/following::text()[1]',
        ])

        item['latin_name'] = self._extract_field(response, [
            '//*[contains(text(), "拉丁名")]/following-sibling::text()',
            '//*[contains(text(), "拉丁名")]/../text()',
            '//*[contains(text(), "拉丁名")]/following::text()[1]',
        ])

        item['alias'] = self._extract_field(response, [
            '//*[contains(text(), "别名")]/following-sibling::text()',
            '//*[contains(text(), "别名")]/../text()',
            '//*[contains(text(), "别名")]/following::text()[1]',
        ])

        item['source'] = self._extract_field(response, [
            '//*[contains(text(), "来源")]/following-sibling::text()',
            '//*[contains(text(), "来源")]/../text()',
            '//*[contains(text(), "来源")]/following::text()[1]',
        ])

        item['habitat'] = self._extract_field(response, [
            '//*[contains(text(), "产地")]/following-sibling::text()',
            '//*[contains(text(), "产地")]/../text()',
            '//*[contains(text(), "产地")]/following::text()[1]',
            '//*[contains(text(), "分布")]/following-sibling::text()',
            '//*[contains(text(), "分布")]/../text()',
        ])

        item['collection'] = self._extract_field(response, [
            '//*[contains(text(), "采收")]/following-sibling::text()',
            '//*[contains(text(), "采收")]/../text()',
            '//*[contains(text(), "采收")]/following::text()[1]',
        ])

        item['processing'] = self._extract_field(response, [
            '//*[contains(text(), "炮制")]/following-sibling::text()',
            '//*[contains(text(), "炮制")]/../text()',
            '//*[contains(text(), "炮制")]/following::text()[1]',
        ])

        item['shape'] = self._extract_field(response, [
            '//*[contains(text(), "性状")]/following-sibling::text()',
            '//*[contains(text(), "性状")]/../text()',
            '//*[contains(text(), "性状")]/following::text()[1]',
            '//*[contains(text(), "形态")]/following-sibling::text()',
            '//*[contains(text(), "形态")]/../text()',
        ])

        item['taste'] = self._extract_field(response, [
            '//*[contains(text(), "味")]/following-sibling::text()',
            '//*[contains(text(), "味")]/../text()',
            '//*[contains(text(), "味")]/following::text()[1]',
        ])

        item['nature'] = self._extract_field(response, [
            '//*[contains(text(), "性")]/following-sibling::text()',
            '//*[contains(text(), "性")]/../text()',
            '//*[contains(text(), "性")]/following::text()[1]',
        ])

        item['meridian'] = self._extract_field(response, [
            '//*[contains(text(), "归经")]/following-sibling::text()',
            '//*[contains(text(), "归经")]/../text()',
            '//*[contains(text(), "归经")]/following::text()[1]',
        ])

        item['functions'] = self._extract_field(response, [
            '//*[contains(text(), "功效")]/following-sibling::text()',
            '//*[contains(text(), "功效")]/../text()',
            '//*[contains(text(), "功效")]/following::text()[1]',
            '//*[contains(text(), "功能")]/following-sibling::text()',
            '//*[contains(text(), "功能")]/../text()',
        ])

        item['indications'] = self._extract_field(response, [
            '//*[contains(text(), "主治")]/following-sibling::text()',
            '//*[contains(text(), "主治")]/../text()',
            '//*[contains(text(), "主治")]/following::text()[1]',
        ])

        item['usage_dosage'] = self._extract_field(response, [
            '//*[contains(text(), "用法")]/following-sibling::text()',
            '//*[contains(text(), "用法")]/../text()',
            '//*[contains(text(), "用法")]/following::text()[1]',
            '//*[contains(text(), "用量")]/following-sibling::text()',
            '//*[contains(text(), "用量")]/../text()',
        ])

        item['contraindications'] = self._extract_field(response, [
            '//*[contains(text(), "禁忌")]/following-sibling::text()',
            '//*[contains(text(), "禁忌")]/../text()',
            '//*[contains(text(), "禁忌")]/following::text()[1]',
            '//*[contains(text(), "注意")]/following-sibling::text()',
            '//*[contains(text(), "注意")]/../text()',
        ])

        item['prescription'] = self._extract_field(response, [
            '//*[contains(text(), "方剂")]/following-sibling::text()',
            '//*[contains(text(), "方剂")]/../text()',
            '//*[contains(text(), "方剂")]/following::text()[1]',
            '//*[contains(text(), "附方")]/following-sibling::text()',
            '//*[contains(text(), "附方")]/../text()',
        ])

        item['chemical_components'] = self._extract_field(response, [
            '//*[contains(text(), "成分")]/following-sibling::text()',
            '//*[contains(text(), "成分")]/../text()',
            '//*[contains(text(), "成分")]/following::text()[1]',
            '//*[contains(text(), "化学")]/following-sibling::text()',
            '//*[contains(text(), "化学")]/../text()',
        ])

        item['pharmacological_actions'] = self._extract_field(response, [
            '//*[contains(text(), "药理")]/following-sibling::text()',
            '//*[contains(text(), "药理")]/../text()',
            '//*[contains(text(), "药理")]/following::text()[1]',
        ])

        item['clinical_application'] = self._extract_field(response, [
            '//*[contains(text(), "临床")]/following-sibling::text()',
            '//*[contains(text(), "临床")]/../text()',
            '//*[contains(text(), "临床")]/following::text()[1]',
        ])

        if item.get('name'):
            self.logger.info(f"提取药材信息: {item['name']}")
            yield item
        else:
            self.logger.warning(f"无法提取药材名称，跳过: {response.url}")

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

    def _extract_herb_links(self, response: HtmlResponse) -> List[str]:
        links = []
        all_links = response.xpath('//a/@href').getall()

        for link in all_links:
            for pattern in self.herb_detail_patterns:
                if re.search(pattern, link):
                    full_url = response.urljoin(link)
                    if full_url not in links:
                        links.append(full_url)
                    break

        self.logger.info(f"找到 {len(links)} 个药材详情链接")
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
