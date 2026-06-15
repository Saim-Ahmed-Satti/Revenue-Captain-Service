"""Tests worker rerun idempotency.

Validates that running the worker repeatedly with the same candidate or route
conditions does not generate duplicate actions, thanks to action hashing.
"""

from __future__ import annotations

from datetime import datetime
from sqlalchemy.orm import Session

from src.models.application import Application
from src.models.event import Event
from src.services.worker_service import WorkerService
from src.repositories.action_repo import ActionRepository
from src.repositories.event_log_repo import EventLogRepository


def test_worker_run_idempotency(db: Session, mock_now: datetime):
    # Setup candidate with missing compensation (generates action)
    app = Application(
        application_id="app-idempotent",
        candidate_name="Idempotency Check",
        school="Tech School",
        program="Engineering",
        academy_lane="entry_level",
        submitted_at=mock_now,
        artifact_url="https://example.com/artifact",
        technical_evidence="Strong code evidence.",
        compensation_expectation="",  # Missing -> Triggers request action
    )
    db.add(app)
    db.add(Event(event_id="e-idempotent", application_id="app-idempotent", type="application_received", occurred_at=mock_now))
    db.commit()

    worker = WorkerService(db)
    action_repo = ActionRepository(db)
    log_repo = EventLogRepository(db)

    # --- Run 1: First Worker Execution ---
    run1 = worker.run(current_time=mock_now)
    assert run1.actions_generated == 1
    assert run1.actions_deduplicated == 0

    actions_run1 = action_repo.get_pending_by_target("candidate", "app-idempotent")
    assert len(actions_run1) == 1
    action_id = actions_run1[0].id

    # --- Run 2: Second Worker Execution (Rerun) ---
    run2 = worker.run(current_time=mock_now)
    assert run2.actions_generated == 0
    assert run2.actions_deduplicated == 1  # Action was caught by duplicate hash check

    # Verify that no duplicate actions exist in DB
    actions_run2 = action_repo.get_pending_by_target("candidate", "app-idempotent")
    assert len(actions_run2) == 1
    assert actions_run2[0].id == action_id  # It must be the exact same DB row

    # Verify audit trail contains deduplication logs
    logs = log_repo.get_logs_by_target("candidate", "app-idempotent")
    event_types = [l.event_type for l in logs]
    assert "action_generated" in event_types
    assert "action_deduplicated" in event_types
