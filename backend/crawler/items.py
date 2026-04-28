import scrapy


class HerbItem(scrapy.Item):
    name = scrapy.Field()
    pinyin = scrapy.Field()
    latin_name = scrapy.Field()
    alias = scrapy.Field()
    source = scrapy.Field()
    habitat = scrapy.Field()
    collection = scrapy.Field()
    processing = scrapy.Field()
    shape = scrapy.Field()
    taste = scrapy.Field()
    nature = scrapy.Field()
    meridian = scrapy.Field()
    functions = scrapy.Field()
    indications = scrapy.Field()
    usage_dosage = scrapy.Field()
    contraindications = scrapy.Field()
    prescription = scrapy.Field()
    chemical_components = scrapy.Field()
    pharmacological_actions = scrapy.Field()
    clinical_application = scrapy.Field()
    related_recipes = scrapy.Field()
    source_url = scrapy.Field()
    crawl_time = scrapy.Field()


class DiseaseItem(scrapy.Item):
    name = scrapy.Field()
    alias = scrapy.Field()
    description = scrapy.Field()
    symptoms = scrapy.Field()
    causes = scrapy.Field()
    related_herbs = scrapy.Field()
    related_recipes = scrapy.Field()
    source_url = scrapy.Field()
    crawl_time = scrapy.Field()


class RecipeItem(scrapy.Item):
    name = scrapy.Field()
    alias = scrapy.Field()
    composition = scrapy.Field()
    preparation = scrapy.Field()
    usage = scrapy.Field()
    functions = scrapy.Field()
    indications = scrapy.Field()
    contraindications = scrapy.Field()
    modifications = scrapy.Field()
    source_url = scrapy.Field()
    crawl_time = scrapy.Field()
