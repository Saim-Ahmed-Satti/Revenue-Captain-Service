"""Event ORM model.

Represents an immutable lifecycle event associated with an application.
Events are append-only facts — they are never updated or deleted.

Design decisions:
- event_id is TEXT PK from the upstream system.
- Foreign key to applications.application_id with an index for fast lookups.
- Index on (application_id, occurred_at) supports "latest event" queries
  used by stale detection.
- Index on type supports "has email_bounced?" queries.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import Base


class Event(Base):
    __tablename__ = "events"

    event_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    application_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("applications.application_id"),
        nullable=False,
    )
    type: Mapped[str] = mapped_column(String(128), nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    channel: Mapped[str | None] = mapped_column(String(64), nullable=True)
    evidence: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relationships
    application: Mapped["Application"] = relationship(  # type: ignore[name-defined]
        "Application", back_populates="events"
    )

    __table_args__ = (
        Index("ix_event_app_occurred", "application_id", "occurred_at"),
        Index("ix_event_type", "type"),
    )

    def __repr__(self) -> str:
        return (
            f"<Event(id={self.event_id!r}, app={self.application_id!r}, "
            f"type={self.type!r})>"
        )
