import logging


def setup_logger(level: int = logging.INFO) -> None:
    """
    Setup centralized logging configuration.
    """

    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s"
    )

    # Reduce noisy logs from dependencies
    logging.getLogger("asyncpg").setLevel(logging.WARNING)
    logging.getLogger("uvicorn").setLevel(logging.INFO)