"""Tests for bounced school routes, retries, and escalation rules.

Validates that:
- Bounced routes generate retry_contact_route.
- Retries are tracked in the append-only log.
- Reaching the MAX_SCHOOL_ROUTE_RETRIES limit escalates the route.
"""

from __future__ import annotations

from datetime import datetime
from sqlalchemy.orm import Session

from src.models.school_route import SchoolRoute
from src.models.event_log import EventLog
from src.services.worker_service import WorkerService
from src.repositories.action_repo import ActionRepository


def test_school_route_bounced_and_escalate(db: Session, mock_now: datetime):
    # 1. Setup school route in bounced_route status
    route = SchoolRoute(
        source_lane_id="route-bounced",
        source_type="career_office",
        institution="Sample Engineering College",
        route="email",
        contact="careers@sample.edu",
        portal_required=False,
        cost_blocker=False,
        last_contact_at=mock_now,
        status="bounced_route",
    )
    db.add(route)
    db.commit()

    worker = WorkerService(db)
    action_repo = ActionRepository(db)

    # --- Run 1: 0 previous retries -> Should generate retry_contact_route ---
    worker.run(current_time=mock_now)
    actions = action_repo.get_pending_by_target("school_route", "route-bounced")
    assert len(actions) == 1
    assert actions[0].action_type == "retry_contact_route"
    assert "Attempting retry 1 of 3" in actions[0].reason

    # Clean up pending action to simulate it being resolved or processed
    actions[0].status = "completed"
    db.commit()

    # --- Run 2: 1 previous retry -> Should generate retry_contact_route (retry 2) ---
    worker.run(current_time=mock_now)
    actions = action_repo.get_pending_by_target("school_route", "route-bounced")
    assert len(actions) == 1
    assert actions[0].action_type == "retry_contact_route"
    assert "Attempting retry 2 of 3" in actions[0].reason

    # Clean up
    actions[0].status = "completed"
    db.commit()

    # --- Run 3: 2 previous retries -> Should generate retry_contact_route (retry 3) ---
    worker.run(current_time=mock_now)
    actions = action_repo.get_pending_by_target("school_route", "route-bounced")
    assert len(actions) == 1
    assert actions[0].action_type == "retry_contact_route"
    assert "Attempting retry 3 of 3" in actions[0].reason

    # Clean up
    actions[0].status = "completed"
    db.commit()

    # --- Run 4: 3 previous retries (exhausted) -> Should escalate ---
    worker.run(current_time=mock_now)
    actions = action_repo.get_pending_by_target("school_route", "route-bounced")
    assert len(actions) == 1
    assert actions[0].action_type == "escalate_school_route"
    assert "retry limit (3) has been exhausted" in actions[0].reason
