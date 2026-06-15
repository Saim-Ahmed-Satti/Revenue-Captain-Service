"""Test configuration and fixtures.

Sets up an in-memory SQLite database, runs migrations, and configures the FastAPI
TestClient to run against the mock database session.
"""

from __future__ import annotations

from collections.abc import Generator
from datetime import datetime, timezone
from typing import Any
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool
from sqlalchemy.orm import Session, sessionmaker

from src.db.database import get_db, init_db
from src.models.base import Base
from src.api.main import app


@pytest.fixture(name="db_engine")
def fixture_db_engine() -> Generator[Any, None, None]:
    """Create an in-memory SQLite database engine for isolation."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    init_db(engine)
    yield engine
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture(name="db")
def fixture_db(db_engine) -> Generator[Session, None, None]:
    """Provide a database session connected to the in-memory engine.

    Rolls back transaction at the end of every test.
    """
    SessionLocal = sessionmaker(
        bind=db_engine, autocommit=False, autoflush=False
    )
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture(name="client")
def fixture_client(db_engine) -> Generator[TestClient, None, None]:
    """Override get_db and provide a FastAPI TestClient."""
    TestingSessionLocal = sessionmaker(
        bind=db_engine, autocommit=False, autoflush=False
    )

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def mock_now() -> datetime:
    """Standard anchor time for testing date-based calculations.

    Representing 2026-06-15 00:00:00 UTC.
    """
    return datetime(2026, 6, 15, 0, 0, 0, tzinfo=timezone.utc)
