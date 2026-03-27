from typing import Dict, Any

from app.context.builder import build_context
from app.signals.signal_engine import generate_signals
from app.diagnostics.diagnoser import diagnose   # ✅ FIXED
from app.decision.planner import create_plan     # ✅ FIXED


async def analyze_db(connector) -> Dict[str, Any]:
    """
    Full DB analysis pipeline:
    context → signals → diagnosis → plan → status
    """

    # ----------------------------
    # CONTEXT
    # ----------------------------
    context = await build_context(connector)

    # ----------------------------
    # SIGNALS
    # ----------------------------
    signals = generate_signals(context)

    # ----------------------------
    # DIAGNOSIS
    # ----------------------------
    diagnosis = diagnose(signals, context)

    # ----------------------------
    # PLAN
    # ----------------------------
    plan = create_plan(context)

    # ----------------------------
    # STATUS LOGIC (IMPROVED)
    # ----------------------------
    status = "healthy"

    if signals:
        status = "warning"

        # 🔥 upgrade to critical if any critical signal exists
        if any(s.get("severity") == "critical" for s in signals):
            status = "critical"

    return {
        "context": context,
        "signals": signals,
        "diagnosis": diagnosis,
        "plan": plan,
        "status": status
    }