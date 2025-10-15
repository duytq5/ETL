"""Analyze concept-problem relationships.

This script analyzes which concepts are linked to the most problems
and generates statistical analysis with a markdown report.

Usage:
    python analyze/concept_problem_analysis.py
"""

import sys
from pathlib import Path
from datetime import datetime
from collections import Counter
import statistics

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from loguru import logger
from sqlalchemy import func, text
from database import SessionLocal, test_connection
from models import Concept, concept_problem_association


def get_concept_problem_counts(db):
    """Get problem counts for all concepts.

    Args:
        db: Database session

    Returns:
        list: List of tuples (concept_id, concept_name, problem_count)
    """
    logger.info("Querying concept-problem relationships...")

    query = db.query(
        Concept.id.label('concept_id'),
        Concept.name.label('concept_name'),
        func.count(concept_problem_association.c.problem_id).label('problem_count')
    ).join(
        concept_problem_association,
        Concept.id == concept_problem_association.c.concept_id
    ).group_by(
        Concept.id,
        Concept.name
    ).order_by(
        func.count(concept_problem_association.c.problem_id).desc()
    )

    results = query.all()
    logger.info(f"Found {len(results)} concepts with problem links")

    return results


def calculate_statistics(problem_counts):
    """Calculate statistical measures for problem counts.

    Args:
        problem_counts: List of problem count integers

    Returns:
        dict: Dictionary of statistical measures
    """
    if not problem_counts:
        return None

    sorted_counts = sorted(problem_counts, reverse=True)

    stats = {
        'total_concepts': len(problem_counts),
        'total_problems': sum(problem_counts),
        'mean': statistics.mean(problem_counts),
        'median': statistics.median(problem_counts),
        'mode': statistics.mode(problem_counts) if problem_counts else None,
        'std_dev': statistics.stdev(problem_counts) if len(problem_counts) > 1 else 0,
        'min': min(problem_counts),
        'max': max(problem_counts),
        'q1': statistics.quantiles(problem_counts, n=4)[0] if len(problem_counts) >= 4 else None,
        'q3': statistics.quantiles(problem_counts, n=4)[2] if len(problem_counts) >= 4 else None,
    }

    return stats


def create_histogram(problem_counts, bins=10):
    """Create a text-based histogram of problem count distribution.

    Args:
        problem_counts: List of problem count integers
        bins: Number of bins for histogram

    Returns:
        str: Text representation of histogram
    """
    if not problem_counts:
        return "No data"

    min_val = min(problem_counts)
    max_val = max(problem_counts)
    bin_width = (max_val - min_val) / bins

    # Create bins
    histogram = [0] * bins
    for count in problem_counts:
        if count == max_val:
            bin_idx = bins - 1
        else:
            bin_idx = int((count - min_val) / bin_width)
        histogram[bin_idx] += 1

    # Find max frequency for scaling
    max_freq = max(histogram)
    scale = 50 / max_freq if max_freq > 0 else 1

    # Build histogram string
    lines = []
    for i, freq in enumerate(histogram):
        bin_start = min_val + i * bin_width
        bin_end = min_val + (i + 1) * bin_width
        bar = '█' * int(freq * scale)
        lines.append(f"{bin_start:6.1f} - {bin_end:6.1f} | {bar} ({freq})")

    return '\n'.join(lines)


