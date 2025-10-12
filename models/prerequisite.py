"""Prerequisite model for concept prerequisite relationships."""

from sqlalchemy import Column, String, Float, ForeignKey, Index
from sqlalchemy.orm import relationship
from .base import Base


class Prerequisite(Base):
    """Prerequisite relationship between concepts.

    Represents that c1 (prerequisite concept) must be learned before c2 (postrequisite concept).
    Only stores relationships where ground_truth = 1 (actual prerequisites).
    """
    __tablename__ = "prerequisites"

    # Primary key: composite of prerequisite and postrequisite concept IDs
    prerequisite_concept_id = Column(
        String,
        ForeignKey('concepts.id'),
        primary_key=True,
        comment="Prerequisite concept ID - must be learned first"
    )
    postrequisite_concept_id = Column(
        String,
        ForeignKey('concepts.id'),
        primary_key=True,
        comment="Postrequisite concept ID - learned after prerequisite"
    )

    # Field/category (cs, math, psy) - indexed for efficient filtering
    field = Column(
        String,
        nullable=False,
        index=True,
        comment="Academic field: cs (Computer Science), math (Mathematics), or psy (Psychology)"
    )

    # ML prediction scores (optional, for analysis)
    text_predict_score = Column(
        Float,
        comment="Confidence score from text-based prediction model"
    )
    graph_predict_score = Column(
        Float,
        comment="Confidence score from graph-based prediction model"
    )

    # Relationships
    prerequisite_concept = relationship(
        "Concept",
        foreign_keys=[prerequisite_concept_id],
        backref="as_prerequisite_for"
    )
    postrequisite_concept = relationship(
        "Concept",
        foreign_keys=[postrequisite_concept_id],
        backref="has_prerequisites"
    )

    # Indexes for efficient queries
    __table_args__ = (
        Index('ix_prerequisites_field_prereq', 'field', 'prerequisite_concept_id'),
        Index('ix_prerequisites_field_postreq', 'field', 'postrequisite_concept_id'),
    )

    def __repr__(self):
        return f"<Prerequisite({self.prerequisite_concept_id} -> {self.postrequisite_concept_id}, field={self.field})>"


__all__ = ['Prerequisite']
