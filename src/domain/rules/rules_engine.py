"""Domain Rules Engine.

Pure, side-effect-free functions evaluating business rules for candidates
and school routes. These functions do not query databases or run network requests;
they operate purely on memory representations of the domain entities, ensuring
reusability and testability.
"""

from __future__ import annotations

from datetime import datetime, timezone
import logging

from src import config
from src.domain.action_hash import generate_action_hash
from src.domain.scoring import (
    calculate_candidate_score,
    calculate_school_route_score,
)

logger = logging.getLogger(__name__)


class ProposedAction:
    """In-memory representation of an action computed by the rules engine."""

    def __init__(
        self,
        action_type: str,
        target_type: str,
        target_id: str,
        reason: str,
        priority_score: float,
    ):
        self.action_type = action_type
        self.target_type = target_type
        self.target_id = target_id
        self.reason = reason
        self.priority_score = priority_score
        self.action_hash = generate_action_hash(
            action_type=action_type,
            target_type=target_type,
            target_id=target_id,
            reason=reason,
        )

    def __repr__(self) -> str:
        return (
            f"ProposedAction({self.action_type!r}, target={self.target_type!r}:{self.target_id!r}, "
            f"score={self.priority_score}, hash={self.action_hash[:8]}...)"
        )


def evaluate_candidate(
    app: any,  # Application model instance
    events: list[any],  # List of Event model instances for this candidate
    school_route: any | None,  # Linked SchoolRoute model instance, if any
    is_duplicate: bool,
    is_canonical: bool,
    canonical_app_id: str | None,
    current_time: datetime | None = None,
) -> list[ProposedAction]:
    """Evaluate business rules for a single candidate application.

    Returns a list of proposed actions.
    """
    if current_time is None:
        current_time = datetime.now(timezone.utc)

    actions: list[ProposedAction] = []

    # 1. Academy Lane Gate (Rule 3.1)
    if app.academy_lane.strip().lower() not in config.ALLOWED_ACADEMY_LANES:
        # Candidate is out of scope. Skip all other evaluation.
        score = calculate_candidate_score(
            academy_lane=app.academy_lane,
            has_artifact=bool(app.artifact_url),
            technical_evidence=app.technical_evidence,
            has_compensation=bool(app.compensation_expectation),
            email_bounced=False,
            is_stale=False,
            ct_overlap=app.ct_overlap,
            earliest_start=app.earliest_start,
            current_time=current_time,
        )
        actions.append(
            ProposedAction(
                action_type="review_out_of_scope",
                target_type="candidate",
                target_id=app.application_id,
                reason=f"Candidate is outside allowed academy lanes. Lane: '{app.academy_lane}'.",
                priority_score=score,
            )
        )
        return actions

    # 2. Duplicate Candidate Handling (Rule 3.2)
    if is_duplicate and not is_canonical:
        # Non-canonical duplicate. Generate merge action, and halt further rules.
        score = 90.0  # Merge actions are high priority to clean up the queue
        actions.append(
            ProposedAction(
                action_type="merge_duplicate_application",
                target_type="candidate",
                target_id=app.application_id,
                reason=f"Duplicate candidate of canonical application: '{canonical_app_id}'.",
                priority_score=score,
            )
        )
        return actions

    # Gather key event facts
    email_bounced = any(e.type == "email_bounced" for e in events)

    # Latest event detection for staleness (Rule 3.5)
    latest_event_time = app.submitted_at
    if events:
        # Make sure comparison is timezone-aware
        event_times = []
        for e in events:
            t = e.occurred_at
            if t.tzinfo is None:
                t = t.replace(tzinfo=timezone.utc)
            event_times.append(t)
        latest_event_time = max(event_times)

    if latest_event_time.tzinfo is None:
        latest_event_time = latest_event_time.replace(tzinfo=timezone.utc)

    days_since_last_activity = (current_time - latest_event_time).days

    is_very_stale = (
        days_since_last_activity
        >= config.STALE_CANDIDATE_DAYS * config.VERY_STALE_CANDIDATE_MULTIPLIER
    )
    is_stale = (
        days_since_last_activity >= config.STALE_CANDIDATE_DAYS
        and not is_very_stale
    )

    # 3. Missing Evidence Logic (Rule 3.3)
    has_artifact = bool(app.artifact_url)
    weak_evidence = False
    if app.technical_evidence:
        ev_lower = app.technical_evidence.lower()
        weak_evidence = any(
            phrase in ev_lower for phrase in config.WEAK_EVIDENCE_PHRASES
        )

    # 4. Missing Compensation Logic (Rule 3.4)
    has_compensation = bool(app.compensation_expectation)

    # Compute candidate score for general actions
    score = calculate_candidate_score(
        academy_lane=app.academy_lane,
        has_artifact=has_artifact,
        technical_evidence=app.technical_evidence,
        has_compensation=has_compensation,
        email_bounced=email_bounced,
        is_stale=is_stale or is_very_stale,
        ct_overlap=app.ct_overlap,
        earliest_start=app.earliest_start,
        current_time=current_time,
    )

    # Add missing evidence actions
    if not has_artifact:
        actions.append(
            ProposedAction(
                action_type="request_artifact",
                target_type="candidate",
                target_id=app.application_id,
                reason="Candidate did not provide a working artifact URL.",
                priority_score=score,
            )
        )
    elif weak_evidence:
        actions.append(
            ProposedAction(
                action_type="flag_weak_evidence",
                target_type="candidate",
                target_id=app.application_id,
                reason=f"Technical evidence references weak or missing items: '{app.technical_evidence}'.",
                priority_score=score,
            )
        )

    # Add missing compensation action (prevents advancement)
    if not has_compensation:
        actions.append(
            ProposedAction(
                action_type="request_compensation_expectation",
                target_type="candidate",
                target_id=app.application_id,
                reason="Compensation expectation is missing.",
                priority_score=score,
            )
        )

    # 5. Stale Candidate Logic (Rule 3.5)
    if is_very_stale:
        actions.append(
            ProposedAction(
                action_type="close_as_stale",
                target_type="candidate",
                target_id=app.application_id,
                reason=f"Candidate has no activity for {days_since_last_activity} days (threshold: {config.STALE_CANDIDATE_DAYS * config.VERY_STALE_CANDIDATE_MULTIPLIER} days).",
                priority_score=score,
            )
        )
    elif is_stale:
        actions.append(
            ProposedAction(
                action_type="follow_up_candidate",
                target_type="candidate",
                target_id=app.application_id,
                reason=f"Candidate has no activity for {days_since_last_activity} days (threshold: {config.STALE_CANDIDATE_DAYS} days).",
                priority_score=score,
            )
        )

    # 6. Failed Communication (Rule 3.6)
    if email_bounced:
        actions.append(
            ProposedAction(
                action_type="retry_contact",
                target_type="candidate",
                target_id=app.application_id,
                reason="Previous email bounced when sending communications.",
                priority_score=score,
            )
        )
        if school_route and school_route.status == "bounced_route":
            actions.append(
                ProposedAction(
                    action_type="verify_contact_route",
                    target_type="candidate",
                    target_id=app.application_id,
                    reason=f"Candidate contact bounced and school route '{school_route.source_lane_id}' is also marked as bounced.",
                    priority_score=score,
                )
            )

    return actions


