"""Queue Router.

Exposes ranked candidate and school route next-action queues.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from src.db.database import get_db
from src.services.queue_service import QueueService
from src.schemas.action import ActionQueueResponse

router = APIRouter(tags=["Queue"])


@router.get("/queue", response_model=dict[str, Any] | ActionQueueResponse)
def get_queues(
    target_type: str | None = Query(
        None,
        description="Filter queue by type: 'candidate' or 'school_route'. If omitted, returns both.",
        pattern="^(candidate|school_route)$",
    ),
    db: Session = Depends(get_db),
) -> Any:
    """Retrieve the ranked next-action queues.

    Actions are ordered by priority score descending (highest urgency first).
    """
    service = QueueService(db)

    if target_type == "candidate":
        return service.get_candidate_queue()

    if target_type == "school_route":
        return service.get_school_route_queue()

    # If target_type is omitted, return both queues
    return {
        "candidate_queue": service.get_candidate_queue(),
        "school_route_queue": service.get_school_route_queue(),
    }
