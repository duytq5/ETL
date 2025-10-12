"""Course model."""

from sqlalchemy import Column, String, Text, JSON
from sqlalchemy.orm import relationship
from .base import Base
from .associations import concept_course_association


class Course(Base):
    """Course entity model.

    Represents a MOOC course with its metadata.
    Note: Resources will be added later as a separate table.
    """
    __tablename__ = "courses"

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    about = Column(Text)
    school_id = Column(String, nullable=True)  # Can be empty for now
    prerequisites = Column(JSON)
    extra_info = Column(JSON)

    # Relationships
    concepts = relationship(
        "Concept",
        secondary=concept_course_association,
        back_populates="courses"
    )

    def __repr__(self):
        return f"<Course(id='{self.id}', name='{self.name}')>"


__all__ = ['Course']