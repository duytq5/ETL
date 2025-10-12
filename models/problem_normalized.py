"""ProblemNormalized model for normalized problem scores."""

from sqlalchemy import Column, String, Float, ForeignKey
from .base import Base


class ProblemNormalized(Base):
    """Normalized problem entity with score scaled relative to exercise total.

    All problems within an exercise are normalized so their sum equals 10.
    """
    __tablename__ = "problems_normalized"

    id = Column(String, ForeignKey('problems.id'), primary_key=True)
    exercise_id = Column(String, ForeignKey('exercises_normalized.id'), nullable=False, index=True)
    original_score = Column(Float)  # Original score (may be null)
    normalized_score = Column(Float, nullable=False)  # Normalized score (always has value)

    def __repr__(self):
        return f"<ProblemNormalized(id='{self.id}', normalized_score={self.normalized_score})>"