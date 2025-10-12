"""ProblemUser model for user-problem interaction data."""

from sqlalchemy import Column, String, Integer, Float, DateTime, ForeignKey, Index
from .base import Base


class ProblemUser(Base):
    """Problem-User relationship entity.

    Represents a user's interaction with a problem (submission/attempt).
    """
    __tablename__ = "problem_user"

    log_id = Column(String, primary_key=True)  # Format: userid_problemid
    problem_id = Column(String, nullable=False, index=True)  # No FK constraint (data incomplete)
    user_id = Column(String, nullable=False, index=True)  # Format: U_xxxxx
    is_correct = Column(Integer)  # 0 or 1
    attempts = Column(Integer)
    score = Column(Float)
    submit_time = Column(DateTime)

    # Define composite indexes for common queries
    __table_args__ = (
        Index('ix_problem_user_user_problem', 'user_id', 'problem_id'),
        Index('ix_problem_user_problem_user', 'problem_id', 'user_id'),
    )

    def __repr__(self):
        return f"<ProblemUser(log_id='{self.log_id}', user_id='{self.user_id}', problem_id='{self.problem_id}')>"