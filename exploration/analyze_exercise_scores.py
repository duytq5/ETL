"""Analyze exercise score distribution and normalization.

This script explores:
1. Distribution of original total scores in exercises_normalized
2. Count of exercises with null scores vs actual scores
3. Mixed case exercises (skipped during normalization)
4. Statistical analysis of score distributions
"""

import sys
from pathlib import Path
import statistics

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from loguru import logger
from sqlalchemy import func, and_, or_

from database import SessionLocal, test_connection
from models import Exercise, Problem, ExerciseNormalized, ProblemNormalized


def analyze_exercise_scores():
    """Analyze exercise scores and normalization results."""

    if not test_connection():
        logger.error("Cannot connect to database")
        sys.exit(1)

    db = SessionLocal()
    try:
        logger.info("=" * 80)
        logger.info("EXERCISE SCORE ANALYSIS")
        logger.info("=" * 80)

        # Basic counts
        total_exercises = db.query(Exercise).count()
        total_problems = db.query(Problem).count()
        total_exercises_normalized = db.query(ExerciseNormalized).count()
        total_problems_normalized = db.query(ProblemNormalized).count()

        logger.info(f"\nDatabase Table Counts:")
        logger.info(f"  Total exercises: {total_exercises:,}")
        logger.info(f"  Total problems: {total_problems:,}")
        logger.info(f"  Exercises normalized: {total_exercises_normalized:,}")
        logger.info(f"  Problems normalized: {total_problems_normalized:,}")

        # Count exercises NOT in normalized table (skipped during normalization)
        exercises_with_problems = db.query(Problem.exercise_id).distinct().count()
        exercises_skipped = exercises_with_problems - total_exercises_normalized

        logger.info(f"\nNormalization Coverage:")
        logger.info(f"  Exercises with at least one problem: {exercises_with_problems:,}")
        logger.info(f"  Exercises successfully normalized: {total_exercises_normalized:,}")
        logger.info(f"  Exercises skipped (mixed scores): {exercises_skipped:,}")

        # Analyze exercises_normalized
        logger.info(f"\n{'=' * 80}")
        logger.info("EXERCISES_NORMALIZED TABLE ANALYSIS")
        logger.info("=" * 80)

        # Count exercises by has_original_scores
        exercises_with_original = db.query(ExerciseNormalized).filter(
            ExerciseNormalized.has_original_scores == 1
        ).count()

        exercises_without_original = db.query(ExerciseNormalized).filter(
            ExerciseNormalized.has_original_scores == 0
        ).count()

        logger.info(f"\nScore Origin:")
        logger.info(f"  Exercises with original scores (has_original_scores=1): {exercises_with_original:,} ({exercises_with_original/total_exercises_normalized*100:.2f}%)")
        logger.info(f"  Exercises with calculated scores (has_original_scores=0): {exercises_without_original:,} ({exercises_without_original/total_exercises_normalized*100:.2f}%)")

        # Get original_total_score statistics for exercises with scores
        exercises_with_scores = db.query(ExerciseNormalized).filter(
            ExerciseNormalized.has_original_scores == 1
        ).all()

        if exercises_with_scores:
            original_scores = [ex.original_total_score for ex in exercises_with_scores]

            logger.info(f"\n{'=' * 80}")
            logger.info("ORIGINAL TOTAL SCORE STATISTICS")
            logger.info("(For exercises with original scores)")
            logger.info("=" * 80)

            logger.info(f"\nDescriptive Statistics:")
            logger.info(f"  Count: {len(original_scores):,}")
            logger.info(f"  Min: {min(original_scores):.2f}")
            logger.info(f"  Max: {max(original_scores):.2f}")
            logger.info(f"  Mean: {statistics.mean(original_scores):.2f}")
            logger.info(f"  Median: {statistics.median(original_scores):.2f}")
            logger.info(f"  Std Dev: {statistics.stdev(original_scores):.2f}")

            # Count special cases
            score_zero = sum(1 for s in original_scores if s == 0)
            score_10 = sum(1 for s in original_scores if s == 10)
            score_100 = sum(1 for s in original_scores if s == 100)

            logger.info(f"\nSpecial Score Values:")
            logger.info(f"  Exercises with total score = 0: {score_zero:,}")
            logger.info(f"  Exercises with total score = 10: {score_10:,}")
            logger.info(f"  Exercises with total score = 100: {score_100:,}")

            # Show distribution ranges
            logger.info(f"\nScore Distribution:")
            ranges = [
                (0, 10, "0-10"),
                (10, 20, "10-20"),
                (20, 50, "20-50"),
                (50, 100, "50-100"),
                (100, 200, "100-200"),
                (200, float('inf'), "200+")
            ]

            for min_val, max_val, label in ranges:
                count = sum(1 for s in original_scores if min_val <= s < max_val)
                pct = (count / len(original_scores)) * 100
                logger.info(f"  {label}: {count:,} exercises ({pct:.2f}%)")

        # Analyze problems per exercise
        logger.info(f"\n{'=' * 80}")
        logger.info("PROBLEMS PER EXERCISE")
        logger.info("=" * 80)

        # Get problem counts
        exercises_norm = db.query(ExerciseNormalized).all()
        problem_counts = [ex.total_problems for ex in exercises_norm]

        logger.info(f"\nDescriptive Statistics:")
        logger.info(f"  Min problems: {min(problem_counts)}")
        logger.info(f"  Max problems: {max(problem_counts)}")
        logger.info(f"  Mean problems: {statistics.mean(problem_counts):.2f}")
        logger.info(f"  Median problems: {statistics.median(problem_counts):.2f}")

        # Analyze mixed score cases (exercises not normalized)
        logger.info(f"\n{'=' * 80}")
        logger.info("MIXED SCORE ANALYSIS")
        logger.info("(Exercises with some problems having scores, some null)")
        logger.info("=" * 80)

        # Get all exercise IDs from Problem table
        all_exercise_ids_with_problems = set(
            ex_id for (ex_id,) in db.query(Problem.exercise_id).distinct().all()
            if ex_id is not None
        )

        # Get normalized exercise IDs
        normalized_exercise_ids = set(
            ex_id for (ex_id,) in db.query(ExerciseNormalized.id).all()
        )

        # Mixed cases are those with problems but not normalized
        mixed_exercise_ids = all_exercise_ids_with_problems - normalized_exercise_ids

        logger.info(f"\nMixed Score Exercises: {len(mixed_exercise_ids):,}")

        if mixed_exercise_ids:
            # Sample some mixed cases
            logger.info(f"\nAnalyzing sample of mixed cases (first 10):")

            sample_mixed = list(mixed_exercise_ids)[:10]
            for idx, ex_id in enumerate(sample_mixed, 1):
                problems = db.query(Problem).filter(Problem.exercise_id == ex_id).all()

                has_score = sum(1 for p in problems if p.score is not None)
                has_null = sum(1 for p in problems if p.score is None)
                total = len(problems)

                logger.info(f"  {idx}. {ex_id}:")
                logger.info(f"     Total: {total} problems | With score: {has_score} | Null score: {has_null}")

        # Count problems with null scores
        logger.info(f"\n{'=' * 80}")
        logger.info("PROBLEM SCORE ANALYSIS")
        logger.info("=" * 80)

        problems_with_score = db.query(Problem).filter(Problem.score.isnot(None)).count()
        problems_with_null = db.query(Problem).filter(Problem.score.is_(None)).count()

        logger.info(f"\nAll Problems:")
        logger.info(f"  Problems with score: {problems_with_score:,} ({problems_with_score/total_problems*100:.2f}%)")
        logger.info(f"  Problems with NULL score: {problems_with_null:,} ({problems_with_null/total_problems*100:.2f}%)")

        # Count exercises where ALL problems have null scores
        logger.info(f"\n{'=' * 80}")
        logger.info("EXERCISES BY PROBLEM SCORE PATTERN")
        logger.info("=" * 80)

        exercises_all_null = db.query(ExerciseNormalized).filter(
            ExerciseNormalized.has_original_scores == 0
        ).count()

        exercises_all_scores = db.query(ExerciseNormalized).filter(
            ExerciseNormalized.has_original_scores == 1
        ).count()

        logger.info(f"\nNormalized Exercises:")
        logger.info(f"  All problems have scores: {exercises_all_scores:,} ({exercises_all_scores/total_exercises_normalized*100:.2f}%)")
        logger.info(f"  All problems have NULL scores: {exercises_all_null:,} ({exercises_all_null/total_exercises_normalized*100:.2f}%)")
        logger.info(f"  Mixed (skipped): {exercises_skipped:,}")

        logger.info(f"\n{'=' * 80}")
        logger.info("SUMMARY")
        logger.info("=" * 80)
        logger.info(f"Total exercises: {total_exercises:,}")
        logger.info(f"Exercises with problems: {exercises_with_problems:,}")
        logger.info(f"Successfully normalized: {total_exercises_normalized:,}")
        logger.info(f"Skipped (mixed scores): {exercises_skipped:,}")
        logger.info(f"Exercises without problems: {total_exercises - exercises_with_problems:,}")
        logger.info("=" * 80)

    finally:
        db.close()


def main():
    """Main entry point."""
    analyze_exercise_scores()


if __name__ == "__main__":
    main()
