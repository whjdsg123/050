import re
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional

from itemadapter import ItemAdapter
from loguru import logger

from config import config


class HerbPipeline:
    def __init__(self):
        self.output_dir = Path(config.crawler.output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.herbs_file = self.output_dir / "herbs.jsonl"
        self.diseases_file = self.output_dir / "diseases.jsonl"
        self.recipes_file = self.output_dir / "recipes.jsonl"

    def process_item(self, item, spider):
        adapter = ItemAdapter(item)
        cleaned_item = self._clean_item(dict(adapter))

        item_type = self._get_item_type(item)
        if item_type == "herb":
            self._append_to_file(self.herbs_file, cleaned_item)
        elif item_type == "disease":
            self._append_to_file(self.diseases_file, cleaned_item)
        elif item_type == "recipe":
            self._append_to_file(self.recipes_file, cleaned_item)

        return item

    def _get_item_type(self, item) -> str:
        class_name = type(item).__name__
        if "Herb" in class_name:
            return "herb"
        elif "Disease" in class_name:
            return "disease"
        elif "Recipe" in class_name:
            return "recipe"
        return "unknown"

    def _clean_item(self, item: Dict[str, Any]) -> Dict[str, Any]:
        cleaned = {}
        for key, value in item.items():
            if value is None:
                cleaned[key] = ""
            elif isinstance(value, str):
                cleaned[key] = self._clean_text(value)
            else:
                cleaned[key] = value
        return cleaned

    def _clean_text(self, text: str) -> str:
        if not text:
            return ""
        text = re.sub(r'\s+', ' ', text)
        text = re.sub(r'[\r\n\t]+', ' ', text)
        text = text.strip()
        return text

    def _append_to_file(self, file_path: Path, data: Dict[str, Any]):
        with open(file_path, 'a', encoding='utf-8') as f:
            f.write(json.dumps(data, ensure_ascii=False) + '\n')

    def close_spider(self, spider):
        logger.info(f"爬虫完成，数据已保存至: {self.output_dir}")


class Neo4jPipeline:
    def __init__(self):
        self.driver = None
        try:
            from neo4j import GraphDatabase

            neo4j_config = config.neo4j
            self.driver = GraphDatabase.driver(
                neo4j_config.uri,
                auth=(neo4j_config.user, neo4j_config.password),
                max_connection_pool_size=neo4j_config.max_connection_pool_size,
                connection_timeout=neo4j_config.connection_timeout,
            )
            logger.info("Neo4j连接成功")
        except Exception as e:
            logger.warning(f"无法连接Neo4j: {e}，数据将不存入图谱")

    def process_item(self, item, spider):
        if not self.driver:
            return item

        adapter = ItemAdapter(item)
        item_dict = dict(adapter)

        try:
            with self.driver.session() as session:
                item_type = self._get_item_type(item)
                if item_type == "herb":
                    session.execute_write(self._create_herb_node, item_dict)
                elif item_type == "disease":
                    session.execute_write(self._create_disease_node, item_dict)
                elif item_type == "recipe":
                    session.execute_write(self._create_recipe_node, item_dict)

        except Exception as e:
            logger.error(f"保存到Neo4j失败: {e}")

        return item

    def _get_item_type(self, item) -> str:
        class_name = type(item).__name__
        if "Herb" in class_name:
            return "herb"
        elif "Disease" in class_name:
            return "disease"
        elif "Recipe" in class_name:
            return "recipe"
        return "unknown"

    @staticmethod
    def _create_herb_node(tx, data: Dict[str, Any]):
        name = data.get('name', '')
        if not name:
            return

        query = """
        MERGE (h:Herb {name: $name})
        SET h.pinyin = $pinyin,
            h.latin_name = $latin_name,
            h.alias = $alias,
            h.source = $source,
            h.habitat = $habitat,
            h.collection = $collection,
            h.processing = $processing,
            h.shape = $shape,
            h.taste = $taste,
            h.nature = $nature,
            h.meridian = $meridian,
            h.functions = $functions,
            h.indications = $indications,
            h.usage_dosage = $usage_dosage,
            h.contraindications = $contraindications,
            h.prescription = $prescription,
            h.chemical_components = $chemical_components,
            h.pharmacological_actions = $pharmacological_actions,
            h.clinical_application = $clinical_application,
            h.source_url = $source_url,
            h.updated_at = datetime()
        """

        tx.run(query,
               name=name,
               pinyin=data.get('pinyin', ''),
               latin_name=data.get('latin_name', ''),
               alias=data.get('alias', ''),
               source=data.get('source', ''),
               habitat=data.get('habitat', ''),
               collection=data.get('collection', ''),
               processing=data.get('processing', ''),
               shape=data.get('shape', ''),
               taste=data.get('taste', ''),
               nature=data.get('nature', ''),
               meridian=data.get('meridian', ''),
               functions=data.get('functions', ''),
               indications=data.get('indications', ''),
               usage_dosage=data.get('usage_dosage', ''),
               contraindications=data.get('contraindications', ''),
               prescription=data.get('prescription', ''),
               chemical_components=data.get('chemical_components', ''),
               pharmacological_actions=data.get('pharmacological_actions', ''),
               clinical_application=data.get('clinical_application', ''),
               source_url=data.get('source_url', ''),
               )

        if data.get('indications'):
            indications = data['indications']
            disease_patterns = ['主治', '治疗', '用于']
            for pattern in disease_patterns:
                if pattern in indications:
                    disease_part = indications.split(pattern)[1] if pattern in indications else indications
                    diseases = [d.strip() for d in re.split(r'[、，。；]', disease_part) if len(d.strip()) > 1]
                    for disease in diseases[:5]:
                        if disease:
                            tx.run("""
                                MERGE (d:Disease {name: $disease})
                                MERGE (h:Herb {name: $name})
                                MERGE (h)-[r:TREATS]->(d)
                                SET r.source = 'crawler', r.updated_at = datetime()
                            """, name=name, disease=disease)
                            break

    @staticmethod
    def _create_disease_node(tx, data: Dict[str, Any]):
        name = data.get('name', '')
        if not name:
            return

        query = """
        MERGE (d:Disease {name: $name})
        SET d.alias = $alias,
            d.description = $description,
            d.symptoms = $symptoms,
            d.causes = $causes,
            d.related_herbs = $related_herbs,
            d.related_recipes = $related_recipes,
            d.source_url = $source_url,
            d.updated_at = datetime()
        """

        tx.run(query,
               name=name,
               alias=data.get('alias', ''),
               description=data.get('description', ''),
               symptoms=data.get('symptoms', ''),
               causes=data.get('causes', ''),
               related_herbs=data.get('related_herbs', ''),
               related_recipes=data.get('related_recipes', ''),
               source_url=data.get('source_url', ''),
               )

    @staticmethod
    def _create_recipe_node(tx, data: Dict[str, Any]):
        name = data.get('name', '')
        if not name:
            return

        query = """
        MERGE (r:Recipe {name: $name})
        SET r.alias = $alias,
            r.composition = $composition,
            r.preparation = $preparation,
            r.usage = $usage,
            r.functions = $functions,
            r.indications = $indications,
            r.contraindications = $contraindications,
            r.modifications = $modifications,
            r.source_url = $source_url,
            r.updated_at = datetime()
        """

        tx.run(query,
               name=name,
               alias=data.get('alias', ''),
               composition=data.get('composition', ''),
               preparation=data.get('preparation', ''),
               usage=data.get('usage', ''),
               functions=data.get('functions', ''),
               indications=data.get('indications', ''),
               contraindications=data.get('contraindications', ''),
               modifications=data.get('modifications', ''),
               source_url=data.get('source_url', ''),
               )

        if data.get('composition'):
            composition = data['composition']
            herb_patterns = ['组成：', '组成:', '配方：', '配方:']
            herb_names = []

            for pattern in herb_patterns:
                if pattern in composition:
                    herb_part = composition.split(pattern)[1] if pattern in composition else composition
                    herb_names = [h.strip() for h in re.split(r'[、，。；\s]', herb_part) if len(h.strip()) >= 2]
                    break

            for herb_name in herb_names[:20]:
                if herb_name and len(herb_name) >= 2:
                    tx.run("""
                        MERGE (h:Herb {name: $herb_name})
                        MERGE (r:Recipe {name: $recipe_name})
                        MERGE (r)-[rel:CONTAINS]->(h)
                        SET rel.source = 'crawler', rel.updated_at = datetime()
                    """, herb_name=herb_name, recipe_name=name)

    def close_spider(self, spider):
        if self.driver:
            self.driver.close()
            logger.info("Neo4j连接已关闭")
