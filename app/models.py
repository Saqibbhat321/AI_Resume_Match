"""SQLAlchemy ORM models."""

from __future__ import annotations

from sqlalchemy import Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class Job(Base):
    """A single job posting.

    ``skills`` is stored as a simple comma-separated string to keep the schema
    beginner-friendly; it is parsed into a list at the service layer.
    """

    __tablename__ = "jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    company: Mapped[str] = mapped_column(String(255), nullable=False)
    location: Mapped[str] = mapped_column(String(255), default="")
    description: Mapped[str] = mapped_column(Text, default="")
    skills: Mapped[str] = mapped_column(Text, default="")

    def skills_list(self) -> list[str]:
        """Return the comma-separated skills as a clean list."""
        return [s.strip() for s in self.skills.split(",") if s.strip()]

    def searchable_text(self) -> str:
        """Combined text used to build the semantic embedding for this job."""
        return f"{self.title}. {self.company}. {self.skills}. {self.description}"
