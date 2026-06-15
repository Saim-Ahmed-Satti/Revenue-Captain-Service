"""Database engine, session factory, and initialization.

Design decisions:
- WAL mode is enabled for SQLite to allow concurrent reads during writes.
- Session factory is scoped so each request/worker-run gets its own session.
- init_db() creates all tables idempotently (safe to call on every startup).
"""

from __future__ import annotations

from collections.abc import Generator
from typing import Any

from sqlalchemy import event as sa_event
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from src.config import DATABASE_URL
from src.models.base import Base


def _set_sqlite_wal(dbapi_connection: Any, _connection_record: Any) -> None:
    """Enable WAL mode for SQLite connections.

    WAL (Write-Ahead Logging) allows concurrent readers while a writer
    is active, which is important for the worker + API running together.
    """
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


def build_engine(url: str = DATABASE_URL) -> Any:
    """Create a SQLAlchemy engine with appropriate settings."""
    engine = create_engine(
        url,
        connect_args={"check_same_thread": False} if url.startswith("sqlite") else {},
        echo=False,
    )
    if url.startswith("sqlite"):
        sa_event.listen(engine, "connect", _set_sqlite_wal)
    return engine


engine = build_engine()
SessionLocal: sessionmaker[Session] = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency that yields a database session.

    Commits on success, rolls back on exception, always closes.
    """
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def init_db(target_engine: Any | None = None) -> None:
    """Create all tables if they don't already exist.

    This is idempotent — safe to call on every application startup.
    Import all models so Base.metadata is fully populated.
    """
    # Import all models to ensure they are registered with Base.metadata.
    import src.models.application  # noqa: F401
    import src.models.event  # noqa: F401
    import src.models.school_route  # noqa: F401
    import src.models.processed_action  # noqa: F401
    import src.models.event_log  # noqa: F401

    target = target_engine or engine
    Base.metadata.create_all(bind=target)
