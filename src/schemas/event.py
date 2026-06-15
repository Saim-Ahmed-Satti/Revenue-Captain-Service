"""Pydantic schemas for Event.

EventCreate: validates incoming JSON data during seed/ingest.
EventResponse: serializes Event for API responses.
"""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, field_validator


class EventCreate(BaseModel):
    """Schema for ingesting event data from JSON."""

    event_id: str
    application_id: str
    type: str
    occurred_at: datetime
    channel: str | None = None
    evidence: str | None = None

    @field_validator("channel", "evidence", mode="before")
    @classmethod
    def empty_string_to_none(cls, v: str | None) -> str | None:
        if isinstance(v, str) and v.strip() == "":
            return None
        return v

    model_config = ConfigDict(extra="ignore")


class EventResponse(BaseModel):
    """Schema for returning Event data in API responses."""

    event_id: str
    application_id: str
    type: str
    occurred_at: datetime
    channel: str | None = None
    evidence: str | None = None

    model_config = ConfigDict(from_attributes=True)
