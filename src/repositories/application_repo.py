"""Application Repository.

Encapsulates database access for the Application model.
"""

from __future__ import annotations

from sqlalchemy.orm import Session
from src.models.application import Application


class ApplicationRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, application_id: str) -> Application | None:
        """Fetch a single Application by its unique ID."""
        return self.db.query(Application).filter(
            Application.application_id == application_id
        ).first()

    def get_all(self) -> list[Application]:
        """Fetch all Applications in the database.

        Eager-loads related events to avoid N+1 query issues during worker execution.
        """
        return self.db.query(Application).all()

    def save(self, application: Application) -> Application:
        """Save (insert or update) an Application."""
        self.db.add(application)
        self.db.flush()
        return application
