from typing import Any, Dict
import logging

from app.memory.store import IncidentStore

logger = logging.getLogger(__name__)


class SafetyGuardian:
    def __init__(self, executor: Any, memory_store: IncidentStore):
        self.executor = executor
        self.memory = memory_store

    # ----------------------------
    # SIMULATE ACTION
    # ----------------------------
    async def simulate_action(self, action_plan: Dict[str, Any]) -> Dict[str, Any]:
        try:
            result = await self.executor.execute_action_plan(
                action_plan, dry_run=True
            )

            risk = self._get_risk(action_plan.get("action"))

            return {
                "safe": True,
                "risk": risk,
                "preview": result
            }

        except Exception as e:
            logger.error(f"Simulation failed: {e}")
            return {"safe": False, "error": str(e)}

    # ----------------------------
    # APPROVAL CHECK
    # ----------------------------
    def require_approval(
        self,
        action_plan: Dict[str, Any],
        auto_approve: bool = False
    ) -> bool:

        risk = self._get_risk(action_plan.get("action"))

        if risk == "high" and not auto_approve:
            return False

        return True

    # ----------------------------
    # EXECUTE SAFELY
    # ----------------------------
    async def execute_safely(
        self,
        action_plan: Dict[str, Any],
        auto_approve: bool = False
    ) -> Dict[str, Any]:

        simulation = await self.simulate_action(action_plan)

        if not simulation.get("safe"):
            return {"success": False, "message": "Simulation failed"}

        approved = self.require_approval(action_plan, auto_approve)

        if not approved:
            return {
                "success": False,
                "message": "Approval required",
                "simulation": simulation
            }

        result = await self.executor.execute_action_plan(
            action_plan, dry_run=False
        )

        # Store incident
        try:
            action_id = self.memory.store_incident({
                "issue": str(action_plan),
                "root_cause": action_plan.get("action"),
                "action": action_plan.get("action"),
                "result": str(result),
                "rollback_sql": result.get("rollback_sql"),
                "similarity_key": action_plan.get("action")
            })

            result["action_id"] = action_id

        except Exception as e:
            logger.warning(f"Memory store failed: {e}")

        return result

    # ----------------------------
    # ROLLBACK
    # ----------------------------
    async def rollback_action(
        self,
        connector: Any,
        action_id: str
    ) -> Dict[str, Any]:

        incident = self.memory.get_incident_by_id(action_id)

        if not incident:
            return {"success": False, "message": "Action not found"}

        rollback_sql = incident.get("rollback_sql")

        if not rollback_sql:
            return {"success": False, "message": "No rollback available"}

        try:
            await connector.execute(rollback_sql)

            return {
                "success": True,
                "rollback_sql": rollback_sql,
                "message": "Rollback executed"
            }

        except Exception as e:
            logger.error(f"Rollback failed: {e}")
            return {"success": False, "message": str(e)}

    # ----------------------------
    # RISK MAPPING
    # ----------------------------
    def _get_risk(self, action: str) -> str:
        risk_map = {
            "kill_query": "high",
            "update_config": "high",
            "create_index": "medium",
            "suggest_connection_pooling": "low"
        }
        return risk_map.get(action, "low")