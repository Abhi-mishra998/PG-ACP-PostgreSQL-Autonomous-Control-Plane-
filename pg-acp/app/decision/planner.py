from typing import Any, Dict, List
import logging

logger = logging.getLogger(__name__)


def create_plan(context: Dict[str, Any]) -> Dict[str, Any]:

    blocking_chain = context.get("blocking_chain", [])

    if blocking_chain:
        return {
            "action": "kill_query",
            "priority": "high",
            "risk": "medium",
            "parameters": {
                "pid": blocking_chain[0]["blocking_pid"]
            },
            "expected_outcome": "Release blocked transactions"
        }

    return {
        "action": "none",
        "priority": "low",
        "risk": "low",
        "parameters": {}
    }
