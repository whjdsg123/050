from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass
from loguru import logger

from backend.knowledge_graph import GraphQuery


@dataclass
class ComparisonResult:
    success: bool
    herbs: List[Dict[str, Any]]
    comparison_table: List[Dict[str, Any]]
    similarities: List[str]
    differences: List[str]
    raw_data: Dict[str, Any]


COMPARISON_FIELDS = [
    {
        'key': 'name',
        'label': '名称',
        'category': '基本信息',
    },
    {
        'key': 'pinyin',
        'label': '拼音',
        'category': '基本信息',
    },
    {
        'key': 'alias',
        'label': '别名',
        'category': '基本信息',
    },
    {
        'key': 'source',
        'label': '来源',
        'category': '基本信息',
    },
    {
        'key': 'habitat',
        'label': '产地',
        'category': '基本信息',
    },
    {
        'key': 'taste',
        'label': '味',
        'category': '性味归经',
    },
    {
        'key': 'nature',
        'label': '性',
        'category': '性味归经',
    },
    {
        'key': 'meridian',
        'label': '归经',
        'category': '性味归经',
    },
    {
        'key': 'functions',
        'label': '功效',
        'category': '功效主治',
    },
    {
        'key': 'indications',
        'label': '主治',
        'category': '功效主治',
    },
    {
        'key': 'usage_dosage',
        'label': '用法用量',
        'category': '使用信息',
    },
    {
        'key': 'contraindications',
        'label': '禁忌',
        'category': '使用信息',
    },
    {
        'key': 'chemical_components',
        'label': '化学成分',
        'category': '现代研究',
    },
    {
        'key': 'pharmacological_actions',
        'label': '药理作用',
        'category': '现代研究',
    },
    {
        'key': 'clinical_application',
        'label': '临床应用',
        'category': '现代研究',
    },
]


