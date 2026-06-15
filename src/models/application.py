"""Application ORM model.

Represents a candidate's submission to the Revenue Captain pipeline.
Primary key is the externally-provided application_id from the input JSON.

Design decisions:
- application_id is TEXT (not auto-increment) because it originates from
  the upstream system and must be preserved for traceability.
- compensation_expectation is nullable TEXT — absence triggers a business
  rule that generates a request_compensation_expectation action.
- Indexes on (candidate_name, school) support duplicate detection queries.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import Base


class Application(Base):
    __tablename__ = "applications"

    application_id: Mapped[str] = mapped_column(
        String(64), primary_key=True
    )
    candidate_name: Mapped[str] = mapped_column(String(256), nullable=False)
    school: Mapped[str] = mapped_column(String(256), nullable=False)
    program: Mapped[str] = mapped_column(String(256), nullable=False)
    academy_lane: Mapped[str] = mapped_column(String(128), nullable=False)
    submitted_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    artifact_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    technical_evidence: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )
    compensation_expectation: Mapped[str | None] = mapped_column(
        String(64), nullable=True
    )
    ct_overlap: Mapped[str | None] = mapped_column(String(64), nullable=True)
    earliest_start: Mapped[str | None] = mapped_column(
        String(32), nullable=True
    )

    # Relationships
    events: Mapped[list["Event"]] = relationship(  # type: ignore[name-defined]
        "Event", back_populates="application", lazy="selectin"
    )

    __table_args__ = (
        Index("ix_app_candidate_school", "candidate_name", "school"),
        Index("ix_app_academy_lane", "academy_lane"),
        Index("ix_app_submitted_at", "submitted_at"),
    )

    def __repr__(self) -> str:
        return (
            f"<Application(id={self.application_id!r}, "
            f"candidate={self.candidate_name!r}, "
            f"school={self.school!r})>"
        )
