"""Candidate Service.

Orchestrates loading candidates, identifying duplicates across the entire set,
matching applications to school routes, and executing the candidate domain rules.
"""

from __future__ import annotations

from datetime import datetime, timezone
import logging

from sqlalchemy.orm import Session

from src.domain.rules.rules_engine import ProposedAction, evaluate_candidate
from src.repositories.application_repo import ApplicationRepository
from src.repositories.school_route_repo import SchoolRouteRepository

logger = logging.getLogger(__name__)


class CandidateService:
    def __init__(self, db: Session):
        self.db = db
        self.app_repo = ApplicationRepository(db)
        self.route_repo = SchoolRouteRepository(db)

    def evaluate_candidates(
        self, current_time: datetime | None = None
    ) -> list[tuple[any, list[ProposedAction]]]:
        """Load and evaluate all applications in the database.

        Identifies duplicates dynamically, resolves school routes, and
        applies domain business rules.

        Returns:
            A list of tuples: (application_instance, list_of_proposed_actions)
        """
        if current_time is None:
            current_time = datetime.now(timezone.utc)

        apps = self.app_repo.get_all()
        routes = self.route_repo.get_all()

        # Map school routes by institution for O(1) lookup
        # Using case-insensitive keys
        route_map = {r.institution.strip().lower(): r for r in routes}

        # Identify duplicates across the loaded application set
        # A candidate is duplicate if:
        # - same (name, school) - case-insensitive
        # - OR same artifact_url (if non-empty)
        # We group indices by these duplicate keys, then select the canonical
        # (earliest submitted_at) application for each group.
        
        # Helper to make datetime timezone-aware
        def ensure_tz(dt: datetime) -> datetime:
            if dt.tzinfo is None:
                return dt.replace(tzinfo=timezone.utc)
            return dt

        # Group applications
        groups: list[list[any]] = []

        for app in apps:
            # Check if this app fits into an existing duplicate group
            matched_group = None
            for group in groups:
                for existing in group:
                    # Match 1: Name + School
                    name_match = (
                        app.candidate_name.strip().lower()
                        == existing.candidate_name.strip().lower()
                    )
                    school_match = (
                        app.school.strip().lower()
                        == existing.school.strip().lower()
                    )
                    
                    # Match 2: Artifact URL
                    url_match = False
                    if app.artifact_url and existing.artifact_url:
                        url_match = (
                            app.artifact_url.strip().lower()
                            == existing.artifact_url.strip().lower()
                        )

                    if (name_match and school_match) or url_match:
                        matched_group = group
                        break
                if matched_group:
                    break

            if matched_group is not None:
                matched_group.append(app)
            else:
                groups.append([app])

        # For each group, find the canonical app and list duplicates
        canonical_map: dict[str, str] = {}  # app_id -> canonical_app_id
        is_duplicate_map: dict[str, bool] = {}  # app_id -> is_duplicate
        is_canonical_map: dict[str, bool] = {}  # app_id -> is_canonical

        for group in groups:
            if len(group) == 1:
                app_id = group[0].application_id
                canonical_map[app_id] = app_id
                is_duplicate_map[app_id] = False
                is_canonical_map[app_id] = True
            else:
                # Find canonical (earliest submitted_at)
                canonical_app = min(
                    group, key=lambda x: ensure_tz(x.submitted_at)
                )
                canonical_id = canonical_app.application_id
                
                for app in group:
                    app_id = app.application_id
                    canonical_map[app_id] = canonical_id
                    is_canonical_map[app_id] = (app_id == canonical_id)
                    is_duplicate_map[app_id] = True

        evaluation_results: list[tuple[any, list[ProposedAction]]] = []

        for app in apps:
            app_id = app.application_id
            
            # Resolve school route relationship
            school_key = app.school.strip().lower() if app.school else ""
            linked_route = route_map.get(school_key)

            # Evaluate rules
            proposed = evaluate_candidate(
                app=app,
                events=app.events,
                school_route=linked_route,
                is_duplicate=is_duplicate_map[app_id],
                is_canonical=is_canonical_map[app_id],
                canonical_app_id=canonical_map[app_id],
                current_time=current_time,
            )
            evaluation_results.append((app, proposed))

        return evaluation_results
