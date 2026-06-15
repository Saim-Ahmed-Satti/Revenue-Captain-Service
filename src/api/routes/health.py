"""Health Check Router.

Provides service health status and database connectivity checks.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from src.db.database import get_db

router = APIRouter(tags=["Health"])


@router.get("/health")
def health_check(db: Session = Depends(get_db)) -> dict[str, str]:
    """Check the health of the application and its database connection."""
    try:
        # Perform a lightweight query to verify SQLite connection health
        db.execute(text("SELECT 1"))
        db_status = "healthy"
    except Exception:
        db_status = "unhealthy"

    return {
        "status": "online",
        "database": db_status,
        "service": "revenue_captain",
    }
