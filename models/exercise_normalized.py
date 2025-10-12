"""ExerciseNormalized model for normalized exercise scores."""

from sqlalchemy import Column, String, Float, Integer, ForeignKey
from .base import Base


class ExerciseNormalized(Base):
    """Normalized exercise entity with total score scaled to 10.

    Each exercise has a total score of 10 points after normalization.
    """
    __tablename__ = "exercises_normalized"

    id = Column(String, ForeignKey('exercises.id'), primary_key=True)
    original_total_score = Column(Float)  # Original sum of all problem scores
    normalized_total_score = Column(Float, default=10.0)  # Always 10
    total_problems = Column(Integer, nullable=False)
    has_original_scores = Column(Integer, nullable=False)  # 1 if original scores exist, 0 if calculated

    def __repr__(self):
        return f"<ExerciseNormalized(id='{self.id}', total_problems={self.total_problems})>"