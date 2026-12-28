"""Minimal SQLAlchemy 2.0 engine creation and connectivity health check for TP-001."""

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.exc import SQLAlchemyError

from app.core.logging import get_logger

logger = get_logger(__name__)


def create_db_engine(database_url: str) -> Engine:
    """Create a SQLAlchemy 2.0 engine configured for local PostgreSQL 16 connectivity."""
    connect_args: dict[str, int] = {}
    if database_url.startswith("postgresql"):
        connect_args["connect_timeout"] = 3

    return create_engine(
        database_url,
        pool_pre_ping=True,
        connect_args=connect_args,
    )


def check_database_connection(engine: Engine) -> bool:
    """Execute a lightweight `SELECT 1` probe without leaking DSN or credentials."""
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True
    except SQLAlchemyError as exc:
        logger.warning(
            "database_health_check_failed",
            error_type=type(exc).__name__,
        )
        return False
