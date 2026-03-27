from typing import Any, Dict
import logging

from mcp.server.fastmcp import FastMCP

from app.connectors.postgres import PostgresConnector
from app.context.builder import build_context
from app.signals.signal_engine import generate_signals
from app.diagnostics.engine import diagnose_issue
from app.decision.planner import generate_action_plan
from app.actions.executor import ActionExecutor
from app.safety.guardian import SafetyGuardian
from app.memory.store import IncidentStore
from app.core.config import Config
from app.services.db_analyzer import analyze_db
from app.connectors.postgres import PostgresConnector
logger = logging.getLogger(__name__)

mcp = FastMCP("pg-acp")

# Global services
connector: PostgresConnector = PostgresConnector()
memory_store: IncidentStore = IncidentStore()
executor: ActionExecutor = ActionExecutor(connector)
guardian: SafetyGuardian = SafetyGuardian(executor, memory_store)


async def init_services():
    await connector.connect()


# ----------------------------
# TOOL 1: HEALTH
# ----------------------------
@mcp.tool()
async def analyze_db_health() -> Dict[str, Any]:
    context = await build_context(connector)
    signals = detect_all_signals(context)

    status = "healthy"
    if signals:
        status = "warning"

    return {
        "context": context,
        "signals": signals,
        "status": status
    }


# ----------------------------
# TOOL 2: DIAGNOSE
# ----------------------------
@mcp.tool()
async def diagnose_db_issue() -> Dict[str, Any]:
    context = await build_context(connector)
    signals = detect_all_signals(context)

    diagnosis = await diagnose_issue(context, signals, connector)

    return {
        "diagnosis": diagnosis,
        "signals": signals
    }


# ----------------------------
# TOOL 3: SUGGEST FIX
# ----------------------------
@mcp.tool()
async def suggest_fix() -> Dict[str, Any]:
    context = await build_context(connector)
    signals = detect_all_signals(context)

    diagnosis = await diagnose_issue(context, signals, connector)
    plan = generate_action_plan(diagnosis, signals)

    simulation = await guardian.simulate_action(plan)

    return {
        "plan": plan,
        "diagnosis": diagnosis,
        "simulation": simulation
    }


# ----------------------------
# TOOL 4: APPLY FIX
# ----------------------------
@mcp.tool()
async def apply_fix(
    action: str,
    parameters: Dict[str, Any],
    dry_run: bool = True,
    auto_approve: bool = False
) -> Dict[str, Any]:

    plan = {
        "action": action,
        "parameters": parameters
    }

    result = await guardian.execute_safely(
        plan,
        auto_approve=auto_approve
    )

    return result


# ----------------------------
# TOOL 5: ROLLBACK
# ----------------------------
@mcp.tool()
async def rollback_last_action(action_id: str) -> Dict[str, Any]:
    return await guardian.rollback_action(connector, action_id)


# ----------------------------
# RUN SERVER
# ----------------------------
if __name__ == "__main__":
    import asyncio

    asyncio.run(init_services())
    mcp.run()