"""Tests for the Academy Lane gate.

Validates that only 'entry_level' candidates proceed, and all others are flagged
as out-of-scope immediately, bypassing other evaluation rules.
"""

from __future__ import annotations

from datetime import datetime
from sqlalchemy.orm import Session

from src.models.application import Application
from src.models.event import Event
from src.services.worker_service import WorkerService
from src.repositories.action_repo import ActionRepository


def test_academy_gate_filtering(db: Session, mock_now: datetime):
    # Setup out of scope candidate
    # (This candidate has missing compensation and missing artifact URL,
    # but because they are out-of-scope, only review_out_of_scope should be generated)
    app = Application(
        application_id="app-out-of-scope",
        candidate_name="Omar Rahman",
        school="Sample University",
        program="MS Data Science",
        academy_lane="experienced_or_advanced_degree_review_out",
        submitted_at=mock_now,
        artifact_url="",
        technical_evidence="Weak technical notebook",
        compensation_expectation="",
    )
    db.add(app)

    evt = Event(
        event_id="evt-received",
        application_id="app-out-of-scope",
        type="application_received",
        occurred_at=mock_now,
    )
    db.add(evt)
    db.commit()

    # Run Worker
    worker = WorkerService(db)
    worker.run(current_time=mock_now)

    # Verify
    action_repo = ActionRepository(db)
    actions = action_repo.get_pending_by_target("candidate", "app-out-of-scope")

    # Should ONLY have review_out_of_scope
    assert len(actions) == 1
    assert actions[0].action_type == "review_out_of_scope"
    assert "outside allowed academy lanes" in actions[0].reason
    # Assert priority penalty has been applied (base 100 - 30 missing artifact - 15 compensation - 50 out of lane = 5.0)
    assert actions[0].priority_score == 5.0
