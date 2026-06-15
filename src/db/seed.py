"""JSON data ingest and database seeding.

Loads applications.json, events.json, and school_routes.json into the
SQLite database. Designed to be called once during initial setup or
after a fresh database creation.

Design decisions:
- Uses Pydantic schemas for validation during ingest. If the JSON data
  has unexpected fields or invalid types, we get clear errors immediately
  rather than silent corruption in the database.
- Uses merge() instead of add() so re-running seed on an existing database
  updates records rather than raising IntegrityError. This makes the seed
  operation idempotent.
- Processes files in dependency order: applications first (because events
  have a FK to applications), then events, then school_routes.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path

from sqlalchemy.orm import Session

from src.config import DATA_DIR
from src.models.application import Application
from src.models.event import Event
from src.models.school_route import SchoolRoute
from src.schemas.application import ApplicationCreate
from src.schemas.event import EventCreate
from src.schemas.school_route import SchoolRouteCreate

logger = logging.getLogger(__name__)


def _load_json(filename: str, data_dir: Path = DATA_DIR) -> list[dict]:
    """Load and parse a JSON file from the data directory.

    Raises FileNotFoundError with a helpful message if the file is missing.
    """
    filepath = data_dir / filename
    if not filepath.exists():
        raise FileNotFoundError(
            f"Data file not found: {filepath}. "
            f"Ensure {filename} exists in {data_dir}."
        )
    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)
    logger.info("Loaded %d records from %s", len(data), filepath.name)
    return data


def seed_applications(db: Session, data_dir: Path = DATA_DIR) -> int:
    """Ingest applications.json into the applications table.

    Returns the number of records processed.
    """
    raw_data = _load_json("applications.json", data_dir)
    count = 0
    for record in raw_data:
        validated = ApplicationCreate(**record)
        app = Application(
            application_id=validated.application_id,
            candidate_name=validated.candidate_name,
            school=validated.school,
            program=validated.program,
            academy_lane=validated.academy_lane,
            submitted_at=validated.submitted_at,
            artifact_url=validated.artifact_url,
            technical_evidence=validated.technical_evidence,
            compensation_expectation=validated.compensation_expectation,
            ct_overlap=validated.ct_overlap,
            earliest_start=validated.earliest_start,
        )
        db.merge(app)
        count += 1
    db.flush()
    logger.info("Seeded %d applications", count)
    return count


def seed_events(db: Session, data_dir: Path = DATA_DIR) -> int:
    """Ingest events.json into the events table.

    Must be called after seed_applications() due to FK constraint.
    Returns the number of records processed.
    """
    raw_data = _load_json("events.json", data_dir)
    count = 0
    for record in raw_data:
        validated = EventCreate(**record)
        evt = Event(
            event_id=validated.event_id,
            application_id=validated.application_id,
            type=validated.type,
            occurred_at=validated.occurred_at,
            channel=validated.channel,
            evidence=validated.evidence,
        )
        db.merge(evt)
        count += 1
    db.flush()
    logger.info("Seeded %d events", count)
    return count


def seed_school_routes(db: Session, data_dir: Path = DATA_DIR) -> int:
    """Ingest school_routes.json into the school_routes table.

    Returns the number of records processed.
    """
    raw_data = _load_json("school_routes.json", data_dir)
    count = 0
    for record in raw_data:
        validated = SchoolRouteCreate(**record)
        route = SchoolRoute(
            source_lane_id=validated.source_lane_id,
            source_type=validated.source_type,
            institution=validated.institution,
            route=validated.route,
            contact=validated.contact,
            portal_required=validated.portal_required,
            cost_blocker=validated.cost_blocker,
            last_contact_at=validated.last_contact_at,
            status=validated.status,
        )
        db.merge(route)
        count += 1
    db.flush()
    logger.info("Seeded %d school routes", count)
    return count


def seed_all(db: Session, data_dir: Path = DATA_DIR) -> dict[str, int]:
    """Run all seed operations in dependency order.

    Returns a summary dict with counts of records seeded per entity.
    """
    results = {
        "applications": seed_applications(db, data_dir),
        "events": seed_events(db, data_dir),
        "school_routes": seed_school_routes(db, data_dir),
    }
    db.commit()
    logger.info("Seeding complete: %s", results)
    return results
