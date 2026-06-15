"""Queue Service.

Retrieves and formats ranked next-action queues for candidates and school routes.
"""

from __future__ import annotations

from sqlalchemy.orm import Session
from src.repositories.action_repo import ActionRepository
from src.schemas.action import ActionQueueResponse, ActionResponse


class QueueService:
    def __init__(self, db: Session):
        self.db = db
        self.action_repo = ActionRepository(db)

    def get_candidate_queue(self) -> ActionQueueResponse:
        """Retrieve the ranked queue of candidate actions."""
        pending_actions = self.action_repo.get_pending_queue(target_type="candidate")
        return ActionQueueResponse(
            target_type="candidate",
            total_count=len(pending_actions),
            actions=[
                ActionResponse.model_validate(act) for act in pending_actions
            ],
        )

    def get_school_route_queue(self) -> ActionQueueResponse:
        """Retrieve the ranked queue of school route actions."""
        pending_actions = self.action_repo.get_pending_queue(target_type="school_route")
        return ActionQueueResponse(
            target_type="school_route",
            total_count=len(pending_actions),
            actions=[
                ActionResponse.model_validate(act) for act in pending_actions
            ],
        )
