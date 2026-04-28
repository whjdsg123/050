import re
from datetime import datetime
from typing import Optional, List, Dict, Any

import scrapy
from scrapy.http import HtmlResponse
from loguru import logger

from backend.crawler.items import RecipeItem


class RecipeSpider(scrapy.Spider):
    name = "recipe_spider"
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
        self.recipe_detail_patterns = [
            r'/fangji/[^/]+\.html$',
            r'/recipe/[^/]+\.html$',
            r'\d+\.html$',
        ]

    def start_requests(self):
        if not self.start_urls:
            self.start_urls = [
                "https://www.zhongyaocai.com/fangji/",
            ]

        for url in self.start_urls:
            yield scrapy.Request(url, callback=self.parse, errback=self.errback)

    def parse(self, response: HtmlResponse):
        self.logger.info(f"解析方剂列表页: {response.url}")

        recipe_links = self._extract_recipe_links(response)
        for link in recipe_links:
            yield scrapy.Request(
                link,
                callback=self.parse_recipe_detail,
                errback=self.errback,
            )

        next_page = self._extract_next_page(response)
        if next_page:
            yield scrapy.Request(
                next_page,
                callback=self.parse,
                errback=self.errback,
            )

    def parse_recipe_detail(self, response: HtmlResponse):
        self.logger.info(f"解析方剂详情页: {response.url}")

        item = RecipeItem()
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

        item['composition'] = self._extract_field(response, [
            '//*[contains(text(), "组成")]/following-sibling::text()',
            '//*[contains(text(), "组成")]/../text()',
            '//*[contains(text(), "组成")]/following::text()[1]',
            '//*[contains(text(), "配方")]/following-sibling::text()',
            '//*[contains(text(), "配方")]/../text()',
        ])

        item['preparation'] = self._extract_field(response, [
            '//*[contains(text(), "制备")]/following-sibling::text()',
            '//*[contains(text(), "制备")]/../text()',
            '//*[contains(text(), "制备")]/following::text()[1]',
            '//*[contains(text(), "制法")]/following-sibling::text()',
            '//*[contains(text(), "制法")]/../text()',
        ])

        item['usage'] = self._extract_field(response, [
            '//*[contains(text(), "用法")]/following-sibling::text()',
            '//*[contains(text(), "用法")]/../text()',
            '//*[contains(text(), "用法")]/following::text()[1]',
            '//*[contains(text(), "服用")]/following-sibling::text()',
            '//*[contains(text(), "服用")]/../text()',
        ])

        item['functions'] = self._extract_field(response, [
            '//*[contains(text(), "功效")]/following-sibling::text()',
            '//*[contains(text(), "功效")]/../text()',
            '//*[contains(text(), "功效")]/following::text()[1]',
            '//*[contains(text(), "功用")]/following-sibling::text()',
            '//*[contains(text(), "功用")]/../text()',
        ])

        item['indications'] = self._extract_field(response, [
            '//*[contains(text(), "主治")]/following-sibling::text()',
            '//*[contains(text(), "主治")]/../text()',
            '//*[contains(text(), "主治")]/following::text()[1]',
        ])

        item['contraindications'] = self._extract_field(response, [
            '//*[contains(text(), "禁忌")]/following-sibling::text()',
            '//*[contains(text(), "禁忌")]/../text()',
            '//*[contains(text(), "禁忌")]/following::text()[1]',
            '//*[contains(text(), "注意")]/following-sibling::text()',
            '//*[contains(text(), "注意")]/../text()',
        ])

        item['modifications'] = self._extract_field(response, [
            '//*[contains(text(), "加减")]/following-sibling::text()',
            '//*[contains(text(), "加减")]/../text()',
            '//*[contains(text(), "加减")]/following::text()[1]',
            '//*[contains(text(), "化裁")]/following-sibling::text()',
            '//*[contains(text(), "化裁")]/../text()',
        ])

        if item.get('name'):
            self.logger.info(f"提取方剂信息: {item['name']}")
            yield item
        else:
            self.logger.warning(f"无法提取方剂名称，跳过: {response.url}")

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

    def _extract_recipe_links(self, response: HtmlResponse) -> List[str]:
        links = []
        all_links = response.xpath('//a/@href').getall()

        for link in all_links:
            for pattern in self.recipe_detail_patterns:
                if re.search(pattern, link):
                    full_url = response.urljoin(link)
                    if full_url not in links:
                        links.append(full_url)
                    break

        self.logger.info(f"找到 {len(links)} 个方剂详情链接")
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
