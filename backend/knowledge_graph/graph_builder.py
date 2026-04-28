from typing import Dict, Any, List, Optional
from loguru import logger

from .connection import Neo4jConnection, get_connection


class GraphBuilder:
    def __init__(self, connection: Optional[Neo4jConnection] = None):
        self.conn = connection or get_connection()

    def create_constraints(self):
        constraints = [
            "CREATE CONSTRAINT herb_name_unique IF NOT EXISTS FOR (h:Herb) REQUIRE h.name IS UNIQUE",
            "CREATE CONSTRAINT disease_name_unique IF NOT EXISTS FOR (d:Disease) REQUIRE d.name IS UNIQUE",
            "CREATE CONSTRAINT recipe_name_unique IF NOT EXISTS FOR (r:Recipe) REQUIRE r.name IS UNIQUE",
        ]

        for constraint in constraints:
            try:
                self.conn.execute_write(constraint)
                logger.info(f"创建约束成功: {constraint}")
            except Exception as e:
                logger.warning(f"创建约束可能已存在: {e}")

        indexes = [
            "CREATE INDEX herb_functions_idx IF NOT EXISTS FOR (h:Herb) ON (h.functions)",
            "CREATE INDEX herb_indications_idx IF NOT EXISTS FOR (h:Herb) ON (h.indications)",
            "CREATE INDEX disease_symptoms_idx IF NOT EXISTS FOR (d:Disease) ON (d.symptoms)",
        ]

        for index in indexes:
            try:
                self.conn.execute_write(index)
                logger.info(f"创建索引成功: {index}")
            except Exception as e:
                logger.warning(f"创建索引可能已存在: {e}")

    def create_herb_node(self, data: Dict[str, Any]) -> Dict[str, Any]:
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
            h.chemical_components = $chemical_components,
            h.pharmacological_actions = $pharmacological_actions,
            h.clinical_application = $clinical_application,
            h.updated_at = datetime()
        RETURN h
        """

        params = {
            'name': data.get('name', ''),
            'pinyin': data.get('pinyin', ''),
            'latin_name': data.get('latin_name', ''),
            'alias': data.get('alias', ''),
            'source': data.get('source', ''),
            'habitat': data.get('habitat', ''),
            'collection': data.get('collection', ''),
            'processing': data.get('processing', ''),
            'shape': data.get('shape', ''),
            'taste': data.get('taste', ''),
            'nature': data.get('nature', ''),
            'meridian': data.get('meridian', ''),
            'functions': data.get('functions', ''),
            'indications': data.get('indications', ''),
            'usage_dosage': data.get('usage_dosage', ''),
            'contraindications': data.get('contraindications', ''),
            'chemical_components': data.get('chemical_components', ''),
            'pharmacological_actions': data.get('pharmacological_actions', ''),
            'clinical_application': data.get('clinical_application', ''),
        }

        result = self.conn.execute_write(query, params)
        logger.info(f"创建/更新药材节点: {data.get('name')}")

        if result:
            return dict(result[0]['h'])
        return {}

    def create_disease_node(self, data: Dict[str, Any]) -> Dict[str, Any]:
        query = """
        MERGE (d:Disease {name: $name})
        SET d.alias = $alias,
            d.description = $description,
            d.symptoms = $symptoms,
            d.causes = $causes,
            d.updated_at = datetime()
        RETURN d
        """

        params = {
            'name': data.get('name', ''),
            'alias': data.get('alias', ''),
            'description': data.get('description', ''),
            'symptoms': data.get('symptoms', ''),
            'causes': data.get('causes', ''),
        }

        result = self.conn.execute_write(query, params)
        logger.info(f"创建/更新病症节点: {data.get('name')}")

        if result:
            return dict(result[0]['d'])
        return {}

    def create_recipe_node(self, data: Dict[str, Any]) -> Dict[str, Any]:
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
            r.updated_at = datetime()
        RETURN r
        """

        params = {
            'name': data.get('name', ''),
            'alias': data.get('alias', ''),
            'composition': data.get('composition', ''),
            'preparation': data.get('preparation', ''),
            'usage': data.get('usage', ''),
            'functions': data.get('functions', ''),
            'indications': data.get('indications', ''),
            'contraindications': data.get('contraindications', ''),
            'modifications': data.get('modifications', ''),
        }

        result = self.conn.execute_write(query, params)
        logger.info(f"创建/更新方剂节点: {data.get('name')}")

        if result:
            return dict(result[0]['r'])
        return {}

    def create_treats_relationship(
        self,
        herb_name: str,
        disease_name: str,
        properties: Optional[Dict[str, Any]] = None,
    ):
        query = """
        MATCH (h:Herb {name: $herb_name})
        MATCH (d:Disease {name: $disease_name})
        MERGE (h)-[r:TREATS]->(d)
        SET r.source = $source,
            r.updated_at = datetime()
        RETURN type(r) as rel_type
        """

        params = {
            'herb_name': herb_name,
            'disease_name': disease_name,
            'source': (properties or {}).get('source', 'manual'),
        }

        self.conn.execute_write(query, params)
        logger.debug(f"创建关系: {herb_name} -[TREATS]-> {disease_name}")

    def create_contains_relationship(
        self,
        recipe_name: str,
        herb_name: str,
        properties: Optional[Dict[str, Any]] = None,
    ):
        query = """
        MATCH (r:Recipe {name: $recipe_name})
        MATCH (h:Herb {name: $herb_name})
        MERGE (r)-[rel:CONTAINS]->(h)
        SET rel.source = $source,
            rel.dosage = $dosage,
            rel.updated_at = datetime()
        RETURN type(rel) as rel_type
        """

        params = {
            'recipe_name': recipe_name,
            'herb_name': herb_name,
            'source': (properties or {}).get('source', 'manual'),
            'dosage': (properties or {}).get('dosage', ''),
        }

        self.conn.execute_write(query, params)
        logger.debug(f"创建关系: {recipe_name} -[CONTAINS]-> {herb_name}")

    def create_incompatible_relationship(
        self,
        herb1_name: str,
        herb2_name: str,
        properties: Optional[Dict[str, Any]] = None,
    ):
        query = """
        MATCH (h1:Herb {name: $herb1_name})
        MATCH (h2:Herb {name: $herb2_name})
        MERGE (h1)-[r:INCOMPATIBLE]-(h2)
        SET r.source = $source,
            r.description = $description,
            r.updated_at = datetime()
        RETURN type(r) as rel_type
        """

        params = {
            'herb1_name': herb1_name,
            'herb2_name': herb2_name,
            'source': (properties or {}).get('source', 'manual'),
            'description': (properties or {}).get('description', '配伍禁忌'),
        }

        self.conn.execute_write(query, params)
        logger.debug(f"创建关系: {herb1_name} -[INCOMPATIBLE]- {herb2_name}")

    def batch_create_herbs(self, herbs: List[Dict[str, Any]]) -> int:
        count = 0
        for herb in herbs:
            if herb.get('name'):
                self.create_herb_node(herb)
                count += 1
        logger.info(f"批量创建 {count} 个药材节点")
        return count

    def batch_create_diseases(self, diseases: List[Dict[str, Any]]) -> int:
        count = 0
        for disease in diseases:
            if disease.get('name'):
                self.create_disease_node(disease)
                count += 1
        logger.info(f"批量创建 {count} 个病症节点")
        return count

    def batch_create_recipes(self, recipes: List[Dict[str, Any]]) -> int:
        count = 0
        for recipe in recipes:
            if recipe.get('name'):
                self.create_recipe_node(recipe)
                count += 1
        logger.info(f"批量创建 {count} 个方剂节点")
        return count

    def clear_graph(self, confirm: bool = False):
        if not confirm:
            raise ValueError("需要确认才能清空图谱，请设置 confirm=True")

        queries = [
            "MATCH (n) DETACH DELETE n",
            "DROP CONSTRAINT herb_name_unique IF EXISTS",
            "DROP CONSTRAINT disease_name_unique IF EXISTS",
            "DROP CONSTRAINT recipe_name_unique IF EXISTS",
        ]

        for query in queries:
            try:
                self.conn.execute_write(query)
            except Exception as e:
                logger.warning(f"执行查询失败: {query}, 错误: {e}")

        logger.info("图谱已清空")

    def get_node_count(self, label: Optional[str] = None) -> int:
        if label:
            query = f"MATCH (n:{label}) RETURN count(n) as count"
        else:
            query = "MATCH (n) RETURN count(n) as count"

        result = self.conn.execute_read(query)
        if result:
            return result[0]['count']
        return 0

    def get_relationship_count(self, rel_type: Optional[str] = None) -> int:
        if rel_type:
            query = f"MATCH ()-[r:{rel_type}]->() RETURN count(r) as count"
        else:
            query = "MATCH ()-[r]->() RETURN count(r) as count"

        result = self.conn.execute_read(query)
        if result:
            return result[0]['count']
        return 0

    def get_graph_stats(self) -> Dict[str, int]:
        return {
            'herbs': self.get_node_count('Herb'),
            'diseases': self.get_node_count('Disease'),
            'recipes': self.get_node_count('Recipe'),
            'treats_rels': self.get_relationship_count('TREATS'),
            'contains_rels': self.get_relationship_count('CONTAINS'),
            'incompatible_rels': self.get_relationship_count('INCOMPATIBLE'),
            'total_nodes': self.get_node_count(),
            'total_relationships': self.get_relationship_count(),
        }
