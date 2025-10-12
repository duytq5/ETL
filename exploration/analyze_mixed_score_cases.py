"""Analyze mixed score cases by reading problem.json directly.

This script finds exercises where some problems have scores and some are null.
"""

import json
import sys
from pathlib import Path
from collections import defaultdict

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from loguru import logger

from database import SessionLocal, test_connection
from models import Exercise


def analyze_mixed_cases():
    """Find exercises with mixed score patterns in problem.json."""

    if not test_connection():
        logger.error("Cannot connect to database")
        sys.exit(1)

    # Get valid exercise IDs from database
    logger.info("Loading valid exercise IDs from database...")
    db = SessionLocal()
    try:
        valid_exercise_ids = set(ex_id for (ex_id,) in db.query(Exercise.id).all())
        logger.info(f"Found {len(valid_exercise_ids):,} valid exercises\n")
    finally:
        db.close()

    # Setup paths
    data_dir = Path("../MOOCCubeX")
    problem_file = data_dir / "entities" / "problem.json"

    if not problem_file.exists():
        logger.error(f"Problem file not found: {problem_file}")
        sys.exit(1)

    logger.info("=" * 80)
    logger.info("ANALYZING MIXED SCORE CASES IN PROBLEM.JSON")
    logger.info("=" * 80)

    # Group problems by exercise_id
    logger.info(f"\nReading {problem_file}...")
    exercises_problems = defaultdict(list)

    total_problems = 0
    with open(problem_file, 'r', encoding='utf-8') as f:
        for line_num, line in enumerate(f, 1):
            if line_num % 500000 == 0:
                logger.info(f"  Processing line {line_num:,}...")

            try:
                record = json.loads(line.strip())
                exercise_id = record.get('exercise_id')
                score = record.get('score')

                # Only track problems with valid exercise_id
                if exercise_id and exercise_id in valid_exercise_ids:
                    exercises_problems[exercise_id].append({
                        'problem_id': record.get('problem_id'),
                        'score': score
                    })
                    total_problems += 1

            except json.JSONDecodeError as e:
                logger.warning(f"Failed to parse line {line_num}: {e}")
                continue

    logger.info(f"\nGrouped {total_problems:,} problems into {len(exercises_problems):,} exercises")

    # Analyze score patterns
    logger.info("\nAnalyzing score patterns...")

    all_have_scores = 0
    all_null_scores = 0
    mixed_scores = 0
    mixed_cases_list = []

    for exercise_id, problems in exercises_problems.items():
        has_score_count = sum(1 for p in problems if p['score'] is not None)
        has_null_count = sum(1 for p in problems if p['score'] is None)
        total = len(problems)

        if has_score_count == total:
            # All problems have scores
            all_have_scores += 1
        elif has_null_count == total:
            # All problems have null scores
            all_null_scores += 1
        else:
            # Mixed case
            mixed_scores += 1
            mixed_cases_list.append({
                'exercise_id': exercise_id,
                'total': total,
                'with_score': has_score_count,
                'without_score': has_null_count
            })

    logger.info(f"\n{'=' * 80}")
    logger.info("SCORE PATTERN CLASSIFICATION")
    logger.info("=" * 80)

    total_exercises_analyzed = len(exercises_problems)

    logger.info(f"\nTotal exercises with valid problems: {total_exercises_analyzed:,}")
    logger.info(f"\nScore Patterns:")
    logger.info(f"  All problems have scores: {all_have_scores:,} ({all_have_scores/total_exercises_analyzed*100:.2f}%)")
    logger.info(f"  All problems have NULL scores: {all_null_scores:,} ({all_null_scores/total_exercises_analyzed*100:.2f}%)")
    logger.info(f"  Mixed (some scores, some NULL): {mixed_scores:,} ({mixed_scores/total_exercises_analyzed*100:.2f}%)")

    # Show mixed cases
    if mixed_cases_list:
        logger.info(f"\n{'=' * 80}")
        logger.info(f"MIXED SCORE CASES DETAILS ({len(mixed_cases_list):,} exercises)")
        logger.info("=" * 80)

        # Sort by percentage of problems with scores
        mixed_cases_list.sort(key=lambda x: x['with_score'] / x['total'])

        logger.info(f"\nFirst 20 mixed cases (sorted by % with scores):")
        for idx, case in enumerate(mixed_cases_list[:20], 1):
            pct_with_score = (case['with_score'] / case['total']) * 100
            logger.info(f"  {idx}. {case['exercise_id']}: {case['total']} problems | "
                       f"{case['with_score']} with score ({pct_with_score:.1f}%) | "
                       f"{case['without_score']} null")

        # Distribution of mixed cases by ratio
        logger.info(f"\nMixed Cases Distribution by Score Ratio:")

        ratio_buckets = {
            '0-10%': 0,
            '10-25%': 0,
            '25-50%': 0,
            '50-75%': 0,
            '75-90%': 0,
            '90-100%': 0
        }

        for case in mixed_cases_list:
            pct = (case['with_score'] / case['total']) * 100
            if pct < 10:
                ratio_buckets['0-10%'] += 1
            elif pct < 25:
                ratio_buckets['10-25%'] += 1
            elif pct < 50:
                ratio_buckets['25-50%'] += 1
            elif pct < 75:
                ratio_buckets['50-75%'] += 1
            elif pct < 90:
                ratio_buckets['75-90%'] += 1
            else:
                ratio_buckets['90-100%'] += 1

        for label, count in ratio_buckets.items():
            pct = (count / len(mixed_cases_list)) * 100 if mixed_cases_list else 0
            logger.info(f"  {label} have scores: {count:,} exercises ({pct:.2f}%)")

    logger.info(f"\n{'=' * 80}")
    logger.info("SUMMARY")
    logger.info("=" * 80)
    logger.info(f"Valid exercises analyzed: {total_exercises_analyzed:,}")
    logger.info(f"Exercises that can be normalized: {all_have_scores + all_null_scores:,}")
    logger.info(f"Exercises that are skipped (mixed): {mixed_scores:,}")
    logger.info(f"Normalization success rate: {(all_have_scores + all_null_scores)/total_exercises_analyzed*100:.2f}%")
    logger.info("=" * 80)


def main():
    """Main entry point."""
    analyze_mixed_cases()


if __name__ == "__main__":
    main()