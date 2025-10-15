"""Association tables for many-to-many relationships."""

from sqlalchemy import Column, String, ForeignKey, Table
from .base import Base


# Association table for many-to-many relationship between Concept and Course
concept_course_association = Table(
    'concept_course',
    Base.metadata,
    Column('concept_id', String, ForeignKey('concepts.id'), primary_key=True),
    Column('course_id', String, ForeignKey('courses.id'), primary_key=True)
)


# Association table for many-to-many relationship between Concept and Problem
concept_problem_association = Table(
    'concept_problem',
    Base.metadata,
    Column('concept_id', String, ForeignKey('concepts.id'), primary_key=True),
    Column('problem_id', String, ForeignKey('problems.id'), primary_key=True)
)


__all__ = ['concept_course_association', 'concept_problem_association']