"""Calculate accuracy rate from problem_user table.

This script calculates the average accuracy rate (is_correct / attempts)
for all student submissions in the problem_user table.

Accuracy Rate = Average of (is_correct / attempts) across all records

Usage:
    python analyze/accuracy_rate.py
"""

import sys
from pathlib import Path
from decimal import Decimal

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from loguru import logger
from sqlalchemy import func, cast, Float
from database import SessionLocal, test_connection
from models import ProblemUser


def calculate_accuracy_rate(db):
    """Calculate the average accuracy rate for all problem-user records.

    Args:
        db: Database session

    Returns:
        dict: Dictionary containing accuracy statistics
    """
    logger.info("Calculating accuracy rate from problem_user table...")

    # Query to calculate accuracy rate
    # Only include records where attempts > 0 to avoid division by zero
    query = db.query(
        func.count(ProblemUser.log_id).label('total_records'),
        func.avg(
            cast(ProblemUser.is_correct, Float) /
            func.nullif(cast(ProblemUser.attempts, Float), 0)
        ).label('avg_accuracy_rate'),
        func.sum(ProblemUser.is_correct).label('total_correct'),
        func.sum(ProblemUser.attempts).label('total_attempts')
    ).filter(
        ProblemUser.attempts > 0,  # Filter out records with 0 attempts
        ProblemUser.is_correct.isnot(None),  # Filter out null is_correct
        ProblemUser.attempts.isnot(None)  # Filter out null attempts
    )

    result = query.first()

    if result:
        total_records = result.total_records
        avg_accuracy_rate = result.avg_accuracy_rate
        total_correct = result.total_correct or 0
        total_attempts = result.total_attempts or 0

        # Calculate overall accuracy as total_correct / total_attempts
        overall_accuracy = (total_correct / total_attempts) if total_attempts > 0 else 0

        return {
            'total_records': total_records,
            'avg_accuracy_rate': float(avg_accuracy_rate) if avg_accuracy_rate else 0,
            'total_correct': total_correct,
            'total_attempts': total_attempts,
            'overall_accuracy': overall_accuracy
        }
    else:
        return None


def calculate_accuracy_by_user(db, limit=10):
    """Calculate accuracy rate grouped by user.

    Args:
        db: Database session
        limit: Number of top users to return

    Returns:
        list: List of user accuracy statistics
    """
    logger.info("Calculating accuracy rate by user...")

    query = db.query(
        ProblemUser.user_id,
        func.count(ProblemUser.log_id).label('submissions'),
        func.avg(
            cast(ProblemUser.is_correct, Float) /
            func.nullif(cast(ProblemUser.attempts, Float), 0)
        ).label('avg_accuracy_rate'),
        func.sum(ProblemUser.is_correct).label('total_correct'),
        func.sum(ProblemUser.attempts).label('total_attempts')
    ).filter(
        ProblemUser.attempts > 0,
        ProblemUser.is_correct.isnot(None),
        ProblemUser.attempts.isnot(None)
    ).group_by(
        ProblemUser.user_id
    ).order_by(
        func.avg(
            cast(ProblemUser.is_correct, Float) /
            func.nullif(cast(ProblemUser.attempts, Float), 0)
        ).desc()
    ).limit(limit)

    results = []
    for row in query:
        overall_accuracy = (row.total_correct / row.total_attempts) if row.total_attempts > 0 else 0
        results.append({
            'user_id': row.user_id,
            'submissions': row.submissions,
            'avg_accuracy_rate': float(row.avg_accuracy_rate) if row.avg_accuracy_rate else 0,
            'total_correct': row.total_correct,
            'total_attempts': row.total_attempts,
            'overall_accuracy': overall_accuracy
        })

    return results


def calculate_accuracy_by_problem(db, limit=10):
    """Calculate accuracy rate grouped by problem.

    Args:
        db: Database session
        limit: Number of top problems to return

    Returns:
        list: List of problem accuracy statistics
    """
    logger.info("Calculating accuracy rate by problem...")

    query = db.query(
        ProblemUser.problem_id,
        func.count(ProblemUser.log_id).label('submissions'),
        func.avg(
            cast(ProblemUser.is_correct, Float) /
            func.nullif(cast(ProblemUser.attempts, Float), 0)
        ).label('avg_accuracy_rate'),
        func.sum(ProblemUser.is_correct).label('total_correct'),
        func.sum(ProblemUser.attempts).label('total_attempts')
    ).filter(
        ProblemUser.attempts > 0,
        ProblemUser.is_correct.isnot(None),
        ProblemUser.attempts.isnot(None)
    ).group_by(
        ProblemUser.problem_id
    ).order_by(
        func.count(ProblemUser.log_id).desc()
    ).limit(limit)

    results = []
    for row in query:
        overall_accuracy = (row.total_correct / row.total_attempts) if row.total_attempts > 0 else 0
        results.append({
            'problem_id': row.problem_id,
            'submissions': row.submissions,
            'avg_accuracy_rate': float(row.avg_accuracy_rate) if row.avg_accuracy_rate else 0,
            'total_correct': row.total_correct,
            'total_attempts': row.total_attempts,
            'overall_accuracy': overall_accuracy
        })

    return results


