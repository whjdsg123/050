from typing import Optional, Dict, Any
from contextlib import contextmanager
from loguru import logger

from config import config


class Neo4jConnection:
    def __init__(
        self,
        uri: Optional[str] = None,
        user: Optional[str] = None,
        password: Optional[str] = None,
        database: Optional[str] = None,
        max_connection_pool_size: Optional[int] = None,
        connection_timeout: Optional[int] = None,
    ):
        try:
            from neo4j import GraphDatabase, basic_auth, RoutingControl
        except ImportError:
            raise ImportError("请先安装 neo4j 驱动: pip install neo4j")

        neo4j_config = config.neo4j

        self.uri = uri or neo4j_config.uri
        self.user = user or neo4j_config.user
        self.password = password or neo4j_config.password
        self.database = database or neo4j_config.database
        self.max_connection_pool_size = max_connection_pool_size or neo4j_config.max_connection_pool_size
        self.connection_timeout = connection_timeout or neo4j_config.connection_timeout

        self._driver = None
        self._connected = False

        self._connect()

    def _connect(self):
        try:
            from neo4j import GraphDatabase

            self._driver = GraphDatabase.driver(
                self.uri,
                auth=(self.user, self.password),
                max_connection_pool_size=self.max_connection_pool_size,
                connection_timeout=self.connection_timeout,
            )

            self._driver.verify_connectivity()
            self._connected = True
            logger.info(f"Neo4j 连接成功: {self.uri}")

        except Exception as e:
            logger.error(f"Neo4j 连接失败: {e}")
            self._connected = False
            raise ConnectionError(f"无法连接到 Neo4j: {e}")

    @property
    def is_connected(self) -> bool:
        return self._connected and self._driver is not None

    @property
    def driver(self):
        if not self.is_connected:
            self._connect()
        return self._driver

    @contextmanager
    def session(self):
        if not self.is_connected:
            self._connect()

        with self._driver.session(database=self.database) as session:
            yield session

    def execute_query(
        self,
        query: str,
        parameters: Optional[Dict[str, Any]] = None,
    ) -> list:
        with self.session() as session:
            result = session.run(query, parameters or {})
            return [record for record in result]

    def execute_write(
        self,
        query: str,
        parameters: Optional[Dict[str, Any]] = None,
    ):
        def transaction_func(tx):
            result = tx.run(query, parameters or {})
            return [record for record in result]

        with self.session() as session:
            return session.execute_write(transaction_func)

    def execute_read(
        self,
        query: str,
        parameters: Optional[Dict[str, Any]] = None,
    ) -> list:
        def transaction_func(tx):
            result = tx.run(query, parameters or {})
            return [record for record in result]

        with self.session() as session:
            return session.execute_read(transaction_func)

    def close(self):
        if self._driver:
            self._driver.close()
            self._connected = False
            logger.info("Neo4j 连接已关闭")

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    def __del__(self):
        if self._driver:
            self.close()


_connection_instance: Optional[Neo4jConnection] = None


def get_connection() -> Neo4jConnection:
    global _connection_instance
    if _connection_instance is None or not _connection_instance.is_connected:
        _connection_instance = Neo4jConnection()
    return _connection_instance


def close_connection():
    global _connection_instance
    if _connection_instance:
        _connection_instance.close()
        _connection_instance = None
