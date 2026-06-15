"""EventLog ORM model.

Append-only audit trail for all worker decisions. Every evaluation,
action generation, and deduplication is logged here.

Design decisions:
- Append-only: rows are never updated or deleted. This guarantees a
  complete, tamper-evident history of worker behavior.
- worker_run_id groups all log entries for a single worker execution,
  enabling post-mortem analysis ("what did run X do?").
- event_type captures the kind of decision (e.g., 'action_generated',
  'action_deduplicated', 'rule_evaluated', 'route_retry_attempted').
- target_type + target_id identify what was being evaluated.
"""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import DateTime, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base


class EventLog(Base):
    __tablename__ = "event_log"

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )
    worker_run_id: Mapped[str] = mapped_column(String(64), nullable=False)
    event_type: Mapped[str] = mapped_column(String(128), nullable=False)
    target_type: Mapped[str] = mapped_column(String(32), nullable=False)
    target_id: Mapped[str] = mapped_column(String(128), nullable=False)
    detail: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    __table_args__ = (
        Index("ix_log_worker_run", "worker_run_id"),
        Index("ix_log_target", "target_type", "target_id"),
        Index("ix_log_event_type", "event_type"),
    )

    def __repr__(self) -> str:
        return (
            f"<EventLog(id={self.id}, run={self.worker_run_id!r}, "
            f"type={self.event_type!r}, "
            f"target={self.target_type!r}:{self.target_id!r})>"
        )
