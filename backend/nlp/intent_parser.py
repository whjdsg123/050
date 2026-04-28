import re
from typing import Dict, Any, List, Tuple, Optional
from dataclasses import dataclass

from config import config


@dataclass
class IntentResult:
    intent: str
    confidence: float
    entities: Dict[str, Any]
    original_text: str


class IntentParser:
    def __init__(self, intent_threshold: Optional[float] = None):
        self.intent_threshold = intent_threshold or config.nlp.intent_threshold

        self.intent_patterns = {
            'herb_functions': {
                'keywords': ['功效', '功能', '作用', '用途', '能治什么', '治什么', '可以治'],
                'patterns': [
                    r'(.*?)有什么功效',
                    r'(.*?)的功效',
                    r'(.*?)功能',
                    r'(.*?)作用',
                    r'(.*?)能治什么',
                    r'(.*?)可以治什么',
                ],
                'description': '查询药材功效',
            },
            'herb_indications': {
                'keywords': ['主治', '治疗', '治什么病', '适应症', '用于什么'],
                'patterns': [
                    r'(.*?)主治什么',
                    r'(.*?)的主治',
                    r'(.*?)治疗什么',
                    r'(.*?)治什么',
                    r'(.*?)用于什么',
                    r'(.*?)适应症',
                ],
                'description': '查询药材主治',
            },
            'herb_taste': {
                'keywords': ['性味', '味', '性', '归经', '属性', '性质'],
                'patterns': [
                    r'(.*?)性味',
                    r'(.*?)的性味',
                    r'(.*?)归经',
                    r'(.*?)的归经',
                    r'(.*?)是(什么|什么)味',
                    r'(.*?)性(什么|什么)',
                ],
                'description': '查询药材性味归经',
            },
            'herb_contraindications': {
                'keywords': ['禁忌', '注意', '不能', '不宜', '忌用', '慎用', '哪些人不能'],
                'patterns': [
                    r'(.*?)的禁忌',
                    r'(.*?)禁忌',
                    r'(.*?)注意什么',
                    r'(.*?)不宜',
                    r'(.*?)不能和什么',
                    r'(.*?)忌用',
                    r'(.*?)慎用',
                ],
                'description': '查询药材禁忌',
            },
            'herb_usage': {
                'keywords': ['用法', '用量', '剂量', '怎么吃', '怎么用', '吃多少'],
                'patterns': [
                    r'(.*?)用法',
                    r'(.*?)的用法',
                    r'(.*?)用量',
                    r'(.*?)的用量',
                    r'(.*?)怎么吃',
                    r'(.*?)怎么用',
                    r'(.*?)吃多少',
                ],
                'description': '查询药材用法用量',
            },
            'herb_source': {
                'keywords': ['来源', '产地', '哪里产', '什么地方产', '原植物'],
                'patterns': [
                    r'(.*?)来源',
                    r'(.*?)的来源',
                    r'(.*?)产地',
                    r'(.*?)的产地',
                    r'(.*?)哪里产',
                    r'(.*?)什么地方产',
                ],
                'description': '查询药材来源产地',
            },
            'herb_incompatible': {
                'keywords': ['相克', '相反', '不能一起', '配伍禁忌', '十八反', '十九畏'],
                'patterns': [
                    r'(.*?)不能和什么',
                    r'(.*?)和什么相克',
                    r'(.*?)配伍禁忌',
                    r'(.*?)相克',
                    r'(.*?)相反',
                ],
                'description': '查询药材配伍禁忌',
            },
            'herbs_for_disease': {
                'keywords': ['什么药', '什么药材', '哪些药', '哪些药材', '用什么药', '吃什么药'],
                'patterns': [
                    r'(.*?)用什么药',
                    r'(.*?)吃什么药',
                    r'(.*?)什么药能治',
                    r'(.*?)哪些药',
                    r'什么药(.*?)',
                    r'哪些药(.*?)',
                ],
                'description': '查询治疗某病症的药材',
            },
            'herbs_by_taste': {
                'keywords': ['味', '性', '温性', '寒性', '热性', '凉性', '平性',
                             '辛味', '甘味', '酸味', '苦味', '咸味'],
                'patterns': [
                    r'(.*?)味的药材',
                    r'(.*?)性的药材',
                    r'什么药材是(.*?)味',
                    r'什么药材是(.*?)性',
                ],
                'description': '按性味查询药材',
            },
            'herbs_by_meridian': {
                'keywords': ['归经', '肝经', '心经', '脾经', '肺经', '肾经',
                             '胃经', '胆经', '膀胱经', '三焦经'],
                'patterns': [
                    r'(.*?)经的药材',
                    r'什么药材(.*?)经',
                    r'归(.*?)经',
                ],
                'description': '按归经查询药材',
            },
            'recipe_containing_herb': {
                'keywords': ['方剂', '药方', '方子', '汤', '散', '丸', '含有'],
                'patterns': [
                    r'(.*?)的方剂',
                    r'(.*?)的药方',
                    r'含(.*?)的方剂',
                    r'什么方剂(.*?)',
                    r'(.*?)汤',
                ],
                'description': '查询含某药材的方剂',
            },
            'compare_herbs': {
                'keywords': ['对比', '比较', '区别', '不同', '差异'],
                'patterns': [
                    r'(.*?)和(.*?)对比',
                    r'(.*?)和(.*?)比较',
                    r'(.*?)和(.*?)区别',
                    r'(.*?)与(.*?)不同',
                    r'对比(.*?)和(.*?)',
                    r'比较(.*?)和(.*?)',
                ],
                'description': '对比两种药材',
            },
            'herb_all_info': {
                'keywords': ['介绍', '信息', '详细', '是什么', '什么是', '说说'],
                'patterns': [
                    r'介绍(.*?)',
                    r'(.*?)的信息',
                    r'(.*?)是什么',
                    r'什么是(.*?)',
                    r'说说(.*?)',
                    r'(.*?)详细介绍',
                ],
                'description': '查询药材完整信息',
            },
        }

    def parse(self, text: str, entities: Dict[str, Any]) -> IntentResult:
        scores = {}
        matched_entities = {}

        for intent_name, intent_data in self.intent_patterns.items():
            score = self._calculate_intent_score(text, intent_data, entities)
            if score > 0:
                scores[intent_name] = score

        if not scores:
            herb_entities = entities.get('herbs', [])
            if herb_entities:
                return IntentResult(
                    intent='herb_all_info',
                    confidence=0.5,
                    entities={'herbs': herb_entities},
                    original_text=text,
                )
            else:
                return IntentResult(
                    intent='unknown',
                    confidence=0.0,
                    entities=entities,
                    original_text=text,
                )

        best_intent = max(scores.items(), key=lambda x: x[1])
        intent_name, confidence = best_intent

        confidence = min(confidence, 1.0)

        matched_entities = self._extract_intent_entities(text, intent_name, entities)

        return IntentResult(
            intent=intent_name,
            confidence=confidence,
            entities=matched_entities,
            original_text=text,
        )

    def _calculate_intent_score(
        self,
        text: str,
        intent_data: Dict[str, Any],
        entities: Dict[str, Any],
    ) -> float:
        score = 0.0

        keywords = intent_data.get('keywords', [])
        patterns = intent_data.get('patterns', [])

        for keyword in keywords:
            if keyword in text:
                score += 0.2
                break

        for pattern in patterns:
            try:
                if re.search(pattern, text):
                    score += 0.3
                    break
            except re.error:
                continue

        herbs = entities.get('herbs', [])
        diseases = entities.get('diseases', [])
        meridians = entities.get('meridians', [])
        tastes = entities.get('tastes', [])

        if herbs:
            score += 0.1 * len(herbs)
        if diseases:
            score += 0.1 * len(diseases)
        if meridians:
            score += 0.1 * len(meridians)
        if tastes:
            score += 0.1 * len(tastes)

        return score

    def _extract_intent_entities(
        self,
        text: str,
        intent: str,
        entities: Dict[str, Any],
    ) -> Dict[str, Any]:
        result = {}

        herb_entities = entities.get('herbs', [])
        disease_entities = entities.get('diseases', [])
        meridian_entities = entities.get('meridians', [])
        taste_entities = entities.get('tastes', [])

        if intent in ['herb_functions', 'herb_indications', 'herb_taste',
                      'herb_contraindications', 'herb_usage', 'herb_source',
                      'herb_incompatible', 'herb_all_info', 'recipe_containing_herb']:
            if herb_entities:
                result['herb'] = herb_entities[0]
                if len(herb_entities) > 1:
                    result['other_herbs'] = herb_entities[1:]

        elif intent == 'herbs_for_disease':
            if disease_entities:
                result['disease'] = disease_entities[0]
            else:
                keywords = ['治', '治疗', '用于', '主治']
                for keyword in keywords:
                    if keyword in text:
                        parts = text.split(keyword)
                        if len(parts) > 1:
                            disease_candidate = parts[1].strip()
                            if disease_candidate:
                                result['disease_keyword'] = disease_candidate
                                break

        elif intent == 'herbs_by_taste':
            if taste_entities:
                result['taste'] = taste_entities[0]

        elif intent == 'herbs_by_meridian':
            if meridian_entities:
                result['meridian'] = meridian_entities[0]

        elif intent == 'compare_herbs':
            if len(herb_entities) >= 2:
                result['herb1'] = herb_entities[0]
                result['herb2'] = herb_entities[1]
            elif len(herb_entities) == 1:
                result['herb1'] = herb_entities[0]
                result['herb2'] = self._find_second_herb(text, herb_entities[0])

        result['all_entities'] = entities
        return result

    def _find_second_herb(self, text: str, first_herb: str) -> Optional[str]:
        separators = ['和', '与', '跟', '及', '同']
        for sep in separators:
            if sep in text:
                parts = text.split(sep)
                for part in parts:
                    if first_herb not in part:
                        herb_candidate = part.strip()
                        if len(herb_candidate) >= 2:
                            return herb_candidate
        return None

    def get_intent_description(self, intent: str) -> str:
        if intent in self.intent_patterns:
            return self.intent_patterns[intent].get('description', '未知意图')
        elif intent == 'unknown':
            return '无法识别的意图'
        return '未知意图'

    def list_all_intents(self) -> Dict[str, str]:
        return {
            intent_name: data.get('description', '')
            for intent_name, data in self.intent_patterns.items()
        }
