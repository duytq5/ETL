"""SQLAlchemy models for MOOCCubeX data.

Start with Concept and Course models.
Other models will be added incrementally.
"""

from sqlalchemy import Column, String, Text, JSON, ForeignKey, Table
from sqlalchemy.orm import relationship
from database import Base


# Association table for many-to-many relationship between Concept and Course
concept_course_association = Table(
    'concept_course',
    Base.metadata,
    Column('concept_id', String, ForeignKey('concepts.id'), primary_key=True),
    Column('course_id', String, ForeignKey('courses.id'), primary_key=True)
)


class Concept(Base):
    """Concept entity model."""
    __tablename__ = "concepts"

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    field = Column(String)
    extra_info = Column(JSON)

    # Relationships
    courses = relationship(
        "Course",
        secondary=concept_course_association,
        back_populates="concepts"
    )

    def __repr__(self):
        return f"<Concept(id='{self.id}', name='{self.name}')>"


class Course(Base):
    """Course entity model.

    Note: Resources will be added later as a separate table.
    For now, school_id can be left empty.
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