def evaluate_school_route(
    route: any,  # SchoolRoute model instance
    retry_count: int,  # Count of previous retry attempts from event log
    current_time: datetime | None = None,
) -> list[ProposedAction]:
    """Evaluate business rules for a single school route relationship.

    Returns a list of proposed actions.
    """
    if current_time is None:
        current_time = datetime.now(timezone.utc)

    actions: list[ProposedAction] = []
    status_lower = route.status.strip().lower()

    # Determine staleness of relationship
    is_stale_relationship = False
    if route.last_contact_at:
        last_contact = route.last_contact_at
        if last_contact.tzinfo is None:
            last_contact = last_contact.replace(tzinfo=timezone.utc)

        days_since_contact = (current_time - last_contact).days
        if days_since_contact >= config.STALE_SCHOOL_ROUTE_DAYS:
            is_stale_relationship = True

    score = calculate_school_route_score(
        status=route.status,
        portal_required=route.portal_required,
        cost_blocker=route.cost_blocker,
        is_stale_relationship=is_stale_relationship,
        retry_count=retry_count,
    )

    # 1. Bounced Route Handling (Rule 3.7)
    if status_lower == "bounced_route":
        if retry_count < config.MAX_SCHOOL_ROUTE_RETRIES:
            actions.append(
                ProposedAction(
                    action_type="retry_contact_route",
                    target_type="school_route",
                    target_id=route.source_lane_id,
                    reason=f"Contact route bounced. Attempting retry {retry_count + 1} of {config.MAX_SCHOOL_ROUTE_RETRIES}.",
                    priority_score=score,
                )
            )
        else:
            actions.append(
                ProposedAction(
                    action_type="escalate_school_route",
                    target_type="school_route",
                    target_id=route.source_lane_id,
                    reason=f"Contact route bounced and retry limit ({config.MAX_SCHOOL_ROUTE_RETRIES}) has been exhausted.",
                    priority_score=score,
                )
            )

    # 2. Portal Required Handling
    if route.portal_required or status_lower == "portal_required":
        actions.append(
            ProposedAction(
                action_type="register_portal",
                target_type="school_route",
                target_id=route.source_lane_id,
                reason="Institution requires custom employer portal registration.",
                priority_score=score,
            )
        )

    # 3. Cost Blocker Handling
    if route.cost_blocker:
        actions.append(
            ProposedAction(
                action_type="review_cost_blocker",
                target_type="school_route",
                target_id=route.source_lane_id,
                reason="Institution has a cost blocker or posting fee requirement.",
                priority_score=score,
            )
        )

    # 4. Stale School Relationship Handling
    if is_stale_relationship:
        actions.append(
            ProposedAction(
                action_type="refresh_school_relationship",
                target_type="school_route",
                target_id=route.source_lane_id,
                reason=f"School route relationship has not been contacted for more than {config.STALE_SCHOOL_ROUTE_DAYS} days.",
                priority_score=score,
            )
        )

    return actions
