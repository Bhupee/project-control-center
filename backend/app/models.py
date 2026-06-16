"""SQLAlchemy ORM models."""
from __future__ import annotations

from datetime import date

from sqlalchemy import Boolean, Column, Date, JSON, String, Text

from .database import Base


class Project(Base):
    """A registered project in the control center."""

    __tablename__ = "projects"

    id = Column(String(64), primary_key=True, index=True)
    name = Column(String(256), nullable=False)
    path = Column(Text, nullable=False)
    language = Column(String(64), nullable=False, default="Unknown")
    description = Column(Text, nullable=False, default="")
    tags = Column(JSON, nullable=False, default=list)
    registered = Column(Date, nullable=False, default=date.today)
    is_sample = Column(Boolean, nullable=False, default=False)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Project id={self.id!r} name={self.name!r}>"
