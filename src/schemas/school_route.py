"""Pydantic schemas for SchoolRoute.

SchoolRouteCreate: validates incoming JSON data during seed/ingest.
SchoolRouteResponse: serializes SchoolRoute for API responses.
"""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class SchoolRouteCreate(BaseModel):
    """Schema for ingesting school route data from JSON."""

    source_lane_id: str
    source_type: str
    institution: str
    route: str
    contact: str
    portal_required: bool = False
    cost_blocker: bool = False
    last_contact_at: datetime | None = None
    status: str

    model_config = ConfigDict(extra="ignore")


class SchoolRouteResponse(BaseModel):
    """Schema for returning SchoolRoute data in API responses."""

    source_lane_id: str
    source_type: str
    institution: str
    route: str
    contact: str
    portal_required: bool
    cost_blocker: bool
    last_contact_at: datetime | None = None
    status: str

    model_config = ConfigDict(from_attributes=True)
