"""SQLAlchemy declarative base for all ORM models."""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base class for all Revenue Captain ORM models.

    Using the modern DeclarativeBase (SQLAlchemy 2.0 style) for
    type-checker compatibility and forward compatibility.
    """

    pass
