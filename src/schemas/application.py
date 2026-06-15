"""Pydantic schemas for Application.

ApplicationCreate: validates incoming JSON data during seed/ingest.
ApplicationResponse: serializes Application for API responses.

Design decisions:
- artifact_url and compensation_expectation use empty-string-to-None
  validators so that the JSON convention of "" for missing values is
  normalized to None in the domain layer.
- model_config uses from_attributes=True for seamless ORM → Pydantic
  conversion.
"""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, field_validator


class ApplicationCreate(BaseModel):
    """Schema for ingesting application data from JSON."""

    application_id: str
    candidate_name: str
    school: str
    program: str
    academy_lane: str
    submitted_at: datetime
    artifact_url: str | None = None
    technical_evidence: str | None = None
    compensation_expectation: str | None = None
    ct_overlap: str | None = None
    earliest_start: str | None = None

    @field_validator(
        "artifact_url",
        "technical_evidence",
        "compensation_expectation",
        "ct_overlap",
        "earliest_start",
        mode="before",
    )
    @classmethod
    def empty_string_to_none(cls, v: str | None) -> str | None:
        """Normalize empty strings to None.

        The input JSON uses "" to represent missing values. We convert
        these to None so downstream business rules can check `is None`
        uniformly.
        """
        if isinstance(v, str) and v.strip() == "":
            return None
        return v

    model_config = ConfigDict(extra="ignore")


class ApplicationResponse(BaseModel):
    """Schema for returning Application data in API responses."""

    application_id: str
    candidate_name: str
    school: str
    program: str
    academy_lane: str
    submitted_at: datetime
    artifact_url: str | None = None
    technical_evidence: str | None = None
    compensation_expectation: str | None = None
    ct_overlap: str | None = None
    earliest_start: str | None = None

    model_config = ConfigDict(from_attributes=True)
