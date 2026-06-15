"""SchoolRoute Repository.

Encapsulates database access for the SchoolRoute model.
"""

from __future__ import annotations

from sqlalchemy.orm import Session
from src.models.school_route import SchoolRoute


class SchoolRouteRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, source_lane_id: str) -> SchoolRoute | None:
        """Fetch a single SchoolRoute by its unique source lane ID."""
        return self.db.query(SchoolRoute).filter(
            SchoolRoute.source_lane_id == source_lane_id
        ).first()

    def get_by_institution(self, institution: str) -> SchoolRoute | None:
        """Fetch a school route by its institution name (case-insensitive)."""
        return (
            self.db.query(SchoolRoute)
            .filter(SchoolRoute.institution == institution)
            .first()
        )

    def get_all(self) -> list[SchoolRoute]:
        """Fetch all SchoolRoutes in the database."""
        return self.db.query(SchoolRoute).all()

    def save(self, school_route: SchoolRoute) -> SchoolRoute:
        self.db.add(school_route)
        self.db.flush()
        return school_route
