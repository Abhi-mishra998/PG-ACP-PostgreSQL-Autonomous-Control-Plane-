from typing import Any, Dict, List, Optional
import logging

from app.diagnostics.query_analyzer import analyze_query
from app.core.config import Config

logger = logging.getLogger(__name__)


async def diagnose_issue(
    context: Dict[str, Any],
    signals: List[Dict[str, Any]],
    connector: Any
) -> Dict[str, Any]:
    """
    Diagnose root cause using deterministic rules + optional LLM.
    """

    diagnosis: Dict[str, Any] = {
        "root_cause": "Unknown",
        "confidence": "low",
        "evidence": [],
        "llm_insight": None
    }

    signal_types = {s.get("type") for s in signals}
    evidence: List[str] = []

    try:
        # ----------------------------
        # RULE 1: Connection Pressure
        # ----------------------------
        if "connection_pressure" in signal_types:
            diagnosis["root_cause"] = "Connection exhaustion"
            diagnosis["confidence"] = "high"

            signal = next((s for s in signals if s.get("type") == "connection_pressure"), None)
            if signal:
                details = signal.get("details", {})
                evidence.append(
                    f"Connections at {details.get('current')} / {details.get('max')}"
                )

        # ----------------------------
        # RULE 2: Lock Contention
        # ----------------------------
        elif "lock_contention" in signal_types:
            diagnosis["root_cause"] = "Lock contention"
            diagnosis["confidence"] = "medium"

            signal = next((s for s in signals if s.get("type") == "lock_contention"), None)
            if signal:
                evidence.append(
                    f"Lock count: {signal.get('details', {}).get('lock_count')}"
                )

        # ----------------------------
        # RULE 3: Slow Queries
        # ----------------------------
        elif "slow_query" in signal_types:
            slow_queries = context.get("slow_queries", [])
            has_seq_scan = False

            for query_data in slow_queries[:3]:
                query = query_data.get("query")
                if not query:
                    continue

                try:
                    analysis = await analyze_query(connector, query)

                    if analysis.get("sequential_scan"):
                        has_seq_scan = True
                        evidence.append(
                            f"Sequential scan detected in query: {query[:100]}"
                        )
                        break

                except Exception as e:
                    logger.warning(f"Query analysis failed: {e}")

            if has_seq_scan:
                diagnosis["root_cause"] = "Missing index"
                diagnosis["confidence"] = "high"
            else:
                diagnosis["root_cause"] = "Slow queries"
                diagnosis["confidence"] = "medium"
                evidence.append(f"{len(slow_queries)} slow queries detected")

        # ----------------------------
        # DEFAULT FALLBACK
        # ----------------------------
        if diagnosis["root_cause"] == "Unknown":
            evidence.append("No matching rule found")

        diagnosis["evidence"] = evidence

        # ----------------------------
        # OPTIONAL LLM INSIGHT
        # ----------------------------
        if Config.OPENAI_API_KEY:
            try:
                import openai

                client = openai.AsyncOpenAI(api_key=Config.OPENAI_API_KEY)

                prompt = f"""
Analyze this PostgreSQL issue:

Context: {context}
Signals: {signals}
Diagnosis: {diagnosis['root_cause']}

Provide short recommendation.
"""

                response = await client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[{"role": "user", "content": prompt}],
                    max_tokens=100,
                    timeout=10
                )

                diagnosis["llm_insight"] = response.choices[0].message.content.strip()

            except Exception as e:
                logger.warning(f"LLM insight failed: {e}")

    except Exception as e:
        logger.error(f"Diagnosis failed: {e}")

    return diagnosis