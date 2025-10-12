"""Normalize exercise and problem scores.

Creates normalized tables where each exercise has a total score of 10 points.

Usage:
    python scripts/normalize_scores.py
"""

import sys
from pathlib import Path
from collections import defaultdict

sys.path.insert(0, str(Path(__file__).parent.parent))

from loguru import logger
from sqlalchemy.orm import Session
from sqlalchemy import func

from database import SessionLocal, init_db, test_connection
from models import Problem, Exercise, ExerciseNormalized, ProblemNormalized


BATCH_SIZE = 500


def normalize_scores(db: Session) -> None:
    """Normalize scores for all exercises and problems.

    Logic:
    - If all problems in an exercise have scores: normalize proportionally to sum to 10
    - If all problems have null scores: assign equal weight (10 / n problems)
    - If mixed (some have scores, some null): log warning and skip
    - Skip exercises that don't exist in exercises table

    Args:
        db: Database session
    """
    # Get total counts for validation
    total_problems_in_db = db.query(Problem).count()
    total_exercises_in_db = db.query(Exercise).count()
    problems_with_null_exercise = db.query(Problem).filter(Problem.exercise_id.is_(None)).count()

    logger.info(f"Database stats:")
    logger.info(f"  Total problems in database: {total_problems_in_db}")
    logger.info(f"  Total exercises in database: {total_exercises_in_db}")
    logger.info(f"  Problems with NULL exercise_id: {problems_with_null_exercise}")

    # Get all valid exercise IDs from exercises table
    logger.info("Fetching valid exercises...")
    valid_exercise_ids = set(ex_id for (ex_id,) in db.query(Exercise.id).all())

    # Get all distinct exercise IDs from problems (excluding NULL)
    problem_exercise_ids = db.query(Problem.exercise_id).distinct().all()
    problem_exercise_ids = [ex_id for (ex_id,) in problem_exercise_ids if ex_id is not None]

    # Track missing exercises
    missing_exercise_ids = set()
    exercise_ids_to_process = []

    for ex_id in problem_exercise_ids:
        if ex_id not in valid_exercise_ids:
            missing_exercise_ids.add(ex_id)
        else:
            exercise_ids_to_process.append(ex_id)

    # Count problems in each category
    problems_with_valid_exercise = db.query(Problem).filter(
        Problem.exercise_id.in_(valid_exercise_ids)
    ).count()

    problems_with_missing_exercise = db.query(Problem).filter(
        Problem.exercise_id.in_(missing_exercise_ids)
    ).count()

    total_exercises = len(exercise_ids_to_process)

    logger.info(f"Exercise/Problem relationship:")
    logger.info(f"  Valid exercises (exist in exercises table): {len(valid_exercise_ids)}")
    logger.info(f"  Valid exercises referenced by problems: {len(exercise_ids_to_process)}")
    logger.info(f"  Problems with valid exercise_id: {problems_with_valid_exercise}")

    if missing_exercise_ids:
        logger.warning(f"  Missing exercises (referenced but not in exercises table): {len(missing_exercise_ids)}")
        logger.warning(f"  Problems with missing exercise_id: {problems_with_missing_exercise}")

    logger.info(f"Processing {total_exercises} valid exercises...")

    exercises_batch = []
    problems_batch = []
    processed_count = 0
    skipped_count = 0
    mixed_cases = []

    for idx, exercise_id in enumerate(exercise_ids_to_process, 1):
        # Get all problems for this exercise
        problems = db.query(Problem).filter(Problem.exercise_id == exercise_id).all()

        if not problems:
            continue

        # Check score pattern
        has_score = [p for p in problems if p.score is not None]
        has_null = [p for p in problems if p.score is None]

        total_problems = len(problems)

        # Case 1: All problems have scores
        if len(has_score) == total_problems:
            original_total = sum(p.score for p in problems)

            if original_total == 0:
                # Edge case: all scores are 0, treat as equal distribution
                normalized_score_per_problem = 10.0 / total_problems

                exercise_norm = ExerciseNormalized(
                    id=exercise_id,
                    original_total_score=0.0,
                    normalized_total_score=10.0,
                    total_problems=total_problems,
                    has_original_scores=1
                )
                exercises_batch.append(exercise_norm)

                for problem in problems:
                    problem_norm = ProblemNormalized(
                        id=problem.id,
                        exercise_id=exercise_id,
                        original_score=problem.score,
                        normalized_score=normalized_score_per_problem
                    )
                    problems_batch.append(problem_norm)
            else:
                # Normal case: scale proportionally
                scale_factor = 10.0 / original_total

                exercise_norm = ExerciseNormalized(
                    id=exercise_id,
                    original_total_score=original_total,
                    normalized_total_score=10.0,
                    total_problems=total_problems,
                    has_original_scores=1
                )
                exercises_batch.append(exercise_norm)

                for problem in problems:
                    normalized_score = problem.score * scale_factor
                    problem_norm = ProblemNormalized(
                        id=problem.id,
                        exercise_id=exercise_id,
                        original_score=problem.score,
                        normalized_score=normalized_score
                    )
                    problems_batch.append(problem_norm)

            processed_count += 1

        # Case 2: All problems have null scores
        elif len(has_null) == total_problems:
            normalized_score_per_problem = 10.0 / total_problems

            exercise_norm = ExerciseNormalized(
                id=exercise_id,
                original_total_score=None,
                normalized_total_score=10.0,
                total_problems=total_problems,
                has_original_scores=0
            )
            exercises_batch.append(exercise_norm)

            for problem in problems:
                problem_norm = ProblemNormalized(
                    id=problem.id,
                    exercise_id=exercise_id,
                    original_score=None,
                    normalized_score=normalized_score_per_problem
                )
                problems_batch.append(problem_norm)

            processed_count += 1

        # Case 3: Mixed (some scores, some nulls)
        else:
            mixed_cases.append({
                'exercise_id': exercise_id,
                'total': total_problems,
                'with_score': len(has_score),
                'without_score': len(has_null)
            })
            skipped_count += 1
            continue

        # Batch insert
        if len(exercises_batch) >= BATCH_SIZE:
            db.bulk_save_objects(exercises_batch)
            db.bulk_save_objects(problems_batch)
            db.commit()
            exercises_batch = []
            problems_batch = []

    # Insert remaining records
    if exercises_batch:
        db.bulk_save_objects(exercises_batch)
        db.bulk_save_objects(problems_batch)
        db.commit()

    logger.success(f"Normalized {processed_count} exercises successfully!")

    if skipped_count > 0:
        logger.warning(f"Skipped {skipped_count} exercises with mixed score patterns")
        logger.info(f"Mixed cases (first 10):")
        for case in mixed_cases[:10]:
            logger.info(f"  Exercise {case['exercise_id']}: {case['with_score']} with score, {case['without_score']} without")


def main():
    """Main entry point."""
    # Test database connection
    if not test_connection():
        logger.error("Cannot connect to database. Please check your configuration.")
        sys.exit(1)

    # Initialize database (create tables)
    logger.info("Initializing database...")
    init_db()

    # Normalize scores
    db = SessionLocal()
    try:
        normalize_scores(db)
    except KeyboardInterrupt:
        logger.warning("\nInterrupted by user.")
        sys.exit(0)
    except Exception as e:
        logger.error(f"Normalization failed: {e}")
        db.rollback()
        raise
    finally:
        db.close()

    logger.success("Score normalization completed!")


if __name__ == "__main__":
    main()