class HerbComparison:
    def __init__(self, graph_query: Optional[GraphQuery] = None):
        self.graph_query = graph_query or GraphQuery()
        self.comparison_fields = COMPARISON_FIELDS

    def compare(self, herb_names: List[str]) -> ComparisonResult:
        if len(herb_names) < 2:
            return ComparisonResult(
                success=False,
                herbs=[],
                comparison_table=[],
                similarities=[],
                differences=[],
                raw_data={},
            )

        herbs_data = []
        missing_herbs = []

        for name in herb_names:
            herb = self.graph_query.get_herb_by_name(name)
            if herb:
                herbs_data.append(herb)
            else:
                missing_herbs.append(name)

        if missing_herbs:
            logger.warning(f"未找到以下药材: {missing_herbs}")

        if len(herbs_data) < 2:
            return ComparisonResult(
                success=False,
                herbs=herbs_data,
                comparison_table=[],
                similarities=['找到的药材不足2个，无法对比'],
                differences=[],
                raw_data={'missing_herbs': missing_herbs},
            )

        comparison_table = self._build_comparison_table(herbs_data, herb_names)
        similarities = self._find_similarities(herbs_data)
        differences = self._find_differences(herbs_data)

        return ComparisonResult(
            success=True,
            herbs=herbs_data,
            comparison_table=comparison_table,
            similarities=similarities,
            differences=differences,
            raw_data={
                'herb_names': herb_names,
                'herbs_data': herbs_data,
                'missing_herbs': missing_herbs,
            },
        )

    def _build_comparison_table(
        self,
        herbs_data: List[Dict[str, Any]],
        herb_names: List[str],
    ) -> List[Dict[str, Any]]:
        table = []

        for field_info in self.comparison_fields:
            field_key = field_info['key']
            field_label = field_info['label']
            category = field_info['category']

            row = {
                'field': field_key,
                'label': field_label,
                'category': category,
                'values': [],
                'is_same': False,
            }

            values = []
            for herb in herbs_data:
                value = herb.get(field_key, '') or ''
                if isinstance(value, str):
                    value = value.strip()
                values.append(value)
                row['values'].append({
                    'herb_name': herb.get('name', ''),
                    'value': value,
                })

            non_empty_values = [v for v in values if v]
            if len(non_empty_values) >= 2:
                row['is_same'] = all(v == non_empty_values[0] for v in non_empty_values)
            else:
                row['is_same'] = len(non_empty_values) == 0

            table.append(row)

        return table

    def _find_similarities(self, herbs_data: List[Dict[str, Any]]) -> List[str]:
        similarities = []

        taste_values = [h.get('taste', '') or '' for h in herbs_data]
        non_empty_taste = [t for t in taste_values if t]
        if len(non_empty_taste) >= 2:
            if all(t == non_empty_taste[0] for t in non_empty_taste):
                similarities.append(f"味相同：{non_empty_taste[0]}")

        nature_values = [h.get('nature', '') or '' for h in herbs_data]
        non_empty_nature = [n for n in nature_values if n]
        if len(non_empty_nature) >= 2:
            if all(n == non_empty_nature[0] for n in non_empty_nature):
                similarities.append(f"性相同：{non_empty_nature[0]}")

        meridian_values = [h.get('meridian', '') or '' for h in herbs_data]
        common_meridians = self._find_common_items(meridian_values)
        if common_meridians:
            similarities.append(f"共同归经：{'、'.join(common_meridians)}")

        functions_values = [h.get('functions', '') or '' for h in herbs_data]
        common_functions = self._find_common_phrases(functions_values)
        if common_functions:
            similarities.append(f"相似功效：{'、'.join(common_functions[:3])}")

        return similarities

    def _find_differences(self, herbs_data: List[Dict[str, Any]]) -> List[str]:
        differences = []

        taste_values = [h.get('taste', '') or '' for h in herbs_data]
        non_empty_taste = [t for t in taste_values if t]
        if len(non_empty_taste) >= 2 and not all(t == non_empty_taste[0] for t in non_empty_taste):
            diff_parts = []
            for i, herb in enumerate(herbs_data):
                name = herb.get('name', f'药材{i+1}')
                taste = herb.get('taste', '暂无')
                diff_parts.append(f"{name}：{taste}")
            differences.append(f"味不同：{'；'.join(diff_parts)}")

        nature_values = [h.get('nature', '') or '' for h in herbs_data]
        non_empty_nature = [n for n in nature_values if n]
        if len(non_empty_nature) >= 2 and not all(n == non_empty_nature[0] for n in non_empty_nature):
            diff_parts = []
            for i, herb in enumerate(herbs_data):
                name = herb.get('name', f'药材{i+1}')
                nature = herb.get('nature', '暂无')
                diff_parts.append(f"{name}：{nature}")
            differences.append(f"性不同：{'；'.join(diff_parts)}")

        usage_values = [h.get('usage_dosage', '') or '' for h in herbs_data]
        if any('g' in u or '克' in u for u in usage_values):
            diff_parts = []
            for i, herb in enumerate(herbs_data):
                name = herb.get('name', f'药材{i+1}')
                usage = herb.get('usage_dosage', '暂无')
                if 'g' in usage or '克' in usage:
                    diff_parts.append(f"{name}：{usage}")
            if diff_parts:
                differences.append(f"用量：{'；'.join(diff_parts)}")

        return differences

    def _find_common_items(self, values: List[str]) -> List[str]:
        if len(values) < 2:
            return []

        def extract_items(text: str) -> List[str]:
            separators = ['、', '，', ',', ' ', '；', ';']
            for sep in separators:
                text = text.replace(sep, '|')
            items = [item.strip() for item in text.split('|') if item.strip()]
            return items

        all_sets = []
        for val in values:
            items = extract_items(val)
            if items:
                all_sets.append(set(items))

        if len(all_sets) < 2:
            return []

        common = set.intersection(*all_sets)
        return sorted(common)

    def _find_common_phrases(self, values: List[str], min_length: int = 4) -> List[str]:
        if len(values) < 2:
            return []

        keywords = ['补血', '活血', '补气', '益气', '清热', '解毒', '祛风', '散寒',
                    '温阳', '滋阴', '补肾', '健脾', '润肺', '养心', '平肝', '疏肝',
                    '安神', '止痛', '止咳', '平喘', '利水', '通便', '调经', '止带',
                    '发表', '利湿', '化痰', '开窍', '息风', '通络', '消积', '杀虫']

        common_phrases = []
        for keyword in keywords:
            found_in_all = True
            for val in values:
                if keyword not in val:
                    found_in_all = False
                    break
            if found_in_all:
                common_phrases.append(keyword)

        return common_phrases

    def format_table_markdown(self, result: ComparisonResult) -> str:
        if not result.success:
            return "对比失败，未找到足够的药材信息。"

        if len(result.herbs) < 2:
            return "找到的药材不足2个，无法对比。"

        herbs = result.herbs
        header = "| 属性 | " + " | ".join([h.get('name', '') for h in herbs]) + " |"
        separator = "|------|" + "|".join(["------" for _ in herbs]) + "|"

        lines = ["**药材对比表**\n", header, separator]

        current_category = None
        for row in result.comparison_table:
            if row['category'] != current_category:
                current_category = row['category']
                lines.append(f"\n| **{current_category}** |")
                lines.append("|" + "|".join(["---" for _ in range(len(herbs) + 1)]) + "|")

            values_str = " | ".join([v['value'] or '-' for v in row['values']])
            mark = "✓" if row['is_same'] else ""
            lines.append(f"| {row['label']}{mark} | {values_str} |")

        if result.similarities:
            lines.append("\n\n**相同点：**")
            for sim in result.similarities:
                lines.append(f"\n- {sim}")

        if result.differences:
            lines.append("\n\n**不同点：**")
            for diff in result.differences:
                lines.append(f"\n- {diff}")

        return ''.join(lines)

    def format_table_json(self, result: ComparisonResult) -> Dict[str, Any]:
        if not result.success:
            return {
                'success': False,
                'message': '对比失败，未找到足够的药材信息。',
            }

        categories = {}
        for row in result.comparison_table:
            cat = row['category']
            if cat not in categories:
                categories[cat] = []
            categories[cat].append(row)

        return {
            'success': True,
            'herbs': [
                {
                    'name': h.get('name', ''),
                    'pinyin': h.get('pinyin', ''),
                    'alias': h.get('alias', ''),
                } for h in result.herbs
            ],
            'categories': categories,
            'similarities': result.similarities,
            'differences': result.differences,
        }


def compare_herbs(herb_names: List[str]) -> ComparisonResult:
    comparison = HerbComparison()
    return comparison.compare(herb_names)
