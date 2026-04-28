from typing import Dict, Any, List, Optional
from dataclasses import dataclass
from loguru import logger

from .nlp_processor import NLPProcessor
from .intent_parser import IntentParser, IntentResult
from .cypher_generator import CypherGenerator, CypherQuery
from backend.knowledge_graph import GraphQuery


@dataclass
class QAResult:
    success: bool
    answer: str
    intent: str
    confidence: float
    entities: Dict[str, Any]
    raw_result: Optional[List[Dict[str, Any]]]
    graph_data: Optional[Dict[str, Any]]


class QASystem:
    def __init__(
        self,
        nlp_processor: Optional[NLPProcessor] = None,
        intent_parser: Optional[IntentParser] = None,
        cypher_generator: Optional[CypherGenerator] = None,
        graph_query: Optional[GraphQuery] = None,
    ):
        self.nlp_processor = nlp_processor or NLPProcessor()
        self.intent_parser = intent_parser or IntentParser()
        self.cypher_generator = cypher_generator or CypherGenerator()
        self.graph_query = graph_query or GraphQuery()

    def answer(self, question: str) -> QAResult:
        logger.info(f"收到问题: {question}")

        preprocessed = self.nlp_processor.preprocess_question(question)
        entities = preprocessed['entities']

        intent_result = self.intent_parser.parse(question, entities)
        logger.info(f"识别意图: {intent_result.intent}, 置信度: {intent_result.confidence}")

        cypher_query = self.cypher_generator.generate(intent_result)
        logger.info(f"生成Cypher查询: {cypher_query.description}")

        try:
            raw_results = self.graph_query.execute_custom_query(
                cypher_query.query,
                cypher_query.parameters,
            )

            answer = self._format_answer(
                intent_result.intent,
                raw_results,
                intent_result.entities,
            )

            graph_data = None
            if intent_result.intent in ['herb_all_info', 'herb_functions', 'herb_indications']:
                herb_name = intent_result.entities.get('herb', '')
                if herb_name:
                    graph_data = self.graph_query.get_herb_relationships(herb_name, depth=1)

            return QAResult(
                success=True,
                answer=answer,
                intent=intent_result.intent,
                confidence=intent_result.confidence,
                entities=intent_result.entities,
                raw_result=raw_results,
                graph_data=graph_data,
            )

        except Exception as e:
            logger.error(f"查询执行失败: {e}")
            return QAResult(
                success=False,
                answer=f"抱歉，查询过程中出现错误: {str(e)}",
                intent=intent_result.intent,
                confidence=intent_result.confidence,
                entities=intent_result.entities,
                raw_result=None,
                graph_data=None,
            )

    def _format_answer(
        self,
        intent: str,
        raw_results: List[Dict[str, Any]],
        entities: Dict[str, Any],
    ) -> str:
        if not raw_results:
            herb_name = entities.get('herb', '')
            disease_name = entities.get('disease', '')
            if herb_name:
                return f"抱歉，暂未找到关于「{herb_name}」的相关信息。"
            elif disease_name:
                return f"抱歉，暂未找到关于「{disease_name}」的相关信息。"
            return "抱歉，暂未找到相关信息。"

        if intent == 'herb_functions':
            return self._format_herb_functions(raw_results)

        elif intent == 'herb_indications':
            return self._format_herb_indications(raw_results)

        elif intent == 'herb_taste':
            return self._format_herb_taste(raw_results)

        elif intent == 'herb_contraindications':
            return self._format_herb_contraindications(raw_results)

        elif intent == 'herb_usage':
            return self._format_herb_usage(raw_results)

        elif intent == 'herb_source':
            return self._format_herb_source(raw_results)

        elif intent == 'herb_incompatible':
            return self._format_herb_incompatible(raw_results)

        elif intent == 'herbs_for_disease':
            return self._format_herbs_for_disease(raw_results, entities)

        elif intent == 'herbs_by_taste':
            return self._format_herbs_by_taste(raw_results, entities)

        elif intent == 'herbs_by_meridian':
            return self._format_herbs_by_meridian(raw_results, entities)

        elif intent == 'recipe_containing_herb':
            return self._format_recipe_containing_herb(raw_results, entities)

        elif intent == 'compare_herbs':
            return self._format_compare_herbs(raw_results, entities)

        elif intent == 'herb_all_info':
            return self._format_herb_all_info(raw_results)

        else:
            return self._format_general(raw_results)

    def _format_herb_functions(self, results: List[Dict[str, Any]]) -> str:
        if not results:
            return "未找到相关信息。"

        result = results[0]
        name = result.get('name', '')
        functions = result.get('functions', '暂无信息')
        indications = result.get('indications', '')

        answer = f"**{name}**的功效为：\n\n{functions}"
        if indications:
            answer += f"\n\n**主治：**\n{indications}"

        return answer

    def _format_herb_indications(self, results: List[Dict[str, Any]]) -> str:
        if not results:
            return "未找到相关信息。"

        result = results[0]
        name = result.get('name', '')
        indications = result.get('indications', '暂无信息')
        functions = result.get('functions', '')

        answer = f"**{name}**主要用于治疗：\n\n{indications}"
        if functions:
            answer += f"\n\n**功效：**\n{functions}"

        return answer

    def _format_herb_taste(self, results: List[Dict[str, Any]]) -> str:
        if not results:
            return "未找到相关信息。"

        result = results[0]
        name = result.get('name', '')
        taste = result.get('taste', '暂无信息')
        nature = result.get('nature', '')
        meridian = result.get('meridian', '')

        lines = [f"**{name}**的性味归经："]
        if taste:
            lines.append(f"\n**味：** {taste}")
        if nature:
            lines.append(f"\n**性：** {nature}")
        if meridian:
            lines.append(f"\n**归经：** {meridian}")

        return ''.join(lines)

    def _format_herb_contraindications(self, results: List[Dict[str, Any]]) -> str:
        if not results:
            return "未找到相关信息。"

        result = results[0]
        name = result.get('name', '')
        contraindications = result.get('contraindications', '暂无禁忌信息')
        incompatible = result.get('incompatible_herbs', [])

        lines = [f"**{name}**的禁忌：\n\n{contraindications}"]

        if incompatible:
            valid_incompatible = [i for i in incompatible if i.get('other')]
            if valid_incompatible:
                lines.append("\n\n**配伍禁忌（十八反/十九畏）：**")
                for item in valid_incompatible:
                    lines.append(f"\n- 与「{item['other']}」相克")
                    if item.get('description'):
                        lines.append(f"  说明：{item['description']}")

        return ''.join(lines)

    def _format_herb_usage(self, results: List[Dict[str, Any]]) -> str:
        if not results:
            return "未找到相关信息。"

        result = results[0]
        name = result.get('name', '')
        usage = result.get('usage_dosage', '暂无信息')
        contraindications = result.get('contraindications', '')

        lines = [f"**{name}**的用法用量：\n\n{usage}"]
        if contraindications:
            lines.append(f"\n\n**注意事项：**\n{contraindications}")

        return ''.join(lines)

    def _format_herb_source(self, results: List[Dict[str, Any]]) -> str:
        if not results:
            return "未找到相关信息。"

        result = results[0]
        name = result.get('name', '')
        source = result.get('source', '')
        habitat = result.get('habitat', '')
        collection = result.get('collection', '')
        processing = result.get('processing', '')

        lines = [f"**{name}**的来源信息："]
        if source:
            lines.append(f"\n**来源：** {source}")
        if habitat:
            lines.append(f"\n**产地：** {habitat}")
        if collection:
            lines.append(f"\n**采收：** {collection}")
        if processing:
            lines.append(f"\n**炮制：** {processing}")

        return ''.join(lines)

    def _format_herb_incompatible(self, results: List[Dict[str, Any]]) -> str:
        if not results:
            return "未找到相关信息。"

        herb_name = results[0].get('herb_name', '')
        incompatible_list = []

        for result in results:
            incompatible = result.get('incompatible_herb', '')
            if incompatible and incompatible != '暂无已知配伍禁忌':
                description = result.get('description', '')
                incompatible_list.append((incompatible, description))

        if not incompatible_list:
            return f"**{herb_name}**暂无已知的配伍禁忌。"

        lines = [f"**{herb_name}**的配伍禁忌：\n"]
        for herb, desc in incompatible_list:
            lines.append(f"\n- 与「{herb}」相克")
            if desc:
                lines.append(f"  说明：{desc}")

        return ''.join(lines)

    def _format_herbs_for_disease(
        self,
        results: List[Dict[str, Any]],
        entities: Dict[str, Any],
    ) -> str:
        if not results:
            disease = entities.get('disease', '') or entities.get('disease_keyword', '')
            return f"抱歉，暂未找到治疗「{disease}」的药材信息。"

        lines = ["以下是可用于治疗的药材：\n"]
        for i, result in enumerate(results, 1):
            name = result.get('herb_name', '')
            functions = result.get('functions', '')
            indications = result.get('indications', '')

            lines.append(f"\n{i}. **{name}**")
            if functions:
                lines.append(f"\n   功效：{functions}")
            if indications:
                lines.append(f"\n   主治：{indications}")

        return ''.join(lines)

    def _format_herbs_by_taste(
        self,
        results: List[Dict[str, Any]],
        entities: Dict[str, Any],
    ) -> str:
        if not results:
            taste = entities.get('taste', '')
            return f"抱歉，暂未找到性味为「{taste}」的药材。"

        taste = entities.get('taste', '')
        lines = [f"以下是性味包含「{taste}」的药材：\n"]

        for i, result in enumerate(results, 1):
            name = result.get('herb_name', '')
            taste_info = result.get('taste', '')
            nature = result.get('nature', '')
            functions = result.get('functions', '')

            lines.append(f"\n{i}. **{name}**")
            if taste_info:
                lines.append(f"\n   味：{taste_info}")
            if nature:
                lines.append(f"\n   性：{nature}")
            if functions:
                lines.append(f"\n   功效：{functions}")

        return ''.join(lines)

    def _format_herbs_by_meridian(
        self,
        results: List[Dict[str, Any]],
        entities: Dict[str, Any],
    ) -> str:
        if not results:
            meridian = entities.get('meridian', '')
            return f"抱歉，暂未找到归经为「{meridian}」的药材。"

        meridian = entities.get('meridian', '')
        lines = [f"以下是归经包含「{meridian}」的药材：\n"]

        for i, result in enumerate(results, 1):
            name = result.get('herb_name', '')
            meridian_info = result.get('meridian', '')
            functions = result.get('functions', '')

            lines.append(f"\n{i}. **{name}**")
            if meridian_info:
                lines.append(f"\n   归经：{meridian_info}")
            if functions:
                lines.append(f"\n   功效：{functions}")

        return ''.join(lines)

    def _format_recipe_containing_herb(
        self,
        results: List[Dict[str, Any]],
        entities: Dict[str, Any],
    ) -> str:
        if not results:
            herb = entities.get('herb', '')
            return f"抱歉，暂未找到包含「{herb}」的方剂。"

        herb = entities.get('herb', '')
        lines = [f"以下是包含「{herb}」的方剂：\n"]

        for i, result in enumerate(results, 1):
            name = result.get('recipe_name', '')
            functions = result.get('functions', '')
            indications = result.get('indications', '')
            dosage = result.get('dosage', '')

            lines.append(f"\n{i}. **{name}**")
            if dosage:
                lines.append(f"\n   用量：{dosage}")
            if functions:
                lines.append(f"\n   功效：{functions}")
            if indications:
                lines.append(f"\n   主治：{indications}")

        return ''.join(lines)

    def _format_compare_herbs(
        self,
        results: List[Dict[str, Any]],
        entities: Dict[str, Any],
    ) -> str:
        if not results:
            herb1 = entities.get('herb1', '')
            herb2 = entities.get('herb2', '')
            return f"抱歉，无法对比「{herb1}」和「{herb2}」的信息。"

        result = results[0]
        h1 = result.get('h1', {})
        h2 = result.get('h2', {})

        if h1 is None:
            return f"抱歉，未找到相关药材信息。"

        if h2 is None:
            lines = ["**药材信息：**\n"]
            lines.append(f"\n**名称：** {h1.get('name', '')}")
            lines.append(f"\n**性味：** {h1.get('taste', '')} {h1.get('nature', '')}")
            lines.append(f"\n**归经：** {h1.get('meridian', '')}")
            lines.append(f"\n**功效：** {h1.get('functions', '')}")
            lines.append(f"\n**主治：** {h1.get('indications', '')}")
            lines.append(f"\n**用法用量：** {h1.get('usage_dosage', '')}")
            return ''.join(lines)

        lines = ["**两种药材对比：**\n"]

        lines.append("\n| 属性 | ")
        lines.append(h1.get('name', '药材1'))
        lines.append(" | ")
        lines.append(h2.get('name', '药材2'))
        lines.append(" |")

        lines.append("\n|------|------|------|")

        compare_fields = [
            ('性味', 'taste', 'nature'),
            ('归经', 'meridian',),
            ('功效', 'functions',),
            ('主治', 'indications',),
            ('用法用量', 'usage_dosage',),
            ('禁忌', 'contraindications',),
        ]

        for label, *fields in compare_fields:
            val1_parts = [str(h1.get(f, '') or '') for f in fields]
            val2_parts = [str(h2.get(f, '') or '') for f in fields]
            val1 = ' '.join(val1_parts).strip() or '-'
            val2 = ' '.join(val2_parts).strip() or '-'

            lines.append(f"\n| **{label}** | {val1[:20]}... | {val2[:20]}... |")

        lines.append("\n\n**详细信息：**")

        for herb in [h1, h2]:
            name = herb.get('name', '')
            lines.append(f"\n\n**{name}：**")
            lines.append(f"\n- 性味：{herb.get('taste', '')} {herb.get('nature', '')}")
            lines.append(f"\n- 归经：{herb.get('meridian', '')}")
            lines.append(f"\n- 功效：{herb.get('functions', '')}")
            lines.append(f"\n- 主治：{herb.get('indications', '')}")

        return ''.join(lines)

    def _format_herb_all_info(self, results: List[Dict[str, Any]]) -> str:
        if not results:
            return "未找到相关药材信息。"

        result = results[0]
        name = result.get('name', '')

        lines = [f"**{name}**\n"]

        if result.get('pinyin'):
            lines.append(f"\n**拼音：** {result['pinyin']}")
        if result.get('alias'):
            lines.append(f"\n**别名：** {result['alias']}")

        lines.append("\n\n**【性味归经】**")
        lines.append(f"\n- 味：{result.get('taste', '')}")
        lines.append(f"\n- 性：{result.get('nature', '')}")
        lines.append(f"\n- 归经：{result.get('meridian', '')}")

        lines.append("\n\n**【功效】**")
        lines.append(f"\n{result.get('functions', '暂无信息')}")

        lines.append("\n\n**【主治】**")
        lines.append(f"\n{result.get('indications', '暂无信息')}")

        lines.append("\n\n**【用法用量】**")
        lines.append(f"\n{result.get('usage_dosage', '暂无信息')}")

        if result.get('contraindications'):
            lines.append("\n\n**【禁忌】**")
            lines.append(f"\n{result['contraindications']}")

        if result.get('source') or result.get('habitat'):
            lines.append("\n\n**【来源产地】**")
            if result.get('source'):
                lines.append(f"\n- 来源：{result['source']}")
            if result.get('habitat'):
                lines.append(f"\n- 产地：{result['habitat']}")

        return ''.join(lines)

    def _format_general(self, results: List[Dict[str, Any]]) -> str:
        if not results:
            return "未找到相关信息。"

        lines = ["查询结果：\n"]
        for i, result in enumerate(results, 1):
            name = result.get('name', '') or result.get('herb_name', '')
            functions = result.get('functions', '')
            if name:
                lines.append(f"\n{i}. **{name}**")
                if functions:
                    lines.append(f"\n   功效：{functions}")

        return ''.join(lines)


def answer_question(question: str) -> QAResult:
    qa_system = QASystem()
    return qa_system.answer(question)
