from sqlalchemy.orm import sessionmaker, Session

from backend.app.database.engine import engine


SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False
)


def get_session() -> Session:

    session = SessionLocal()

    try:

        yield session

    finally:

        session.close()