def print_statistics(stats):
    """Print formatted statistics.

    Args:
        stats: Dictionary containing accuracy statistics
    """
    if not stats:
        logger.error("No statistics available")
        return

    logger.info("=" * 70)
    logger.info("ACCURACY RATE STATISTICS")
    logger.info("=" * 70)
    logger.info(f"Total Records Analyzed: {stats['total_records']:,}")
    logger.info(f"Total Correct Answers: {stats['total_correct']:,}")
    logger.info(f"Total Attempts: {stats['total_attempts']:,}")
    logger.info("-" * 70)
    logger.info(f"Average Accuracy Rate (avg of is_correct/attempts): {stats['avg_accuracy_rate']:.4f} ({stats['avg_accuracy_rate']*100:.2f}%)")
    logger.info(f"Overall Accuracy (total_correct/total_attempts): {stats['overall_accuracy']:.4f} ({stats['overall_accuracy']*100:.2f}%)")
    logger.info("=" * 70)


def print_user_statistics(user_stats):
    """Print formatted user statistics.

    Args:
        user_stats: List of user accuracy statistics
    """
    if not user_stats:
        logger.error("No user statistics available")
        return

    logger.info("\n" + "=" * 100)
    logger.info("TOP USERS BY ACCURACY RATE")
    logger.info("=" * 100)
    logger.info(f"{'User ID':<15} {'Submissions':<12} {'Avg Accuracy':<15} {'Overall Accuracy':<18} {'Correct':<10} {'Attempts':<10}")
    logger.info("-" * 100)

    for stat in user_stats:
        logger.info(
            f"{stat['user_id']:<15} "
            f"{stat['submissions']:<12,} "
            f"{stat['avg_accuracy_rate']:<15.4f} "
            f"{stat['overall_accuracy']:<18.4f} "
            f"{stat['total_correct']:<10,} "
            f"{stat['total_attempts']:<10,}"
        )
    logger.info("=" * 100)


def print_problem_statistics(problem_stats):
    """Print formatted problem statistics.

    Args:
        problem_stats: List of problem accuracy statistics
    """
    if not problem_stats:
        logger.error("No problem statistics available")
        return

    logger.info("\n" + "=" * 100)
    logger.info("TOP PROBLEMS BY SUBMISSION COUNT")
    logger.info("=" * 100)
    logger.info(f"{'Problem ID':<15} {'Submissions':<12} {'Avg Accuracy':<15} {'Overall Accuracy':<18} {'Correct':<10} {'Attempts':<10}")
    logger.info("-" * 100)

    for stat in problem_stats:
        logger.info(
            f"{stat['problem_id']:<15} "
            f"{stat['submissions']:<12,} "
            f"{stat['avg_accuracy_rate']:<15.4f} "
            f"{stat['overall_accuracy']:<18.4f} "
            f"{stat['total_correct']:<10,} "
            f"{stat['total_attempts']:<10,}"
        )
    logger.info("=" * 100)


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(description="Calculate accuracy rate from problem_user table")
    parser.add_argument(
        "--by-user",
        action="store_true",
        help="Show accuracy rate by user"
    )
    parser.add_argument(
        "--by-problem",
        action="store_true",
        help="Show accuracy rate by problem"
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=10,
        help="Limit for grouped results (default: 10)"
    )
    args = parser.parse_args()

    # Test database connection
    if not test_connection():
        logger.error("Cannot connect to database. Please check your configuration.")
        sys.exit(1)

    # Create database session
    db = SessionLocal()

    try:
        # Calculate overall accuracy rate
        stats = calculate_accuracy_rate(db)
        if stats:
            print_statistics(stats)
        else:
            logger.error("Could not calculate accuracy rate")

        # Calculate by user if requested
        if args.by_user:
            user_stats = calculate_accuracy_by_user(db, limit=args.limit)
            print_user_statistics(user_stats)

        # Calculate by problem if requested
        if args.by_problem:
            problem_stats = calculate_accuracy_by_problem(db, limit=args.limit)
            print_problem_statistics(problem_stats)

    except Exception as e:
        logger.error(f"Error calculating accuracy rate: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
    finally:
        db.close()

    logger.success("Analysis complete!")


if __name__ == "__main__":
    main()
