from typing import Any, Dict
import logging

logger = logging.getLogger(__name__)


class ActionExecutor:
    def __init__(self, connector: Any):
        self.connector = connector

    # ----------------------------
    # CREATE INDEX
    # ----------------------------
    async def create_index(
        self,
        table: str,
        column: str,
        dry_run: bool = True
    ) -> Dict[str, Any]:

        if not table or not column:
            return {"success": False, "message": "Invalid table/column"}

        index_name = f"idx_{table}_{column}"

        sql = f'CREATE INDEX CONCURRENTLY "{index_name}" ON "{table}" ("{column}")'
        rollback_sql = f'DROP INDEX IF EXISTS "{index_name}"'

        if dry_run:
            return {
                "success": True,
                "sql": sql,
                "rollback_sql": rollback_sql,
                "message": "Dry run successful"
            }

        try:
            await self.connector.execute(sql)

            return {
                "success": True,
                "sql": sql,
                "rollback_sql": rollback_sql,
                "message": f"Index {index_name} created"
            }

        except Exception as e:
            logger.error(f"Create index failed: {e}")
            return {"success": False, "message": str(e)}

    # ----------------------------
    # KILL QUERY
    # ----------------------------
    async def kill_query(
        self,
        pid: int,
        dry_run: bool = True
    ) -> Dict[str, Any]:

        if not pid:
            return {"success": False, "message": "Invalid PID"}

        sql = f"SELECT pg_terminate_backend({int(pid)})"

        if dry_run:
            return {
                "success": True,
                "sql": sql,
                "rollback_sql": None,
                "message": "Dry run successful"
            }

        try:
            await self.connector.execute(sql)

            return {
                "success": True,
                "sql": sql,
                "rollback_sql": None,
                "message": f"Query {pid} terminated"
            }

        except Exception as e:
            logger.error(f"Kill query failed: {e}")
            return {"success": False, "message": str(e)}

    # ----------------------------
    # UPDATE CONFIG
    # ----------------------------
    async def update_config(
        self,
        param: str,
        value: str,
        dry_run: bool = True
    ) -> Dict[str, Any]:

        try:
            # fetch old value
            old_value_row = await self.connector.fetch_one(f"SHOW {param}")
            old_value = list(old_value_row.values())[0] if old_value_row else None

            sql = f"ALTER SYSTEM SET {param} = '{value}'"
            rollback_sql = f"ALTER SYSTEM SET {param} = '{old_value}'"

            if dry_run:
                return {
                    "success": True,
                    "sql": sql,
                    "rollback_sql": rollback_sql,
                    "message": "Dry run successful"
                }

            await self.connector.execute(sql)
            await self.connector.execute("SELECT pg_reload_conf()")

            return {
                "success": True,
                "sql": sql,
                "rollback_sql": rollback_sql,
                "message": f"{param} updated"
            }

        except Exception as e:
            logger.error(f"Update config failed: {e}")
            return {"success": False, "message": str(e)}

    # ----------------------------
    # EXECUTE PLAN
    # ----------------------------
    async def execute_action_plan(
        self,
        action_plan: Dict[str, Any],
        dry_run: bool = True
    ) -> Dict[str, Any]:

        action = action_plan.get("action")
        params = action_plan.get("parameters", {})

        try:
            if action == "create_index":
                return await self.create_index(
                    table=params.get("table"),
                    column=params.get("column"),
                    dry_run=dry_run
                )

            elif action == "kill_query":
                return await self.kill_query(
                    pid=params.get("pid"),
                    dry_run=dry_run
                )

            elif action == "suggest_connection_pooling":
                return {
                    "success": True,
                    "message": "Use PgBouncer or reduce max_connections"
                }

            else:
                return {
                    "success": False,
                    "message": f"Unsupported action: {action}"
                }

        except Exception as e:
            logger.error(f"Execution failed: {e}")
            return {"success": False, "message": str(e)}