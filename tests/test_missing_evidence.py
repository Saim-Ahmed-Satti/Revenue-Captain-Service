"""Tests for candidate missing evidence and compensation rules.

Validates that:
- Empty artifact URL triggers request_artifact.
- Weak evidence keywords trigger flag_weak_evidence.
- Empty compensation expectation triggers request_compensation_expectation.
"""

from __future__ import annotations

from datetime import datetime
from sqlalchemy.orm import Session

from src.models.application import Application
from src.models.event import Event
from src.services.worker_service import WorkerService
from src.repositories.action_repo import ActionRepository


def test_missing_evidence_and_compensation(db: Session, mock_now: datetime):
    # Candidate with missing artifact URL and missing compensation
    app_missing = Application(
        application_id="app-missing",
        candidate_name="No Evidence Candidate",
        school="School A",
        program="CS",
        academy_lane="entry_level",
        submitted_at=mock_now,
        artifact_url="",
        technical_evidence="Some text.",
        compensation_expectation="",
    )

    # Candidate with weak evidence
    app_weak = Application(
        application_id="app-weak",
        candidate_name="Weak Evidence Candidate",
        school="School B",
        program="CS",
        academy_lane="entry_level",
        submitted_at=mock_now,
        artifact_url="https://example.com/some-artifact",
        technical_evidence="Claims to have built a tool but did not include tests.",
        compensation_expectation="5000",
    )

    db.add_all([app_missing, app_weak])
    db.add(Event(event_id="e-missing", application_id="app-missing", type="application_received", occurred_at=mock_now))
    db.add(Event(event_id="e-weak", application_id="app-weak", type="application_received", occurred_at=mock_now))
    db.commit()

    # Run Worker
    worker = WorkerService(db)
    worker.run(current_time=mock_now)

    action_repo = ActionRepository(db)

    # Verify app_missing actions
    missing_acts = action_repo.get_pending_by_target("candidate", "app-missing")
    types_missing = {a.action_type for a in missing_acts}
    assert "request_artifact" in types_missing
    assert "request_compensation_expectation" in types_missing
    
    # Assert missing artifact penalty applied (100 - 30 missing artifact - 15 compensation = 55.0)
    for act in missing_acts:
        assert act.priority_score == 55.0

    # Verify app_weak actions
    weak_acts = action_repo.get_pending_by_target("candidate", "app-weak")
    types_weak = {a.action_type for a in weak_acts}
    assert "flag_weak_evidence" in types_weak
    assert "request_artifact" not in types_weak

    # Assert weak evidence penalty applied (100 base + 20 artifact - 20 weak evidence = 100.0)
    for act in weak_acts:
        assert act.priority_score == 100.0
