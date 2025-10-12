"""Concept model."""

from sqlalchemy import Column, String, JSON
from sqlalchemy.orm import relationship
from .base import Base
from .associations import concept_course_association


class Concept(Base):
    """Concept entity model.

    Represents fine-grained educational concepts extracted from course materials.
    ID format: K_{concept_name}_{field}
    """
    __tablename__ = "concepts"

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False, index=True)  # Indexed for joins with prerequisites
    field = Column(String, index=True)  # Indexed for joins with prerequisites
    extra_info = Column(JSON)

    # Relationships
    courses = relationship(
        "Course",
        secondary=concept_course_association,
        back_populates="concepts"
    )

    def __repr__(self):
        return f"<Concept(id='{self.id}', name='{self.name}')>"


__all__ = ['Concept']