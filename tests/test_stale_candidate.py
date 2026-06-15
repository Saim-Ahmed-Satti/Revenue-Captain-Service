"""Tests for candidate staleness rules.

Validates that:
- Inactive candidates older than STALE_CANDIDATE_DAYS are flagged for follow-up.
- Inactive candidates older than 2x STALE_CANDIDATE_DAYS are closed.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from sqlalchemy.orm import Session

from src.models.application import Application
from src.models.event import Event
from src.services.worker_service import WorkerService
from src.repositories.action_repo import ActionRepository


def test_candidate_staleness(db: Session, mock_now: datetime):
    # Setup 3 candidates:
    # 1. Fresh candidate (submitted 2 days ago)
    # 2. Stale candidate (submitted 6 days ago, STALE_CANDIDATE_DAYS = 5)
    # 3. Very stale candidate (submitted 12 days ago, threshold = 10)

    t_fresh = mock_now - timedelta(days=2)
    t_stale = mock_now - timedelta(days=6)
    t_very_stale = mock_now - timedelta(days=12)

    app_fresh = Application(
        application_id="app-fresh",
        candidate_name="Fresh Candidate",
        school="School A",
        program="IT",
        academy_lane="entry_level",
        submitted_at=t_fresh,
        artifact_url="https://example.com/art1",
        technical_evidence="Strong code.",
        compensation_expectation="4500",
    )
    app_stale = Application(
        application_id="app-stale",
        candidate_name="Stale Candidate",
        school="School B",
        program="IT",
        academy_lane="entry_level",
        submitted_at=t_stale,
        artifact_url="https://example.com/art2",
        technical_evidence="Okay code.",
        compensation_expectation="4500",
    )
    app_very_stale = Application(
        application_id="app-very-stale",
        candidate_name="Very Stale Candidate",
        school="School C",
        program="IT",
        academy_lane="entry_level",
        submitted_at=t_very_stale,
        artifact_url="https://example.com/art3",
        technical_evidence="Basic code.",
        compensation_expectation="4500",
    )
    db.add_all([app_fresh, app_stale, app_very_stale])

    # Lifecycle events (only application received)
    db.add(Event(event_id="e-fresh", application_id="app-fresh", type="application_received", occurred_at=t_fresh))
    db.add(Event(event_id="e-stale", application_id="app-stale", type="application_received", occurred_at=t_stale))
    db.add(Event(event_id="e-vstale", application_id="app-very-stale", type="application_received", occurred_at=t_very_stale))
    db.commit()

    # Run Worker
    worker = WorkerService(db)
    worker.run(current_time=mock_now)

    # Verify
    action_repo = ActionRepository(db)

    # Fresh candidate should have no staleness actions
    fresh_acts = action_repo.get_pending_by_target("candidate", "app-fresh")
    assert not any(a.action_type in ("follow_up_candidate", "close_as_stale") for a in fresh_acts)

    # Stale candidate should have follow_up_candidate action
    stale_acts = action_repo.get_pending_by_target("candidate", "app-stale")
    assert any(a.action_type == "follow_up_candidate" for a in stale_acts)

    # Very stale candidate should have close_as_stale action
    very_stale_acts = action_repo.get_pending_by_target("candidate", "app-very-stale")
    assert any(a.action_type == "close_as_stale" for a in very_stale_acts)
