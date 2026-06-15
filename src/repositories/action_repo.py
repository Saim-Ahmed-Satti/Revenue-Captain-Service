"""ProcessedAction Repository.

Encapsulates database access for computed ProcessedActions.
"""

from __future__ import annotations

from sqlalchemy.orm import Session
from src.models.processed_action import ProcessedAction


class ActionRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, action_id: int) -> ProcessedAction | None:
        """Fetch a single action by its primary key."""
        return self.db.query(ProcessedAction).filter(
            ProcessedAction.id == action_id
        ).first()

    def get_by_hash(self, action_hash: str) -> ProcessedAction | None:
        """Fetch an action by its unique hash. Useful for idempotency checks."""
        return self.db.query(ProcessedAction).filter(
            ProcessedAction.action_hash == action_hash
        ).first()

    def get_pending_by_target(
        self, target_type: str, target_id: str
    ) -> list[ProcessedAction]:
        """Fetch all pending actions for a specific target."""
        return (
            self.db.query(ProcessedAction)
            .filter(
                ProcessedAction.target_type == target_type,
                ProcessedAction.target_id == target_id,
                ProcessedAction.status == "pending",
            )
            .all()
        )

    def get_pending_queue(self, target_type: str) -> list[ProcessedAction]:
        """Fetch all pending actions of a certain target type.

        Sorted by priority_score descending (highest urgency first).
        """
        return (
            self.db.query(ProcessedAction)
            .filter(
                ProcessedAction.target_type == target_type,
                ProcessedAction.status == "pending",
            )
            .order_by(ProcessedAction.priority_score.desc())
            .all()
        )

    def mark_as_superseded_except_run(
        self, target_type: str, target_id: str, current_run_id: str
    ) -> int:
        """Mark previous pending actions for a target as superseded.

        This ensures that when a new worker run computes new actions for a target,
        any older unresolved actions that weren't generated in the current run
        are marked as 'superseded' to clean up the queue.

        Returns:
            The number of records updated.
        """
        updated = (
            self.db.query(ProcessedAction)
            .filter(
                ProcessedAction.target_type == target_type,
                ProcessedAction.target_id == target_id,
                ProcessedAction.status == "pending",
                ProcessedAction.worker_run_id != current_run_id,
            )
            .update({ProcessedAction.status: "superseded"}, synchronize_session=False)
        )
        self.db.flush()
        return updated

    def save(self, action: ProcessedAction) -> ProcessedAction:
        """Save a ProcessedAction."""
        self.db.add(action)
        self.db.flush()
        return action
