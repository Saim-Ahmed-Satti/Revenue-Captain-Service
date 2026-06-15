"""Pydantic schemas for ProcessedAction.

ActionResponse: serializes a single ProcessedAction for API responses.
ActionQueueResponse: wraps a ranked list of actions with metadata.
"""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ActionResponse(BaseModel):
    """A single computed action in the queue."""

    id: int
    action_hash: str
    action_type: str
    target_type: str
    target_id: str
    reason: str
    priority_score: float
    status: str
    created_at: datetime
    worker_run_id: str

    model_config = ConfigDict(from_attributes=True)


class ActionQueueResponse(BaseModel):
    """Ranked list of actions for a given target type (candidate or school_route).

    Actions are sorted by priority_score descending — highest urgency first.
    """

    target_type: str
    total_count: int
    actions: list[ActionResponse]
