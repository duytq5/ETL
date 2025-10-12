"""Problem model for MOOCCubeX database."""

from sqlalchemy import Column, String, Integer, Float, Text, JSON
from .base import Base


class Problem(Base):
    """Problem entity.

    Represents a problem/question in an exercise.
    """
    __tablename__ = "problems"

    # Use composite ID format: Pm_{problem_id}
    id = Column(String, primary_key=True)  # Format: Pm_{problem_id}
    problem_id = Column(Integer, nullable=False, unique=True, index=True)  # Original numeric ID

    title = Column(Text)
    content = Column(Text)
    option = Column(JSON)  # Multiple choice options
    answer = Column(String)
    score = Column(Float)
    type = Column(Integer)
    typetext = Column(String)
    location = Column(String)
    context_id = Column(JSON)  # Array of context IDs
    exercise_id = Column(String, index=True)  # FK to exercises (format: Ex_{id})
    language = Column(String)

    # Store full JSON for any additional fields
    extra_info = Column(JSON)

    def __repr__(self):
        return f"<Problem(id='{self.id}', title='{self.title[:30]}...')>"