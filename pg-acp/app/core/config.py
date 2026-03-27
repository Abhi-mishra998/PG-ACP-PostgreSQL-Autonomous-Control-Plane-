import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    """
    Central configuration loaded from environment variables.
    """

    # ----------------------------
    # POSTGRES CONFIG
    # ----------------------------
    PG_HOST: str = os.getenv("PG_HOST", "localhost")
    PG_PORT: int = int(os.getenv("PG_PORT", "5432"))
    PG_USER: str = os.getenv("PG_USER", "postgres")
    PG_PASSWORD: str = os.getenv("PG_PASSWORD", "")
    PG_DATABASE: str = os.getenv("PG_DATABASE", "postgres")

    # ----------------------------
    # MONITORING THRESHOLDS
    # ----------------------------
    SLOW_QUERY_THRESHOLD: float = float(
        os.getenv("SLOW_QUERY_THRESHOLD", "5.0")
    )

    CONNECTION_PRESSURE_THRESHOLD: float = float(
        os.getenv("CONNECTION_PRESSURE_THRESHOLD", "0.8")
    )

    LOCK_CONTENTION_THRESHOLD: int = int(
        os.getenv("LOCK_CONTENTION_THRESHOLD", "10")
    )

    HIGH_COST_THRESHOLD: float = float(
        os.getenv("HIGH_COST_THRESHOLD", "10000")
    )

    HIGH_ROWS_THRESHOLD: int = int(
        os.getenv("HIGH_ROWS_THRESHOLD", "100000")
    )

    # ----------------------------
    # MEMORY
    # ----------------------------
    INCIDENTS_DB_PATH: str = os.getenv(
        "INCIDENTS_DB_PATH", "./incidents.db"
    )

    # ----------------------------
    # LLM (OPTIONAL)
    # ----------------------------
    OPENAI_API_KEY: str | None = os.getenv("OPENAI_API_KEY")

    # ----------------------------
    # RESILIENCE
    # ----------------------------
    CIRCUIT_BREAKER_ENABLED: bool = os.getenv(
        "CIRCUIT_BREAKER_ENABLED", "true"
    ).lower() == "true"

    RATE_LIMIT_PER_MINUTE: int = int(
        os.getenv("RATE_LIMIT_PER_MINUTE", "100")
    )