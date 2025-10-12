"""Analyze concepts and prerequisites from raw JSON files.

This script explores:
1. Count of ground_truth values (0, -1, 1)
2. Which c1/c2 concept names don't exist in concepts table
"""

import json
import sys
from pathlib import Path
from collections import Counter

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from loguru import logger

from database import SessionLocal, test_connection
from models import Concept


FIELD_FILES = {
    'cs': 'cs.json',
    'math': 'math.json',
    'psy': 'psy.json'
}


def analyze_prerequisites():
    """Analyze prerequisite data from JSON files."""

    if not test_connection():
        logger.error("Cannot connect to database")
        sys.exit(1)

    # Get all concept names from database
    logger.info("Loading concept names from database...")
    db = SessionLocal()
    try:
        valid_concept_names = set(name for (name,) in db.query(Concept.name).all())
        logger.info(f"Found {len(valid_concept_names):,} concepts in database\n")
    finally:
        db.close()

    # Setup paths
    data_dir = Path("../MOOCCubeX")
    prerequisites_dir = data_dir / "prerequisites"

    if not prerequisites_dir.exists():
        logger.error(f"Prerequisites directory not found: {prerequisites_dir}")
        sys.exit(1)

    # Counters for analysis
    total_records = 0
    ground_truth_counter = Counter()
    missing_c1_names = set()
    missing_c2_names = set()
    missing_either = set()

    logger.info("=" * 80)
    logger.info("ANALYZING PREREQUISITE JSON FILES")
    logger.info("=" * 80)

    # Process each field file
    for field, filename in FIELD_FILES.items():
        data_file = prerequisites_dir / filename

        if not data_file.exists():
            logger.warning(f"File not found: {data_file}")
            continue

        logger.info(f"\nProcessing {field} ({filename})...")

        field_records = 0
        field_ground_truth = Counter()
        field_missing_c1 = set()
        field_missing_c2 = set()

        with open(data_file, 'r', encoding='utf-8') as f:
            for line_num, line in enumerate(f, 1):
                try:
                    record = json.loads(line.strip())

                    # Count ground truth values
                    ground_truth = record.get('ground_truth')
                    ground_truth_counter[ground_truth] += 1
                    field_ground_truth[ground_truth] += 1

                    # Check if c1 and c2 exist in concepts
                    c1_name = record.get('c1')
                    c2_name = record.get('c2')

                    if c1_name and c1_name not in valid_concept_names:
                        missing_c1_names.add(c1_name)
                        field_missing_c1.add(c1_name)
                        missing_either.add(c1_name)

                    if c2_name and c2_name not in valid_concept_names:
                        missing_c2_names.add(c2_name)
                        field_missing_c2.add(c2_name)
                        missing_either.add(c2_name)

                    field_records += 1
                    total_records += 1

                except json.JSONDecodeError as e:
                    logger.warning(f"Failed to parse line {line_num} in {field}: {e}")
                    continue

        # Report field stats
        logger.info(f"  Total records: {field_records:,}")
        logger.info(f"  Ground truth distribution:")
        for gt_val in sorted(field_ground_truth.keys()):
            count = field_ground_truth[gt_val]
            pct = (count / field_records) * 100 if field_records else 0
            logger.info(f"    ground_truth = {gt_val}: {count:,} ({pct:.2f}%)")

        logger.info(f"  Missing concepts:")
        logger.info(f"    c1 not in database: {len(field_missing_c1):,} unique")
        logger.info(f"    c2 not in database: {len(field_missing_c2):,} unique")

    # Overall summary
    logger.info(f"\n{'=' * 80}")
    logger.info("OVERALL SUMMARY")
    logger.info("=" * 80)
    logger.info(f"\nTotal records across all fields: {total_records:,}")

    logger.info(f"\nGround truth distribution:")
    for gt_val in sorted(ground_truth_counter.keys()):
        count = ground_truth_counter[gt_val]
        pct = (count / total_records) * 100 if total_records else 0
        logger.info(f"  ground_truth = {gt_val}: {count:,} ({pct:.2f}%)")

    logger.info(f"\n  - ground_truth = 1: Actual prerequisite relationships")
    logger.info(f"  - ground_truth = 0: Not prerequisite relationships")
    logger.info(f"  - ground_truth = -1: Data not collected")

    logger.info(f"\nMissing concepts (not in concepts table):")
    logger.info(f"  Unique c1 names missing: {len(missing_c1_names):,}")
    logger.info(f"  Unique c2 names missing: {len(missing_c2_names):,}")
    logger.info(f"  Total unique concepts missing: {len(missing_either):,}")

    # Show some examples
    if missing_either:
        logger.info(f"\nSample missing concept names (first 20):")
        for idx, name in enumerate(sorted(missing_either)[:20], 1):
            in_c1 = "c1" if name in missing_c1_names else ""
            in_c2 = "c2" if name in missing_c2_names else ""
            positions = f"({in_c1}{', ' if in_c1 and in_c2 else ''}{in_c2})"
            logger.info(f"  {idx}. {name} {positions}")

    logger.info(f"\n{'=' * 80}")


def main():
    """Main entry point."""
    analyze_prerequisites()


if __name__ == "__main__":
    main()