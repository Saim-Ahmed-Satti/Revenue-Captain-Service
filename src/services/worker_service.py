"""Worker Service.

The primary background orchestration engine. Generates a run ID, evaluates
all entities, writes new pending actions (deduplicating via action hashes),
supersedes outdated actions, and writes a full audit trail to the EventLog.
"""

from __future__ import annotations

from datetime import datetime, timezone
import logging
import uuid

from sqlalchemy.orm import Session

from src.models.processed_action import ProcessedAction
from src.models.event_log import EventLog
from src.repositories.action_repo import ActionRepository
from src.repositories.event_log_repo import EventLogRepository
from src.services.candidate_service import CandidateService
from src.services.school_route_service import SchoolRouteService
from src.schemas.worker import WorkerRunResponse

logger = logging.getLogger(__name__)


class WorkerService:
    def __init__(self, db: Session):
        self.db = db
        self.candidate_service = CandidateService(db)
        self.school_route_service = SchoolRouteService(db)
        self.action_repo = ActionRepository(db)
        self.log_repo = EventLogRepository(db)

    def run(self, current_time: datetime | None = None) -> WorkerRunResponse:
        """Execute the Revenue Captain evaluation pipeline.

        This function is idempotent and safe to rerun concurrently or sequentially.
        """
        started_at = datetime.now(timezone.utc)
        if current_time is None:
            current_time = started_at

        # 1. Initialize Worker Run ID
        worker_run_id = str(uuid.uuid4())
        logger.info("Starting worker run %s", worker_run_id)

        # Log worker start
        self.log_repo.save(
            EventLog(
                worker_run_id=worker_run_id,
                event_type="worker_started",
                target_type="system",
                target_id="worker",
                detail=f"Worker run started at {started_at.isoformat()}",
                created_at=current_time,
            )
        )

        # 2. Evaluate Candidates
        candidate_results = self.candidate_service.evaluate_candidates(
            current_time=current_time
        )
        # 3. Evaluate School Routes
        route_results = self.school_route_service.evaluate_school_routes(
            current_time=current_time
        )

        actions_generated = 0
        actions_deduplicated = 0

        # Process Candidate Actions
        for app, proposed_actions in candidate_results:
            for proposed in proposed_actions:
                # Idempotency check via Action Hash (Rule 3.8)
                existing = self.action_repo.get_by_hash(proposed.action_hash)
                if existing:
                    actions_deduplicated += 1
                    
                    # Update run ID so it is not swept as superseded.
                    # Reactivate if it was previously completed or superseded.
                    existing.worker_run_id = worker_run_id
                    if existing.status != "pending":
                        existing.status = "pending"
                    self.action_repo.save(existing)

                    self.log_repo.save(
                        EventLog(
                            worker_run_id=worker_run_id,
                            event_type="action_deduplicated",
                            target_type="candidate",
                            target_id=app.application_id,
                            detail=(
                                f"Skipped duplicate action '{proposed.action_type}' (reason: '{proposed.reason}'). "
                                f"Existing action ID: {existing.id}, updated status: {existing.status}."
                            ),
                            created_at=current_time,
                        )
                    )
                else:
                    # Insert new action
                    new_action = ProcessedAction(
                        action_hash=proposed.action_hash,
                        action_type=proposed.action_type,
                        target_type=proposed.target_type,
                        target_id=proposed.target_id,
                        reason=proposed.reason,
                        priority_score=proposed.priority_score,
                        status="pending",
                        worker_run_id=worker_run_id,
                        created_at=current_time,
                    )
                    self.action_repo.save(new_action)
                    actions_generated += 1

                    # Log generation details
                    self.log_repo.save(
                        EventLog(
                            worker_run_id=worker_run_id,
                            event_type="action_generated",
                            target_type="candidate",
                            target_id=app.application_id,
                            detail=f"Generated action '{proposed.action_type}' with priority {proposed.priority_score}. Reason: '{proposed.reason}'",
                            created_at=current_time,
                        )
                    )

            # Cleanup older pending actions for this candidate (supersede them)
            # e.g., if a candidate was stale but has now submitted an activity,
            # the stale action is no longer generated, so we supersede the old one.
            superseded_count = self.action_repo.mark_as_superseded_except_run(
                target_type="candidate",
                target_id=app.application_id,
                current_run_id=worker_run_id,
            )
            if superseded_count > 0:
                self.log_repo.save(
                    EventLog(
                        worker_run_id=worker_run_id,
                        event_type="actions_superseded",
                        target_type="candidate",
                        target_id=app.application_id,
                        detail=f"Superseded {superseded_count} older actions that were not regenerated in this run.",
                        created_at=current_time,
                    )
                )

        # Process School Route Actions
        for route, proposed_actions in route_results:
            for proposed in proposed_actions:
                # Idempotency check via Action Hash
                existing = self.action_repo.get_by_hash(proposed.action_hash)
                if existing:
                    actions_deduplicated += 1
                    
                    # Update run ID so it is not swept as superseded.
                    # Reactivate if it was previously completed or superseded.
                    existing.worker_run_id = worker_run_id
                    if existing.status != "pending":
                        existing.status = "pending"
                    self.action_repo.save(existing)

                    self.log_repo.save(
                        EventLog(
                            worker_run_id=worker_run_id,
                            event_type="action_deduplicated",
                            target_type="school_route",
                            target_id=route.source_lane_id,
                            detail=(
                                f"Skipped duplicate route action '{proposed.action_type}' (reason: '{proposed.reason}'). "
                                f"Existing action ID: {existing.id}, updated status: {existing.status}."
                            ),
                            created_at=current_time,
                        )
                    )
                else:
                    # Insert new action
                    new_action = ProcessedAction(
                        action_hash=proposed.action_hash,
                        action_type=proposed.action_type,
                        target_type=proposed.target_type,
                        target_id=proposed.target_id,
                        reason=proposed.reason,
                        priority_score=proposed.priority_score,
                        status="pending",
                        worker_run_id=worker_run_id,
                        created_at=current_time,
                    )
                    self.action_repo.save(new_action)
                    actions_generated += 1

                    # Log generation details
                    self.log_repo.save(
                        EventLog(
                            worker_run_id=worker_run_id,
                            event_type="action_generated",
                            target_type="school_route",
                            target_id=route.source_lane_id,
                            detail=f"Generated action '{proposed.action_type}' with priority {proposed.priority_score}. Reason: '{proposed.reason}'",
                            created_at=current_time,
                        )
                    )

                    # Increment route retry metric if this is a route retry action (Rule 3.9)
                    if proposed.action_type == "retry_contact_route":
                        self.log_repo.save(
                            EventLog(
                                worker_run_id=worker_run_id,
                                event_type="route_retry_attempted",
                                target_type="school_route",
                                target_id=route.source_lane_id,
                                detail=proposed.reason,
                                created_at=current_time,
                            )
                        )

            # Cleanup older pending actions for this school route
            superseded_count = self.action_repo.mark_as_superseded_except_run(
                target_type="school_route",
                target_id=route.source_lane_id,
                current_run_id=worker_run_id,
            )
            if superseded_count > 0:
                self.log_repo.save(
                    EventLog(
                        worker_run_id=worker_run_id,
                        event_type="actions_superseded",
                        target_type="school_route",
                        target_id=route.source_lane_id,
                        detail=f"Superseded {superseded_count} older actions that were not regenerated in this run.",
                        created_at=current_time,
                    )
                )

        completed_at = datetime.now(timezone.utc)
        self.log_repo.save(
            EventLog(
                worker_run_id=worker_run_id,
                event_type="worker_completed",
                target_type="system",
                target_id="worker",
                detail=(
                    f"Worker run completed in {(completed_at - started_at).total_seconds():.3f}s. "
                    f"Generated: {actions_generated}, Deduplicated: {actions_deduplicated}."
                ),
                created_at=current_time,
            )
        )

        logger.info(
            "Worker run %s finished. Generated: %d, Deduplicated: %d",
            worker_run_id,
            actions_generated,
            actions_deduplicated,
        )

        return WorkerRunResponse(
            worker_run_id=worker_run_id,
            started_at=started_at,
            completed_at=completed_at,
            actions_generated=actions_generated,
            actions_deduplicated=actions_deduplicated,
            applications_processed=len(candidate_results),
            school_routes_processed=len(route_results),
        )
