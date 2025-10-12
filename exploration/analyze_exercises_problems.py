"""Analyze exercises and problems relationship.

This script explores:
1. How many problems reference exercises that don't exist in the exercises table
2. Statistics about exercises and their problems
"""

import json
import sys
from pathlib import Path
from collections import Counter
import statistics

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from loguru import logger

from database import SessionLocal, test_connection
from models import Exercise


def analyze_exercises_problems():
    """Analyze exercise-problem relationships from problem.json."""

    if not test_connection():
        logger.error("Cannot connect to database")
        sys.exit(1)

    # Get all exercise IDs from database (ground truth)
    logger.info("Loading exercise IDs from database (ground truth)...")
    db = SessionLocal()
    try:
        valid_exercise_ids = set(ex_id for (ex_id,) in db.query(Exercise.id).all())
        total_exercises_in_db = len(valid_exercise_ids)
        logger.info(f"Found {total_exercises_in_db:,} exercises in database\n")
    finally:
        db.close()

    # Setup paths
    data_dir = Path("../MOOCCubeX")
    problem_file = data_dir / "entities" / "problem.json"

    if not problem_file.exists():
        logger.error(f"Problem file not found: {problem_file}")
        sys.exit(1)

    logger.info("=" * 80)
    logger.info("ANALYZING PROBLEM.JSON FILE")
    logger.info("=" * 80)

    # Counters
    total_problems = 0
    problems_with_exercise_id = 0
    problems_with_null_exercise = 0
    problems_with_missing_exercise = 0
    missing_exercise_ids = set()
    problems_per_exercise = Counter()

    logger.info(f"\nReading {problem_file}...")

    with open(problem_file, 'r', encoding='utf-8') as f:
        for line_num, line in enumerate(f, 1):
            if line_num % 100000 == 0:
                logger.info(f"  Processing line {line_num:,}...")

            try:
                record = json.loads(line.strip())
                total_problems += 1

                exercise_id = record.get('exercise_id')

                if exercise_id is None:
                    problems_with_null_exercise += 1
                elif exercise_id in valid_exercise_ids:
                    problems_with_exercise_id += 1
                    problems_per_exercise[exercise_id] += 1
                else:
                    problems_with_missing_exercise += 1
                    missing_exercise_ids.add(exercise_id)

            except json.JSONDecodeError as e:
                logger.warning(f"Failed to parse line {line_num}: {e}")
                continue

    logger.info(f"\n{'=' * 80}")
    logger.info("PROBLEM STATISTICS")
    logger.info("=" * 80)
    logger.info(f"\nTotal problems in problem.json: {total_problems:,}")
    logger.info(f"  Problems with valid exercise_id: {problems_with_exercise_id:,} ({problems_with_exercise_id/total_problems*100:.2f}%)")
    logger.info(f"  Problems with NULL exercise_id: {problems_with_null_exercise:,} ({problems_with_null_exercise/total_problems*100:.2f}%)")
    logger.info(f"  Problems with missing exercise_id: {problems_with_missing_exercise:,} ({problems_with_missing_exercise/total_problems*100:.2f}%)")

    if missing_exercise_ids:
        logger.info(f"\n  Unique missing exercise IDs: {len(missing_exercise_ids):,}")
        logger.info(f"  Sample missing exercise IDs (first 20):")
        for idx, ex_id in enumerate(sorted(missing_exercise_ids)[:20], 1):
            logger.info(f"    {idx}. {ex_id}")

    logger.info(f"\n{'=' * 80}")
    logger.info("EXERCISE STATISTICS")
    logger.info("=" * 80)

    # Count exercises referenced in problems
    exercises_referenced = len(problems_per_exercise)
    exercises_not_referenced = total_exercises_in_db - exercises_referenced

    logger.info(f"\nTotal exercises in database: {total_exercises_in_db:,}")
    logger.info(f"  Exercises with at least one problem: {exercises_referenced:,} ({exercises_referenced/total_exercises_in_db*100:.2f}%)")
    logger.info(f"  Exercises with no problems: {exercises_not_referenced:,} ({exercises_not_referenced/total_exercises_in_db*100:.2f}%)")

    if problems_per_exercise:
        # Calculate statistics
        problem_counts = list(problems_per_exercise.values())

        min_problems = min(problem_counts)
        max_problems = max(problem_counts)
        mean_problems = statistics.mean(problem_counts)
        median_problems = statistics.median(problem_counts)
        stdev_problems = statistics.stdev(problem_counts) if len(problem_counts) > 1 else 0

        # Mode (most common number of problems)
        mode_problems = statistics.mode(problem_counts)

        logger.info(f"\n{'=' * 80}")
        logger.info("PROBLEMS PER EXERCISE STATISTICS (for exercises with problems)")
        logger.info("=" * 80)
        logger.info(f"\nDescriptive Statistics:")
        logger.info(f"  Min problems per exercise: {min_problems}")
        logger.info(f"  Max problems per exercise: {max_problems}")
        logger.info(f"  Mean problems per exercise: {mean_problems:.2f}")
        logger.info(f"  Median problems per exercise: {median_problems:.2f}")
        logger.info(f"  Mode (most common): {mode_problems}")
        logger.info(f"  Standard deviation: {stdev_problems:.2f}")

        # Distribution
        logger.info(f"\nDistribution of problems per exercise:")
        distribution = Counter(problem_counts)
        for num_problems in sorted(distribution.keys())[:20]:  # Show first 20
            count = distribution[num_problems]
            pct = (count / exercises_referenced) * 100
            logger.info(f"  {num_problems} problem(s): {count:,} exercises ({pct:.2f}%)")

        if len(distribution) > 20:
            logger.info(f"  ... ({len(distribution) - 20} more distinct values)")

        # Top 10 exercises with most problems
        logger.info(f"\nTop 10 exercises with most problems:")
        for idx, (ex_id, count) in enumerate(problems_per_exercise.most_common(10), 1):
            logger.info(f"  {idx}. {ex_id}: {count} problems")

    logger.info(f"\n{'=' * 80}")
    logger.info("SUMMARY")
    logger.info("=" * 80)
    logger.info(f"Total exercises in database: {total_exercises_in_db:,}")
    logger.info(f"Total problems in problem.json: {total_problems:,}")
    logger.info(f"Problems with valid exercise reference: {problems_with_exercise_id:,}")
    logger.info(f"Problems with missing exercise reference: {problems_with_missing_exercise:,}")
    logger.info(f"Problems with NULL exercise_id: {problems_with_null_exercise:,}")
    logger.info(f"Unique missing exercise IDs: {len(missing_exercise_ids):,}")
    logger.info("=" * 80)


def main():
    """Main entry point."""
    analyze_exercises_problems()


if __name__ == "__main__":
    main()
