import logging
from typing import Any, Dict, List
from datetime import datetime

from app.connectors.postgres import PostgresConnector
from app.core.config import Config
from app.cache.context_cache import ContextCache

logger = logging.getLogger(__name__)

# Cache instance (shared)
_context_cache = ContextCache(ttl_seconds=30)


async def build_context(
    connector: PostgresConnector,
    force_refresh: bool = False
) -> Dict[str, Any]:

    cache_key = "db_context"

    # ----------------------------
    # CACHE CHECK
    # ----------------------------
    if not force_refresh:
        cached = _context_cache.get(cache_key)
        if cached:
            cached["_cached"] = True
            return cached

    try:
        # ----------------------------
        # CONNECTIONS
        # ----------------------------
        connections_data = await connector.fetch_all("""
            SELECT count(*) AS active_connections
            FROM pg_stat_activity
            WHERE state != 'idle'
        """)

        active_connections = connections_data[0]["active_connections"]

        max_conn_data = await connector.fetch_one("""
            SELECT setting::int AS max_connections
            FROM pg_settings
            WHERE name = 'max_connections'
        """)

        max_connections = max_conn_data["max_connections"]

        # ----------------------------
        # 🔥 SLOW QUERIES
        # ----------------------------
        slow_queries_raw = await connector.fetch_all(f"""
            SELECT 
                pid,
                query,
                state,
                wait_event_type,
                NOW() - query_start AS duration
            FROM pg_stat_activity
            WHERE query_start IS NOT NULL
              AND state != 'idle'
              AND (NOW() - query_start) > interval '{Config.SLOW_QUERY_THRESHOLD} seconds'
              AND query NOT ILIKE '%pg_stat_activity%'
        """)

        slow_queries: List[Dict[str, Any]] = [
            {
                "pid": row["pid"],
                "query": row["query"],
                "duration": float(row["duration"].total_seconds()),
                "state": row["state"],
                "wait_event_type": row["wait_event_type"]
            }
            for row in slow_queries_raw
        ]

        # ----------------------------
        # 🔥 BLOCKING CHAIN (NEW 🔥)
        # ----------------------------
        blocking_data = await connector.fetch_all("""
            SELECT
                blocked.pid AS blocked_pid,
                blocked_activity.query AS blocked_query,
                blocking.pid AS blocking_pid,
                blocking_activity.query AS blocking_query
            FROM pg_locks blocked
            JOIN pg_stat_activity blocked_activity 
                ON blocked.pid = blocked_activity.pid
            JOIN pg_locks blocking 
                ON blocked.locktype = blocking.locktype
                AND blocked.database IS NOT DISTINCT FROM blocking.database
                AND blocked.relation IS NOT DISTINCT FROM blocking.relation
                AND blocked.page IS NOT DISTINCT FROM blocking.page
                AND blocked.tuple IS NOT DISTINCT FROM blocking.tuple
                AND blocked.transactionid IS NOT DISTINCT FROM blocking.transactionid
                AND blocked.classid IS NOT DISTINCT FROM blocking.classid
                AND blocked.objid IS NOT DISTINCT FROM blocking.objid
                AND blocked.objsubid IS NOT DISTINCT FROM blocking.objsubid
            JOIN pg_stat_activity blocking_activity 
                ON blocking.pid = blocking_activity.pid
            WHERE NOT blocked.granted
        """)

        blocking_chain = blocking_data if blocking_data else []

        # ----------------------------
        # LOCKS
        # ----------------------------
        locks_data = await connector.fetch_one("""
            SELECT count(*) AS lock_count
            FROM pg_locks
        """)

        lock_count = locks_data["lock_count"]

        # ----------------------------
        # DB SIZE
        # ----------------------------
        db_size_data = await connector.fetch_one("""
            SELECT pg_size_pretty(pg_database_size(current_database())) AS size
        """)

        db_size = db_size_data["size"]

        # ----------------------------
        # REPLICATION
        # ----------------------------
        replication_data = await connector.fetch_all("""
            SELECT application_name,
                   state,
                   sync_state,
                   pg_wal_lsn_diff(pg_current_wal_lsn(), replay_lsn) AS lag_bytes
            FROM pg_stat_replication
        """)

        replication_lag = replication_data if replication_data else None

        # ----------------------------
        # CONFIG SNAPSHOT
        # ----------------------------
        config_rows = await connector.fetch_all("SHOW ALL")
        config = {row["name"]: row["setting"] for row in config_rows}

        # ----------------------------
        # FINAL CONTEXT
        # ----------------------------
        context: Dict[str, Any] = {
            "connections": active_connections,
            "max_connections": max_connections,
            "slow_queries": slow_queries,
            "locks": lock_count,
            "blocking_chain": blocking_chain,   # 🔥 NEW
            "db_size": db_size,
            "replication_lag": replication_lag,
            "config": config,
            "_cached": False,
            "_timestamp": datetime.utcnow().isoformat()
        }

        # ----------------------------
        # CACHE STORE
        # ----------------------------
        _context_cache.set(cache_key, context)

        return context

    except Exception as e:
        logger.error(f"Context build failed: {e}")
        raise