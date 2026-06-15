"""School Route Service.

Orchestrates loading school routes, fetching retry counts from the audit log,
and executing school route domain rules.
"""

from __future__ import annotations

from datetime import datetime, timezone
import logging

from sqlalchemy.orm import Session

from src.domain.rules.rules_engine import ProposedAction, evaluate_school_route
from src.repositories.event_log_repo import EventLogRepository
from src.repositories.school_route_repo import SchoolRouteRepository

logger = logging.getLogger(__name__)


class SchoolRouteService:
    def __init__(self, db: Session):
        self.db = db
        self.route_repo = SchoolRouteRepository(db)
        self.log_repo = EventLogRepository(db)

    def evaluate_school_routes(
        self, current_time: datetime | None = None
    ) -> list[tuple[any, list[ProposedAction]]]:
        """Load and evaluate all school routes.

        Fetches history from EventLog to find previous route retry attempts.

        Returns:
            A list of tuples: (school_route_instance, list_of_proposed_actions)
        """
        if current_time is None:
            current_time = datetime.now(timezone.utc)

        routes = self.route_repo.get_all()
        evaluation_results: list[tuple[any, list[ProposedAction]]] = []

        for route in routes:
            # Query append-only logs for how many retries have been attempted
            retry_count = self.log_repo.count_school_route_retries(
                route.source_lane_id
            )

            proposed = evaluate_school_route(
                route=route,
                retry_count=retry_count,
                current_time=current_time,
            )
            evaluation_results.append((route, proposed))

        return evaluation_results
