"""Exercise model for MOOCCubeX database."""

from sqlalchemy import Column, String, JSON, ForeignKey
from .base import Base


class Exercise(Base):
    """Exercise entity.

    Represents an exercise resource extracted from course.json.
    Exercises are identified by resource_id starting with 'Ex_'.
    """
    __tablename__ = "exercises"

    id = Column(String, primary_key=True)  # Format: Ex_{id}
    course_id = Column(String, ForeignKey('courses.id'), nullable=False, index=True)
    chapter = Column(String)  # e.g., "1.4", "2.5"
    titles = Column(JSON)  # Array of titles from resource

    # Store full resource object for any additional fields
    extra_info = Column(JSON)

    def __repr__(self):
        return f"<Exercise(id='{self.id}', course_id='{self.course_id}', chapter='{self.chapter}')>"