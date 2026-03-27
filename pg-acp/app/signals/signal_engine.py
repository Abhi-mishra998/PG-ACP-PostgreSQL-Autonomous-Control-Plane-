from typing import Dict, Any, List


def generate_signals(context: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Generate intelligent signals from DB context.
    """

    signals: List[Dict[str, Any]] = []

    slow_queries = context.get("slow_queries", [])
    locks = context.get("locks", 0)
    blocking_chain = context.get("blocking_chain", [])
    connections = context.get("connections", 0)
    max_connections = context.get("max_connections", 1)

    # ----------------------------
    # 🔴 SLOW / IDLE QUERIES
    # ----------------------------
    for q in slow_queries:
        duration = q.get("duration", 0)
        state = q.get("state", "")

        # 🔥 classify query type
        if state == "idle in transaction":
            signal_type = "idle_transaction"
            suggestion = "Commit or rollback transaction"
        else:
            signal_type = "slow_query"
            suggestion = "Optimize or terminate query"

        # 🔥 severity logic
        if duration > 60:
            severity = "critical"
        elif duration > 30:
            severity = "high"
        else:
            severity = "medium"

        signals.append({
            "type": signal_type,
            "severity": severity,
            "details": {
                "pid": q.get("pid"),
                "query": q.get("query"),
                "duration": duration,
                "state": state
            },
            "suggestion": suggestion
        })

    # ----------------------------
    # 🔴 LOCK CONTENTION
    # ----------------------------
    if locks > 5:
        blocking_pid = None

        if blocking_chain:
            blocking_pid = blocking_chain[0].get("blocking_pid")

        signals.append({
            "type": "lock_contention",
            "severity": "high",
            "details": {
                "lock_count": locks,
                "blocking_pid": blocking_pid
            },
            "suggestion": "Investigate blocking query or terminate blocker"
        })

    # ----------------------------
    # 🔴 CONNECTION PRESSURE
    # ----------------------------
    if max_connections > 0:
        usage = connections / max_connections

        if usage > 0.8:
            if usage > 0.9:
                severity = "critical"
            else:
                severity = "high"

            signals.append({
                "type": "connection_pressure",
                "severity": severity,
                "details": {
                    "current": connections,
                    "max": max_connections,
                    "percentage": round(usage * 100, 2)
                },
                "suggestion": "Enable connection pooling or increase max_connections"
            })

    return signals