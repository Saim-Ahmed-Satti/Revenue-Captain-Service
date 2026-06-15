"""Worker Trigger Router.

Exposes endpoints to manually trigger worker runs.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from src.db.database import get_db
from src.services.worker_service import WorkerService
from src.schemas.worker import WorkerRunResponse

router = APIRouter(tags=["Worker"])


@router.post("/worker/run", response_model=WorkerRunResponse)
def trigger_worker_run(db: Session = Depends(get_db)) -> WorkerRunResponse:
    """Trigger the Revenue Captain evaluation pipeline.

    Processes all candidates and school routes, generates necessary next actions
    (applying duplicate checks, gates, and staleness logic), and cleans up outdated actions.

    Idempotent: safe to trigger multiple times. Duplicate actions will be skipped.
    """
    service = WorkerService(db)
    return service.run()
