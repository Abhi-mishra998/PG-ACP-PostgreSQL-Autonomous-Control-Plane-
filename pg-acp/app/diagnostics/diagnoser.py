from typing import Dict, Any, List


def diagnose(signals: List[Dict[str, Any]], context: Dict[str, Any]) -> Dict[str, Any]:

    root_cause = "healthy"

    if any(s["type"] == "lock_contention" for s in signals):
        root_cause = "Lock contention"

    elif any(s["type"] == "idle_transaction" for s in signals):
        root_cause = "Idle transaction holding locks"

    return {
        "root_cause": root_cause,
        "confidence": "high",
        "evidence": [
            f"Locks: {context['locks']}",
            f"Slow queries: {len(context['slow_queries'])}"
        ]
    }