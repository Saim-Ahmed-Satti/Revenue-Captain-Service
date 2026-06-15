"""Tests for general School Route intelligence.

Validates that:
- Portal-required routes trigger register_portal actions.
- Cost blocker routes trigger review_cost_blocker actions.
- Stale contact dates trigger refresh_school_relationship actions.
"""

from __future__ import annotations

from datetime import datetime, timezone, timedelta
from sqlalchemy.orm import Session

from src.models.school_route import SchoolRoute
from src.services.worker_service import WorkerService
from src.repositories.action_repo import ActionRepository


def test_school_route_intelligence_rules(db: Session, mock_now: datetime):
    # 1. Setup school routes
    # Route 1: Portal required
    r_portal = SchoolRoute(
        source_lane_id="route-portal",
        source_type="portal",
        institution="Business School A",
        route="portal",
        contact="https://example.com/portal",
        portal_required=True,
        cost_blocker=False,
        last_contact_at=mock_now,
        status="portal_required",
    )
    # Route 2: Cost blocker
    r_cost = SchoolRoute(
        source_lane_id="route-cost",
        source_type="career_office",
        institution="Engineering School B",
        route="email",
        contact="careers@example.com",
        portal_required=False,
        cost_blocker=True,
        last_contact_at=mock_now,
        status="active",
    )
    # Route 3: Stale relationship (last contacted 35 days ago, threshold = 30)
    t_stale = mock_now - timedelta(days=35)
    r_stale = SchoolRoute(
        source_lane_id="route-stale",
        source_type="career_office",
        institution="Tech College C",
        route="email",
        contact="careers@tech.edu",
        portal_required=False,
        cost_blocker=False,
        last_contact_at=t_stale,
        status="active",
    )

    db.add_all([r_portal, r_cost, r_stale])
    db.commit()

    # Run Worker
    worker = WorkerService(db)
    worker.run(current_time=mock_now)

    action_repo = ActionRepository(db)

    # Verify portal actions
    acts_portal = action_repo.get_pending_by_target("school_route", "route-portal")
    assert len(acts_portal) == 1
    assert acts_portal[0].action_type == "register_portal"

    # Verify cost actions
    acts_cost = action_repo.get_pending_by_target("school_route", "route-cost")
    assert len(acts_cost) == 1
    assert acts_cost[0].action_type == "review_cost_blocker"

    # Verify stale relationship actions
    acts_stale = action_repo.get_pending_by_target("school_route", "route-stale")
    assert len(acts_stale) == 1
    assert acts_stale[0].action_type == "refresh_school_relationship"
