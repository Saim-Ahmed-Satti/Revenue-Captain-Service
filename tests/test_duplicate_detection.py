"""Tests for candidate duplicate detection.

Validates that:
- Applications with matching name + school are grouped.
- The application with the earliest submitted_at is marked canonical.
- Non-canonical duplicates are assigned a merge action.
- Only the canonical application goes through candidate processing.
"""

from __future__ import annotations

from datetime import datetime, timezone
from sqlalchemy.orm import Session

from src.models.application import Application
from src.models.event import Event
from src.services.worker_service import WorkerService
from src.repositories.action_repo import ActionRepository


def test_duplicate_candidate_detection(db: Session, mock_now: datetime):
    # 1. Setup candidate data
    # Canonical candidate
    app1 = Application(
        application_id="app-canonical",
        candidate_name="John Doe",
        school="Sample University",
        program="Computer Science",
        academy_lane="entry_level",
        submitted_at=datetime(2026, 6, 10, 10, 0, 0, tzinfo=timezone.utc),
        artifact_url="https://example.com/john-artifact",
        technical_evidence="Built a robust app.",
        compensation_expectation="4000",
        ct_overlap="09:00-14:00 CT",
        earliest_start="2026-07-01",
    )
    # Duplicate (Name + School matches) submitted later
    app2 = Application(
        application_id="app-duplicate-later",
        candidate_name="John Doe",
        school="Sample University",
        program="Computer Science",
        academy_lane="entry_level",
        submitted_at=datetime(2026, 6, 11, 10, 0, 0, tzinfo=timezone.utc),
        artifact_url="https://example.com/john-artifact-new",
        technical_evidence="Updated build pipeline.",
        compensation_expectation="4000",
        ct_overlap="09:00-14:00 CT",
        earliest_start="2026-07-01",
    )
    # Duplicate (Artifact URL matches) submitted even later
    app3 = Application(
        application_id="app-duplicate-artifact",
        candidate_name="John Smith",
        school="Different School",
        program="Software Engineering",
        academy_lane="entry_level",
        submitted_at=datetime(2026, 6, 12, 10, 0, 0, tzinfo=timezone.utc),
        artifact_url="https://example.com/john-artifact",  # Same artifact URL as app1
        technical_evidence="Resubmission",
        compensation_expectation="4200",
        ct_overlap="09:00-14:00 CT",
        earliest_start="2026-07-01",
    )

    db.add_all([app1, app2, app3])

    # Add received events
    evt1 = Event(
        event_id="evt-1",
        application_id="app-canonical",
        type="application_received",
        occurred_at=app1.submitted_at,
    )
    evt2 = Event(
        event_id="evt-2",
        application_id="app-duplicate-later",
        type="application_received",
        occurred_at=app2.submitted_at,
    )
    evt3 = Event(
        event_id="evt-3",
        application_id="app-duplicate-artifact",
        type="application_received",
        occurred_at=app3.submitted_at,
    )
    db.add_all([evt1, evt2, evt3])
    db.commit()

    # 2. Run Worker
    worker = WorkerService(db)
    worker.run(current_time=mock_now)

    # 3. Verify
    action_repo = ActionRepository(db)

    # Canonical app should have NO merge action, and instead be evaluated normally
    # (Since compensation, artifact, and evidence are valid, app-canonical should have no warnings)
    canonical_actions = action_repo.get_pending_by_target("candidate", "app-canonical")
    merge_canonical = [a for a in canonical_actions if a.action_type == "merge_duplicate_application"]
    assert len(merge_canonical) == 0

    # Duplicate by name+school should have merge_duplicate_application pointing to canonical
    dup_name_actions = action_repo.get_pending_by_target("candidate", "app-duplicate-later")
    assert len(dup_name_actions) == 1
    assert dup_name_actions[0].action_type == "merge_duplicate_application"
    assert "app-canonical" in dup_name_actions[0].reason

    # Duplicate by artifact URL should have merge_duplicate_application pointing to canonical
    dup_art_actions = action_repo.get_pending_by_target("candidate", "app-duplicate-artifact")
    assert len(dup_art_actions) == 1
    assert dup_art_actions[0].action_type == "merge_duplicate_application"
    assert "app-canonical" in dup_art_actions[0].reason
