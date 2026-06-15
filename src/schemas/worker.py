"""Pydantic schemas for Worker run responses."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class WorkerRunResponse(BaseModel):
    """Response returned after a worker run completes."""

    worker_run_id: str
    started_at: datetime
    completed_at: datetime
    actions_generated: int
    actions_deduplicated: int
    applications_processed: int
    school_routes_processed: int
