from typing import Dict, Any, Tuple, Optional
from dataclasses import dataclass

from .intent_parser import IntentResult


@dataclass
class CypherQuery:
    query: str
    parameters: Dict[str, Any]
    intent: str
    description: str
    return_fields: list


class CypherGenerator:
    def __init__(self):
        self.query_templates = {
            'herb_functions': {
                'query': """
                    MATCH (h:Herb {name: $herb_name})
                    RETURN h.name AS name, h.functions AS functions, h.indications AS indications
                """,
                'description': '查询药材功效',
                'return_fields': ['name', 'functions', 'indications'],
            },
            'herb_indications': {
                'query': """
                    MATCH (h:Herb {name: $herb_name})
                    RETURN h.name AS name, h.indications AS indications, h.functions AS functions
                """,
                'description': '查询药材主治',
                'return_fields': ['name', 'indications', 'functions'],
            },
            'herb_taste': {
                'query': """
                    MATCH (h:Herb {name: $herb_name})
                    RETURN h.name AS name, h.taste AS taste, h.nature AS nature, 
                           h.meridian AS meridian
                """,
                'description': '查询药材性味归经',
                'return_fields': ['name', 'taste', 'nature', 'meridian'],
            },
            'herb_contraindications': {
                'query': """
                    MATCH (h:Herb {name: $herb_name})
                    OPTIONAL MATCH (h)-[r:INCOMPATIBLE]-(other:Herb)
                    RETURN h.name AS name, h.contraindications AS contraindications,
                           collect({other: other.name, description: r.description}) AS incompatible_herbs
                """,
                'description': '查询药材禁忌',
                'return_fields': ['name', 'contraindications', 'incompatible_herbs'],
            },
            'herb_usage': {
                'query': """
                    MATCH (h:Herb {name: $herb_name})
                    RETURN h.name AS name, h.usage_dosage AS usage_dosage, h.contraindications AS contraindications
                """,
                'description': '查询药材用法用量',
                'return_fields': ['name', 'usage_dosage', 'contraindications'],
            },
            'herb_source': {
                'query': """
                    MATCH (h:Herb {name: $herb_name})
                    RETURN h.name AS name, h.source AS source, h.habitat AS habitat,
                           h.collection AS collection, h.processing AS processing
                """,
                'description': '查询药材来源产地',
                'return_fields': ['name', 'source', 'habitat', 'collection', 'processing'],
            },
            'herb_incompatible': {
                'query': """
                    MATCH (h:Herb {name: $herb_name})-[r:INCOMPATIBLE]-(other:Herb)
                    RETURN h.name AS herb_name, other.name AS incompatible_herb,
                           r.description AS description
                    UNION
                    MATCH (h:Herb {name: $herb_name})
                    WHERE NOT (h)-[:INCOMPATIBLE]-()
                    RETURN h.name AS herb_name, 
                           '暂无已知配伍禁忌' AS incompatible_herb,
                           '' AS description
                    LIMIT 1
                """,
                'description': '查询药材配伍禁忌',
                'return_fields': ['herb_name', 'incompatible_herb', 'description'],
            },
            'herbs_for_disease': {
                'query': """
                    MATCH (h:Herb)-[r:TREATS]->(d:Disease)
                    WHERE d.name CONTAINS $disease_name OR d.name =~ $disease_pattern
                    RETURN h.name AS herb_name, h.functions AS functions, h.indications AS indications
                    LIMIT 20
                """,
                'description': '查询治疗某病症的药材',
                'return_fields': ['herb_name', 'functions', 'indications'],
            },
            'herbs_by_taste': {
                'query': """
                    MATCH (h:Herb)
                    WHERE h.taste CONTAINS $taste OR h.nature CONTAINS $taste
                    RETURN h.name AS herb_name, h.taste AS taste, h.nature AS nature, 
                           h.functions AS functions
                    LIMIT 20
                """,
                'description': '按性味查询药材',
                'return_fields': ['herb_name', 'taste', 'nature', 'functions'],
            },
            'herbs_by_meridian': {
                'query': """
                    MATCH (h:Herb)
                    WHERE h.meridian CONTAINS $meridian
                    RETURN h.name AS herb_name, h.meridian AS meridian, h.functions AS functions
                    LIMIT 20
                """,
                'description': '按归经查询药材',
                'return_fields': ['herb_name', 'meridian', 'functions'],
            },
            'recipe_containing_herb': {
                'query': """
                    MATCH (r:Recipe)-[c:CONTAINS]->(h:Herb {name: $herb_name})
                    RETURN r.name AS recipe_name, r.functions AS functions, 
                           r.indications AS indications, c.dosage AS dosage
                    LIMIT 10
                """,
                'description': '查询含某药材的方剂',
                'return_fields': ['recipe_name', 'functions', 'indications', 'dosage'],
            },
            'compare_herbs': {
                'query': """
                    MATCH (h1:Herb {name: $herb1_name}), (h2:Herb {name: $herb2_name})
                    RETURN h1, h2
                """,
                'description': '对比两种药材',
                'return_fields': ['h1', 'h2'],
            },
            'herb_all_info': {
                'query': """
                    MATCH (h:Herb {name: $herb_name})
                    RETURN h.name AS name, h.pinyin AS pinyin, h.alias AS alias,
                           h.source AS source, h.habitat AS habitat,
                           h.taste AS taste, h.nature AS nature, h.meridian AS meridian,
                           h.functions AS functions, h.indications AS indications,
                           h.usage_dosage AS usage_dosage, h.contraindications AS contraindications,
                           h.chemical_components AS chemical_components,
                           h.pharmacological_actions AS pharmacological_actions
                """,
                'description': '查询药材完整信息',
                'return_fields': ['name', 'pinyin', 'alias', 'source', 'habitat',
                                  'taste', 'nature', 'meridian', 'functions', 'indications',
                                  'usage_dosage', 'contraindications', 'chemical_components',
                                  'pharmacological_actions'],
            },
            'search_herb_fuzzy': {
                'query': """
                    MATCH (h:Herb)
                    WHERE h.name CONTAINS $keyword OR h.alias CONTAINS $keyword
                       OR h.functions CONTAINS $keyword OR h.indications CONTAINS $keyword
                    RETURN h.name AS name, h.functions AS functions, h.indications AS indications
                    LIMIT 10
                """,
                'description': '模糊搜索药材',
                'return_fields': ['name', 'functions', 'indications'],
            },
        }

    def generate(self, intent_result: IntentResult) -> CypherQuery:
        intent = intent_result.intent
        entities = intent_result.entities

        if intent == 'unknown':
            return self._generate_unknown_query(intent_result)

        if intent not in self.query_templates:
            return self._generate_unknown_query(intent_result)

        template = self.query_templates[intent]
        parameters = self._build_parameters(intent, entities)

        if intent == 'compare_herbs':
            return self._generate_compare_query(intent_result, template)

        return CypherQuery(
            query=template['query'],
            parameters=parameters,
            intent=intent,
            description=template['description'],
            return_fields=template['return_fields'],
        )

    def _build_parameters(self, intent: str, entities: Dict[str, Any]) -> Dict[str, Any]:
        parameters = {}

        if intent in ['herb_functions', 'herb_indications', 'herb_taste',
                      'herb_contraindications', 'herb_usage', 'herb_source',
                      'herb_incompatible', 'herb_all_info', 'recipe_containing_herb']:
            herb_name = entities.get('herb', '')
            parameters['herb_name'] = herb_name

        elif intent == 'herbs_for_disease':
            disease_name = entities.get('disease', '')
            disease_keyword = entities.get('disease_keyword', disease_name)
            parameters['disease_name'] = disease_name or disease_keyword
            parameters['disease_pattern'] = f'.*{disease_keyword}.*' if disease_keyword else '.*'

        elif intent == 'herbs_by_taste':
            taste = entities.get('taste', '')
            parameters['taste'] = taste

        elif intent == 'herbs_by_meridian':
            meridian = entities.get('meridian', '')
            if not meridian.endswith('经') and len(meridian) >= 1:
                meridian = meridian + '经'
            parameters['meridian'] = meridian

        elif intent == 'search_herb_fuzzy':
            keyword = entities.get('keyword', '')
            parameters['keyword'] = keyword

        return parameters

    def _generate_compare_query(
        self,
        intent_result: IntentResult,
        template: Dict[str, Any],
    ) -> CypherQuery:
        entities = intent_result.entities
        herb1 = entities.get('herb1', '')
        herb2 = entities.get('herb2', '')

        query = """
            MATCH (h1:Herb {name: $herb1_name}), (h2:Herb {name: $herb2_name})
            RETURN h1, h2
        """

        if not herb2:
            query = """
                MATCH (h1:Herb {name: $herb1_name})
                OPTIONAL MATCH (h2:Herb)
                WHERE h2.name <> $herb1_name
                RETURN h1, h2
                LIMIT 1
            """

        return CypherQuery(
            query=query,
            parameters={'herb1_name': herb1, 'herb2_name': herb2},
            intent='compare_herbs',
            description=template['description'],
            return_fields=['h1', 'h2'],
        )

    def _generate_unknown_query(self, intent_result: IntentResult) -> CypherQuery:
        entities = intent_result.entities
        herbs = entities.get('herbs', [])

        if herbs:
            query = self.query_templates['herb_all_info']
            return CypherQuery(
                query=query['query'],
                parameters={'herb_name': herbs[0]},
                intent='herb_all_info',
                description=query['description'],
                return_fields=query['return_fields'],
            )

        return CypherQuery(
            query="""
                MATCH (h:Herb)
                RETURN h.name AS name, h.functions AS functions
                LIMIT 5
            """,
            parameters={},
            intent='unknown',
            description='无法识别意图，返回示例药材信息',
            return_fields=['name', 'functions'],
        )

    def generate_query_from_keyword(self, keyword: str) -> CypherQuery:
        return CypherQuery(
            query=self.query_templates['search_herb_fuzzy']['query'],
            parameters={'keyword': keyword},
            intent='search_herb_fuzzy',
            description=self.query_templates['search_herb_fuzzy']['description'],
            return_fields=self.query_templates['search_herb_fuzzy']['return_fields'],
        )
