"""Tests for the API routes.

Validates:
- GET /health
- POST /worker/run
- GET /queue (ranked action queue)
- GET /events (audit logs)
"""

from __future__ import annotations

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from src.models.application import Application
from src.models.event import Event


def test_api_endpoints_flow(client: TestClient, db: Session):
    # 1. Setup test candidate
    # Candidate with missing artifact URL -> generates request_artifact
    from datetime import datetime, timezone
    app = Application(
        application_id="app-api-test",
        candidate_name="API Tester",
        school="API School",
        program="QA",
        academy_lane="entry_level",
        submitted_at=datetime(2026, 6, 12, 10, 0, 0, tzinfo=timezone.utc),
        artifact_url="",  # Missing
        technical_evidence="Writes tests.",
        compensation_expectation="4000",
    )
    db.add(app)
    db.add(Event(event_id="evt-api-test", application_id="app-api-test", type="application_received", occurred_at=datetime(2026, 6, 12, 10, 0, 0, tzinfo=timezone.utc)))
    db.commit()

    # 2. Test GET /health
    resp_health = client.get("/health")
    assert resp_health.status_code == 200
    assert resp_health.json()["status"] == "online"
    assert resp_health.json()["database"] == "healthy"

    # 3. Test POST /worker/run
    resp_run = client.post("/worker/run")
    assert resp_run.status_code == 200
    data_run = resp_run.json()
    assert data_run["actions_generated"] == 1
    assert data_run["actions_deduplicated"] == 0
    assert data_run["applications_processed"] == 1

    # 4. Test GET /queue (both queues)
    resp_queue = client.get("/queue")
    assert resp_queue.status_code == 200
    data_queue = resp_queue.json()
    assert "candidate_queue" in data_queue
    assert "school_route_queue" in data_queue
    
    cand_queue = data_queue["candidate_queue"]["actions"]
    assert len(cand_queue) == 1
    assert cand_queue[0]["action_type"] == "request_artifact"
    assert cand_queue[0]["target_id"] == "app-api-test"

    # 5. Test GET /queue?target_type=candidate (filtered queue)
    resp_queue_cand = client.get("/queue?target_type=candidate")
    assert resp_queue_cand.status_code == 200
    data_cand = resp_queue_cand.json()
    assert data_cand["target_type"] == "candidate"
    assert len(data_cand["actions"]) == 1

    # 6. Test GET /events
    resp_events = client.get("/events")
    assert resp_events.status_code == 200
    data_events = resp_events.json()
    assert len(data_events) > 0
    assert any(log["event_type"] == "action_generated" for log in data_events)
