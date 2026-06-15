"""Events Router.

Exposes candidate lifecycle events and worker audit logs.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from src.db.database import get_db
from src.models.event import Event
from src.models.event_log import EventLog
from src.schemas.event import EventResponse

router = APIRouter(tags=["Events"])


@router.get("/events")
def get_worker_audit_logs(
    run_id: str | None = Query(
        None, description="Filter worker logs by specific worker_run_id."
    ),
    target_type: str | None = Query(
        None, description="Filter logs by target type ('candidate' or 'school_route')."
    ),
    target_id: str | None = Query(
        None, description="Filter logs by specific target identifier."
    ),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    """Retrieve the append-only worker execution audit logs.

    Useful for tracing why specific actions were generated, deduplicated, or superseded.
    """
    query = db.query(EventLog)

    if run_id:
        query = query.filter(EventLog.worker_run_id == run_id)
    if target_type:
        query = query.filter(EventLog.target_type == target_type)
    if target_id:
        query = query.filter(EventLog.target_id == target_id)

    logs = query.order_by(EventLog.created_at.desc()).all()

    return [
        {
            "id": log.id,
            "worker_run_id": log.worker_run_id,
            "event_type": log.event_type,
            "target_type": log.target_type,
            "target_id": log.target_id,
            "detail": log.detail,
            "created_at": log.created_at,
        }
        for log in logs
    ]


@router.get("/events/lifecycle", response_model=list[EventResponse])
def get_lifecycle_events(
    application_id: str | None = Query(
        None, description="Filter candidate lifecycle events by application_id."
    ),
    db: Session = Depends(get_db),
) -> list[Event]:
    """Retrieve raw candidate lifecycle events (e.g. application_received, email_bounced)."""
    query = db.query(Event)

    if application_id:
        query = query.filter(Event.application_id == application_id)

    return query.order_by(Event.occurred_at.desc()).all()
