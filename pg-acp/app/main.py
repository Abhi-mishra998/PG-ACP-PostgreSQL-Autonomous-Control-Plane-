import logging
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
import asyncio

from app.connectors.postgres import PostgresConnector
from app.services.db_analyzer import analyze_db
from app.core.logger import setup_logger

# ----------------------------
# LOGGER SETUP
# ----------------------------
setup_logger()
logger = logging.getLogger(__name__)

# ----------------------------
# APP INIT
# ----------------------------
app = FastAPI(
    title="PG-ACP API",
    version="1.0.0",
    description="AI-powered PostgreSQL Observability & Self-Healing System"
)

# ----------------------------
# GLOBAL CONNECTOR
# ----------------------------
connector = PostgresConnector()


# ----------------------------
# STARTUP / SHUTDOWN
# ----------------------------
@app.on_event("startup")
async def startup():
    logger.info("🚀 Starting PG-ACP...")
    try:
        await connector.connect()
        logger.info("✅ Database connected")
    except Exception as e:
        logger.error(f"❌ DB connection failed: {e}")
        raise


@app.on_event("shutdown")
async def shutdown():
    logger.info("🛑 Shutting down PG-ACP...")
    await connector.disconnect()


# ----------------------------
# HEALTH CHECK
# ----------------------------
@app.get("/health")
async def health():
    try:
        status = await connector.health_check()
        return {
            "status": "ok",
            "database": "connected" if status else "disconnected"
        }
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(status_code=500, detail="Health check failed")


# ----------------------------
# 🔥 FULL ANALYSIS (CORE API)
# ----------------------------
@app.get("/analyze")
async def analyze():
    """
    Full DB analysis:
    - context
    - signals
    - diagnosis
    - plan
    """
    try:
        # ⏱ Timeout safety (important in prod)
        result = await asyncio.wait_for(
            analyze_db(connector),
            timeout=10
        )

        return JSONResponse(content=result)

    except asyncio.TimeoutError:
        logger.error("⏱ Analysis timeout")
        raise HTTPException(status_code=504, detail="Analysis timeout")

    except Exception as e:
        logger.error(f"Analysis failed: {e}")
        return {"error": str(e)}  # 🔥 DEBUG MODE


# ----------------------------
# 🔍 DIAGNOSIS ONLY
# ----------------------------
@app.get("/diagnose")
async def diagnose():
    try:
        result = await analyze_db(connector)
        return {
            "diagnosis": result.get("diagnosis"),
            "status": result.get("status")
        }

    except Exception as e:
        logger.error(f"Diagnosis failed: {e}")
        raise HTTPException(status_code=500, detail="Diagnosis failed")


# ----------------------------
# 🛠 SUGGEST FIX ONLY
# ----------------------------
@app.get("/suggest-fix")
async def suggest_fix():
    try:
        result = await analyze_db(connector)
        return {
            "plan": result.get("plan"),
            "status": result.get("status")
        }

    except Exception as e:
        logger.error(f"Suggestion failed: {e}")
        raise HTTPException(status_code=500, detail="Suggestion failed")