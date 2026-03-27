import re
import logging
from typing import Any, Dict

from app.core.config import Config

logger = logging.getLogger(__name__)


async def analyze_query(connector: Any, query: str) -> Dict[str, Any]:
    """
    Analyze query using EXPLAIN ANALYZE and detect performance issues.
    """

    result: Dict[str, Any] = {
        "sequential_scan": False,
        "high_cost": False,
        "high_rows": False,
        "issue": None,
        "suggestion": None,
        "impact": "low",
        "raw_explain": ""
    }

    try:
        # ----------------------------
        # Safety: sanitize query
        # ----------------------------
        query = query.strip().rstrip(";")

        explain_sql = f"EXPLAIN (ANALYZE, BUFFERS, FORMAT TEXT) {query}"

        rows = await connector.fetch_all(explain_sql)

        raw_explain = "\n".join([list(row.values())[0] for row in rows])
        result["raw_explain"] = raw_explain

        # ----------------------------
        # Detect Sequential Scan
        # ----------------------------
        if "Seq Scan" in raw_explain:
            result["sequential_scan"] = True
            result["issue"] = "Sequential scan detected"
            result["suggestion"] = "Create index on filtered columns"
            result["impact"] = "high"

        # ----------------------------
        # Extract cost values
        # ----------------------------
        cost_matches = re.findall(r"cost=\d+\.\d+\.\.(\d+\.\d+)", raw_explain)

        if cost_matches:
            max_cost = max(float(c) for c in cost_matches)

            if max_cost > Config.HIGH_COST_THRESHOLD:
                result["high_cost"] = True

                if not result["issue"]:
                    result["issue"] = "High query cost"
                    result["suggestion"] = "Optimize joins or indexing"
                    result["impact"] = "medium"

        # ----------------------------
        # Extract row estimates
        # ----------------------------
        rows_matches = re.findall(r"rows=(\d+)", raw_explain)

        if rows_matches:
            max_rows = max(int(r) for r in rows_matches)

            if max_rows > Config.HIGH_ROWS_THRESHOLD:
                result["high_rows"] = True

                if not result["issue"]:
                    result["issue"] = "High rows processed"
                    result["suggestion"] = "Add filters or pagination"
                    result["impact"] = "medium"

    except Exception as e:
        logger.error(f"Query analysis failed: {e}")

        result["issue"] = "Query analysis failed"
        result["suggestion"] = str(e)
        result["impact"] = "unknown"

    return result


# Compatibility alias
analyze_query_plan = analyze_query