def generate_markdown_report(results, stats, output_file):
    """Generate markdown report with analysis results.

    Args:
        results: List of (concept_id, concept_name, problem_count) tuples
        stats: Dictionary of statistical measures
        output_file: Path to output markdown file
    """
    logger.info(f"Generating markdown report: {output_file}")

    problem_counts = [r.problem_count for r in results]
    histogram = create_histogram(problem_counts, bins=15)

    with open(output_file, 'w', encoding='utf-8') as f:
        # Header
        f.write("# Concept-Problem Relationship Analysis\n\n")
        f.write(f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        f.write("---\n\n")

        # Summary Statistics
        f.write("## Summary Statistics\n\n")
        f.write("| Metric | Value |\n")
        f.write("|--------|-------|\n")
        f.write(f"| Total Concepts | {stats['total_concepts']:,} |\n")
        f.write(f"| Total Problems | {stats['total_problems']:,} |\n")
        f.write(f"| Mean Problems per Concept | {stats['mean']:.2f} |\n")
        f.write(f"| Median Problems per Concept | {stats['median']:.2f} |\n")
        f.write(f"| Mode (Most Common Count) | {stats['mode']} |\n")
        f.write(f"| Standard Deviation | {stats['std_dev']:.2f} |\n")
        f.write(f"| Minimum Problems | {stats['min']} |\n")
        f.write(f"| Maximum Problems | {stats['max']} |\n")
        if stats['q1'] is not None:
            f.write(f"| 25th Percentile (Q1) | {stats['q1']:.2f} |\n")
        if stats['q3'] is not None:
            f.write(f"| 75th Percentile (Q3) | {stats['q3']:.2f} |\n")
        f.write("\n")

        # Distribution
        f.write("## Distribution of Problems per Concept\n\n")
        f.write("```\n")
        f.write(histogram)
        f.write("\n```\n\n")

        # Top 20 Concepts
        f.write("## Top 20 Concepts by Problem Count\n\n")
        f.write("| Rank | Concept ID | Concept Name | Problems | % of Total |\n")
        f.write("|------|------------|--------------|----------|------------|\n")
        for i, result in enumerate(results[:20], 1):
            percentage = (result.problem_count / stats['total_problems']) * 100
            concept_name = result.concept_name or "N/A"
            f.write(f"| {i} | {result.concept_id} | {concept_name} | {result.problem_count:,} | {percentage:.2f}% |\n")
        f.write("\n")

        # Bottom 20 Concepts
        f.write("## Bottom 20 Concepts by Problem Count\n\n")
        f.write("| Rank | Concept ID | Concept Name | Problems | % of Total |\n")
        f.write("|------|------------|--------------|----------|------------|\n")
        bottom_20 = results[-20:] if len(results) > 20 else []
        for i, result in enumerate(reversed(bottom_20), 1):
            percentage = (result.problem_count / stats['total_problems']) * 100
            concept_name = result.concept_name or "N/A"
            rank = len(results) - i + 1
            f.write(f"| {rank} | {result.concept_id} | {concept_name} | {result.problem_count:,} | {percentage:.2f}% |\n")
        f.write("\n")

        # Full Table
        f.write("## Complete Ranking: All Concepts\n\n")
        f.write("| Rank | Concept ID | Concept Name | Problems | % of Total |\n")
        f.write("|------|------------|--------------|----------|------------|\n")
        for i, result in enumerate(results, 1):
            percentage = (result.problem_count / stats['total_problems']) * 100
            concept_name = result.concept_name or "N/A"
            f.write(f"| {i} | {result.concept_id} | {concept_name} | {result.problem_count:,} | {percentage:.2f}% |\n")
        f.write("\n")

        # Insights
        f.write("## Key Insights\n\n")

        # Most common concepts
        top_3 = results[:3]
        f.write("### Top 3 Most-Linked Concepts\n\n")
        for i, r in enumerate(top_3, 1):
            pct = (r.problem_count / stats['total_problems']) * 100
            f.write(f"{i}. **{r.concept_name or r.concept_id}**: {r.problem_count:,} problems ({pct:.2f}% of total)\n")
        f.write("\n")

        # Distribution insights
        f.write("### Distribution Insights\n\n")
        f.write(f"- The average concept is linked to **{stats['mean']:.1f} problems**\n")
        f.write(f"- Half of all concepts have **{stats['median']:.0f} or fewer** problem links\n")
        f.write(f"- The most common problem count is **{stats['mode']}** (appears most frequently)\n")
        f.write(f"- Problem counts vary significantly with a standard deviation of **{stats['std_dev']:.1f}**\n")

        if stats['max'] > stats['mean'] * 2:
            f.write(f"- There are **high outliers**: some concepts have {stats['max']} problems (much higher than average)\n")

        f.write("\n---\n\n")
        f.write("*Report generated by `ETL/analyze/concept_problem_analysis.py`*\n")

    logger.success(f"Report generated successfully: {output_file}")


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(description="Analyze concept-problem relationships")
    parser.add_argument(
        "--output",
        type=str,
        default="analyze/concept_problem_analysis_report.md",
        help="Output markdown file path"
    )
    args = parser.parse_args()

    # Test database connection
    if not test_connection():
        logger.error("Cannot connect to database. Please check your configuration.")
        sys.exit(1)

    # Create database session
    db = SessionLocal()

    try:
        # Get concept-problem counts
        results = get_concept_problem_counts(db)

        if not results:
            logger.error("No concept-problem relationships found in database")
            sys.exit(1)

        # Calculate statistics
        problem_counts = [r.problem_count for r in results]
        stats = calculate_statistics(problem_counts)

        # Print summary to console
        logger.info("=" * 70)
        logger.info("CONCEPT-PROBLEM ANALYSIS SUMMARY")
        logger.info("=" * 70)
        logger.info(f"Total Concepts: {stats['total_concepts']:,}")
        logger.info(f"Total Problems: {stats['total_problems']:,}")
        logger.info(f"Mean: {stats['mean']:.2f} | Median: {stats['median']:.2f} | Std Dev: {stats['std_dev']:.2f}")
        logger.info(f"Min: {stats['min']} | Max: {stats['max']}")
        logger.info("=" * 70)

        # Generate markdown report
        output_file = Path(args.output)
        generate_markdown_report(results, stats, output_file)

        logger.success(f"Analysis complete! Report saved to: {output_file}")

    except Exception as e:
        logger.error(f"Error during analysis: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
    finally:
        db.close()


if __name__ == "__main__":
    main()
