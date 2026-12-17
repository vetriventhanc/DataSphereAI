from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from backend.app.core.config import settings


engine: Engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    pool_size=5,
    max_overflow=10,
    pool_timeout=30,
    echo=settings.DEBUG
)


def check_database_connection() -> bool:

    try:
        with engine.connect() as connection:

            connection.execute(text("SELECT 1"))

        return True

    except Exception:
        return False


def get_database_info() -> dict:

    try:
        with engine.connect() as connection:

            version = connection.execute(
                text("SELECT version()")
            ).scalar_one()

            database = connection.execute(
                text("SELECT current_database()")
            ).scalar_one()

        return {
            "connected": True,
            "database": database,
            "version": version
        }

    except Exception as error:

        return {
            "connected": False,
            "error": str(error)
        }