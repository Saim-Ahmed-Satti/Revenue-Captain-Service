"""EventLog Repository.

Encapsulates database access for the append-only EventLog.
"""

from __future__ import annotations

from sqlalchemy.orm import Session
from src.models.event_log import EventLog


class EventLogRepository:
    def __init__(self, db: Session):
        self.db = db

    def save(self, log_entry: EventLog) -> EventLog:
        """Save a new EventLog entry.

        This is append-only. Rows are never updated or deleted.
        """
        self.db.add(log_entry)
        self.db.flush()
        return log_entry

    def get_by_run_id(self, worker_run_id: str) -> list[EventLog]:
        """Fetch all logs generated during a specific worker run."""
        return (
            self.db.query(EventLog)
            .filter(EventLog.worker_run_id == worker_run_id)
            .all()
        )

    def count_school_route_retries(self, source_lane_id: str) -> int:
        """Count the number of retry attempts made for a given school route.

        Queries the append-only logs for 'route_retry_attempted' events for
        the given target school route ID.
        """
        return (
            self.db.query(EventLog)
            .filter(
                EventLog.target_type == "school_route",
                EventLog.target_id == source_lane_id,
                EventLog.event_type == "route_retry_attempted",
            )
            .count()
        )

    def get_logs_by_target(self, target_type: str, target_id: str) -> list[EventLog]:
        """Fetch the full audit trail for a specific target."""
        return (
            self.db.query(EventLog)
            .filter(
                EventLog.target_type == target_type,
                EventLog.target_id == target_id,
            )
            .order_by(EventLog.created_at.asc())
            .all()
        )
