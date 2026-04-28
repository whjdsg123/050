from typing import Dict, Any, List, Optional, Tuple
from loguru import logger

from .connection import Neo4jConnection, get_connection


class GraphQuery:
    def __init__(self, connection: Optional[Neo4jConnection] = None):
        self.conn = connection or get_connection()

    def get_herb_by_name(self, name: str) -> Optional[Dict[str, Any]]:
        query = """
        MATCH (h:Herb {name: $name})
        RETURN h
        """

        result = self.conn.execute_read(query, {'name': name})
        if result:
            return dict(result[0]['h'])
        return None

    def get_herb_by_name_fuzzy(self, keyword: str, limit: int = 10) -> List[Dict[str, Any]]:
        query = """
        MATCH (h:Herb)
        WHERE h.name CONTAINS $keyword
            OR h.alias CONTAINS $keyword
        RETURN h
        LIMIT $limit
        """

        result = self.conn.execute_read(query, {'keyword': keyword, 'limit': limit})
        return [dict(record['h']) for record in result]

    def get_disease_by_name(self, name: str) -> Optional[Dict[str, Any]]:
        query = """
        MATCH (d:Disease {name: $name})
        RETURN d
        """

        result = self.conn.execute_read(query, {'name': name})
        if result:
            return dict(result[0]['d'])
        return None

    def get_recipe_by_name(self, name: str) -> Optional[Dict[str, Any]]:
        query = """
        MATCH (r:Recipe {name: $name})
        RETURN r
        """

        result = self.conn.execute_read(query, {'name': name})
        if result:
            return dict(result[0]['r'])
        return None

    def get_herb_functions(self, name: str) -> List[str]:
        herb = self.get_herb_by_name(name)
        if herb and 'functions' in herb:
            functions_text = herb['functions']
            functions = [f.strip() for f in functions_text.split('、') if f.strip()]
            return functions
        return []

    def get_herb_indications(self, name: str) -> List[str]:
        herb = self.get_herb_by_name(name)
        if herb and 'indications' in herb:
            indications_text = herb['indications']
            indications = [d.strip() for d in indications_text.split('、') if d.strip()]
            return indications
        return []

    def get_herb_tastes(self, name: str) -> Dict[str, Any]:
        herb = self.get_herb_by_name(name)
        if herb:
            return {
                'taste': herb.get('taste', ''),
                'nature': herb.get('nature', ''),
                'meridian': herb.get('meridian', ''),
            }
        return {}

    def get_herb_contraindications(self, name: str) -> str:
        herb = self.get_herb_by_name(name)
        if herb and 'contraindications' in herb:
            return herb['contraindications']
        return ''

    def get_herbs_treating_disease(self, disease_name: str, limit: int = 20) -> List[Dict[str, Any]]:
        query = """
        MATCH (h:Herb)-[r:TREATS]->(d:Disease)
        WHERE d.name CONTAINS $disease_name
        RETURN h.name AS name, h.functions AS functions, h.indications AS indications
        LIMIT $limit
        """

        result = self.conn.execute_read(
            query,
            {'disease_name': disease_name, 'limit': limit}
        )
        return [dict(record) for record in result]

    def get_herbs_by_taste(self, taste: str, limit: int = 20) -> List[Dict[str, Any]]:
        query = """
        MATCH (h:Herb)
        WHERE h.taste CONTAINS $taste OR h.nature CONTAINS $taste
        RETURN h.name AS name, h.taste AS taste, h.nature AS nature, h.functions AS functions
        LIMIT $limit
        """

        result = self.conn.execute_read(
            query,
            {'taste': taste, 'limit': limit}
        )
        return [dict(record) for record in result]

    def get_herbs_by_meridian(self, meridian: str, limit: int = 20) -> List[Dict[str, Any]]:
        query = """
        MATCH (h:Herb)
        WHERE h.meridian CONTAINS $meridian
        RETURN h.name AS name, h.meridian AS meridian, h.functions AS functions
        LIMIT $limit
        """

        result = self.conn.execute_read(
            query,
            {'meridian': meridian, 'limit': limit}
        )
        return [dict(record) for record in result]

    def get_recipes_containing_herb(self, herb_name: str, limit: int = 20) -> List[Dict[str, Any]]:
        query = """
        MATCH (r:Recipe)-[c:CONTAINS]->(h:Herb)
        WHERE h.name CONTAINS $herb_name
        RETURN r.name AS recipe_name, r.functions AS functions, r.indications AS indications, c.dosage AS dosage
        LIMIT $limit
        """

        result = self.conn.execute_read(
            query,
            {'herb_name': herb_name, 'limit': limit}
        )
        return [dict(record) for record in result]

    def get_incompatible_herbs(self, herb_name: str) -> List[Dict[str, Any]]:
        query = """
        MATCH (h1:Herb)-[r:INCOMPATIBLE]-(h2:Herb)
        WHERE h1.name = $herb_name
        RETURN h2.name AS incompatible_herb, r.description AS description
        """

        result = self.conn.execute_read(query, {'herb_name': herb_name})
        return [dict(record) for record in result]

    def get_herb_relationships(self, name: str, depth: int = 2) -> Dict[str, Any]:
        query = """
        MATCH path = (h:Herb {name: $name})-[*1..$depth]-()
        WHERE ALL(node IN nodes(path) WHERE node:Herb OR node:Disease OR node:Recipe)
        RETURN nodes(path) AS nodes, relationships(path) AS relationships
        LIMIT 50
        """

        result = self.conn.execute_read(
            query,
            {'name': name, 'depth': depth}
        )

        nodes = []
        relationships = []
        node_ids = set()

        for record in result:
            for node in record['nodes']:
                node_dict = dict(node)
                node_id = element_id(node)
                if node_id not in node_ids:
                    node_ids.add(node_id)
                    labels = list(node.labels)
                    nodes.append({
                        'id': node_id,
                        'label': labels[0] if labels else 'Unknown',
                        'name': node_dict.get('name', ''),
                        'properties': node_dict,
                    })

            for rel in record['relationships']:
                start_id = element_id(rel.start_node)
                end_id = element_id(rel.end_node)
                relationships.append({
                    'start': start_id,
                    'end': end_id,
                    'type': type(rel).__name__,
                    'properties': dict(rel),
                })

        return {
            'nodes': nodes,
            'relationships': relationships,
        }

    def search_herbs(self, keyword: str, limit: int = 20) -> List[Dict[str, Any]]:
        query = """
        MATCH (h:Herb)
        WHERE h.name CONTAINS $keyword
            OR h.alias CONTAINS $keyword
            OR h.functions CONTAINS $keyword
            OR h.indications CONTAINS $keyword
        RETURN h
        LIMIT $limit
        """

        result = self.conn.execute_read(
            query,
            {'keyword': keyword, 'limit': limit}
        )
        return [dict(record['h']) for record in result]

    def compare_herbs(self, names: List[str]) -> List[Dict[str, Any]]:
        results = []
        for name in names:
            herb = self.get_herb_by_name(name)
            if herb:
                results.append(herb)
        return results

    def get_all_herbs(self, limit: int = 100) -> List[Dict[str, Any]]:
        query = """
        MATCH (h:Herb)
        RETURN h
        ORDER BY h.name
        LIMIT $limit
        """

        result = self.conn.execute_read(query, {'limit': limit})
        return [dict(record['h']) for record in result]

    def get_all_diseases(self, limit: int = 100) -> List[Dict[str, Any]]:
        query = """
        MATCH (d:Disease)
        RETURN d
        ORDER BY d.name
        LIMIT $limit
        """

        result = self.conn.execute_read(query, {'limit': limit})
        return [dict(record['d']) for record in result]

    def get_all_recipes(self, limit: int = 100) -> List[Dict[str, Any]]:
        query = """
        MATCH (r:Recipe)
        RETURN r
        ORDER BY r.name
        LIMIT $limit
        """

        result = self.conn.execute_read(query, {'limit': limit})
        return [dict(record['r']) for record in result]

    def execute_custom_query(
        self,
        query: str,
        parameters: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        result = self.conn.execute_read(query, parameters or {})
        return [dict(record) for record in result]


def element_id(obj) -> str:
    try:
        return obj.element_id
    except AttributeError:
        try:
            return str(obj.id)
        except AttributeError:
            return str(hash(str(obj)))
