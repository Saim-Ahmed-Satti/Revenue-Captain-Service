"""Event Repository.

Encapsulates database access for the Event model.
"""

from __future__ import annotations

from sqlalchemy.orm import Session
from src.models.event import Event


class EventRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, event_id: str) -> Event | None:
        """Fetch a single Event by its unique ID."""
        return self.db.query(Event).filter(Event.event_id == event_id).first()

    def get_by_application_id(self, application_id: str) -> list[Event]:
        """Fetch all Events associated with a specific Application ID."""
        return (
            self.db.query(Event)
            .filter(Event.application_id == application_id)
            .order_by(Event.occurred_at.asc())
            .all()
        )

    def save(self, event: Event) -> Event:
        self.db.add(event)
        self.db.flush()
        return event
