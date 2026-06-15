"""SchoolRoute ORM model.

Represents a school/career-office communication channel.

Design decisions:
- source_lane_id is the PK (upstream identifier).
- institution is indexed for the join with applications.school.
- status is indexed for quick filtering of problem routes (bounced, portal_required).
- portal_required and cost_blocker are booleans — these are binary flags in the
  input data that drive distinct business rule paths.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, DateTime, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base


class SchoolRoute(Base):
    __tablename__ = "school_routes"

    source_lane_id: Mapped[str] = mapped_column(
        String(128), primary_key=True
    )
    source_type: Mapped[str] = mapped_column(String(64), nullable=False)
    institution: Mapped[str] = mapped_column(String(256), nullable=False)
    route: Mapped[str] = mapped_column(String(64), nullable=False)
    contact: Mapped[str] = mapped_column(Text, nullable=False)
    portal_required: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    cost_blocker: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    last_contact_at: Mapped[datetime | None] = mapped_column(
        DateTime, nullable=True
    )
    status: Mapped[str] = mapped_column(String(64), nullable=False)

    __table_args__ = (
        Index("ix_route_institution", "institution"),
        Index("ix_route_status", "status"),
    )

    def __repr__(self) -> str:
        return (
            f"<SchoolRoute(id={self.source_lane_id!r}, "
            f"institution={self.institution!r}, "
            f"status={self.status!r})>"
        )
