import asyncpg
import asyncio
import logging
from typing import Any, Dict, List, Optional

from app.core.config import Config

logger = logging.getLogger(__name__)


class PostgresConnector:
    """
    Async PostgreSQL connector with connection pooling,
    health checks, and safe query execution.
    """

    def __init__(self):
        self.pool: Optional[asyncpg.Pool] = None
        self._lock = asyncio.Lock()

    # ----------------------------
    # CONNECT
    # ----------------------------
    async def connect(self) -> None:
        """
        Initialize connection pool.
        """

        async with self._lock:
            if self.pool:
                return

            try:
                self.pool = await asyncpg.create_pool(
                    host=Config.PG_HOST,
                    port=Config.PG_PORT,
                    user=Config.PG_USER,
                    password=Config.PG_PASSWORD,
                    database=Config.PG_DATABASE,
                    min_size=10,
                    max_size=50,
                    max_queries=50000,
                    max_inactive_connection_lifetime=300,
                    command_timeout=30,
                    server_settings={
                        "application_name": "pg-acp"
                    }
                )

                logger.info("PostgreSQL pool created")

            except Exception as e:
                logger.error(f"Failed to create pool: {e}")
                raise

    # ----------------------------
    # DISCONNECT
    # ----------------------------
    async def disconnect(self) -> None:
        """
        Close connection pool.
        """

        async with self._lock:
            if self.pool:
                await self.pool.close()
                self.pool = None
                logger.info("PostgreSQL pool closed")

    # ----------------------------
    # HEALTH CHECK
    # ----------------------------
    async def health_check(self) -> bool:
        """
        Check DB connectivity.
        """

        if not self.pool:
            return False

        try:
            async with self.pool.acquire() as conn:
                await conn.execute("SELECT 1")
            return True

        except Exception as e:
            logger.warning(f"Health check failed: {e}")
            return False

    # ----------------------------
    # RUN QUERY (GENERIC)
    # ----------------------------
    async def run_query(self, sql: str) -> List[Dict[str, Any]]:
        """
        Execute query and return rows as list of dicts.
        """

        if not self.pool:
            raise RuntimeError("Database not connected")

        try:
            async with self.pool.acquire() as conn:
                rows = await conn.fetch(sql)
                return [dict(row) for row in rows]

        except Exception as e:
            logger.error(f"Query failed: {e} | SQL: {sql}")
            raise

    # ----------------------------
    # FETCH ALL
    # ----------------------------
    async def fetch_all(self, query: str) -> List[Dict[str, Any]]:
        return await self.run_query(query)

    # ----------------------------
    # FETCH ONE
    # ----------------------------
    async def fetch_one(self, query: str) -> Optional[Dict[str, Any]]:
        if not self.pool:
            raise RuntimeError("Database not connected")

        try:
            async with self.pool.acquire() as conn:
                row = await conn.fetchrow(query)
                return dict(row) if row else None

        except Exception as e:
            logger.error(f"Fetch one failed: {e} | SQL: {query}")
            raise

    # ----------------------------
    # EXECUTE (DDL/DML)
    # ----------------------------
    async def execute(self, sql: str) -> str:
        """
        Execute statement (INSERT, UPDATE, DDL).
        """

        if not self.pool:
            raise RuntimeError("Database not connected")

        try:
            async with self.pool.acquire() as conn:
                result = await conn.execute(sql)
                return result

        except Exception as e:
            logger.error(f"Execute failed: {e} | SQL: {sql}")
            raise

    # ----------------------------
    # POOL STATS
    # ----------------------------
    async def get_connection_stats(self) -> Dict[str, Any]:
        """
        Return pool statistics.
        """

        if not self.pool:
            return {
                "size": 0,
                "free": 0,
                "used": 0,
                "max_size": 0
            }

        return {
            "size": self.pool._queue.qsize() + len(self.pool._holders),
            "free": self.pool._queue.qsize(),
            "used": len(self.pool._holders) - self.pool._queue.qsize(),
            "max_size": self.pool._maxsize
        }