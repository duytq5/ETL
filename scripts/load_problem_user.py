"""Load ProblemUser data from MOOCCubeX into PostgreSQL.

Automatically resumes from checkpoint if one exists.
To start fresh, delete the checkpoint file: checkpoints/problem_user.txt

Usage:
    python scripts/load_problem_user.py                    # Load or resume
    python scripts/load_problem_user.py --data-dir /path   # Custom data directory
"""

import json
import sys
from pathlib import Path
from datetime import datetime

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from loguru import logger
from sqlalchemy.orm import Session
from sqlalchemy.dialects.postgresql import insert

from database import SessionLocal, init_db, test_connection
from models import ProblemUser, Problem
from checkpoint import CheckpointManager


CHECKPOINT_NAME = "problem_user"
CHECKPOINT_INTERVAL = 10000  # Save checkpoint every N records
BATCH_SIZE = 1000  # Insert in batches


def sanitize_string(value):
    """Remove NUL (0x00) characters from strings.

    PostgreSQL does not allow NUL characters in string literals.
    """
    if value is None:
        return None
    if isinstance(value, str):
        return value.replace('\x00', '')
    return value


def parse_datetime(dt_str):
    """Parse datetime string to datetime object."""
    if not dt_str:
        return None
    try:
        return datetime.strptime(dt_str, '%Y-%m-%d %H:%M:%S')
    except (ValueError, TypeError):
        return None


def load_problem_user(
    data_file: Path,
    db: Session,
    checkpoint_mgr: CheckpointManager
) -> None:
    """Load problem-user relationships from JSON file into database.

    Args:
        data_file: Path to user-problem.json file
        db: Database session
        checkpoint_mgr: Checkpoint manager instance
    """
    # Load all valid problem IDs from the problems table
    logger.info("Loading valid problem IDs from database...")
    valid_problem_ids = set(p_id for (p_id,) in db.query(Problem.id).all())
    logger.info(f"Found {len(valid_problem_ids):,} valid problems in database")

    # Always check for existing checkpoint
    start_line = 0
    saved_line = checkpoint_mgr.load_checkpoint(CHECKPOINT_NAME)
    if saved_line is not None:
        start_line = int(saved_line)
        logger.info(f"Resuming from checkpoint at line {start_line}")

    # Count total lines for reporting
    logger.info("Counting total records...")
    with open(data_file, 'r', encoding='utf-8') as f:
        total_lines = sum(1 for _ in f)
    logger.info(f"Total records: {total_lines:,}")

    # Load data
    records_batch = []
    current_line = 0
    processed_count = 0
    skipped_count = 0
    skipped_missing_problem = 0

    with open(data_file, 'r', encoding='utf-8') as f:
        for line in f:
            current_line += 1

            # Skip already processed lines
            if current_line <= start_line:
                continue

            # Log progress every 100k records
            if current_line % 100000 == 0:
                progress_pct = (current_line / total_lines) * 100
                logger.info(f"Progress: {current_line:,}/{total_lines:,} ({progress_pct:.1f}%) | Processed: {processed_count:,} | Skipped: {skipped_count:,} (Missing problems: {skipped_missing_problem:,})")

            try:
                record = json.loads(line.strip())

                # Check if problem_id exists in database
                problem_id = sanitize_string(record.get('problem_id'))
                if problem_id not in valid_problem_ids:
                    skipped_missing_problem += 1
                    skipped_count += 1
                    continue

                # Prepare record data
                record_data = {
                    'log_id': sanitize_string(record.get('log_id')),
                    'problem_id': problem_id,
                    'user_id': sanitize_string(record.get('user_id')),
                    'is_correct': record.get('is_correct'),
                    'attempts': record.get('attempts'),
                    'score': record.get('score'),
                    'submit_time': parse_datetime(record.get('submit_time'))
                }

                records_batch.append(record_data)
                processed_count += 1

                # Batch insert with ON CONFLICT DO NOTHING
                if len(records_batch) >= BATCH_SIZE:
                    stmt = insert(ProblemUser).values(records_batch)
                    stmt = stmt.on_conflict_do_nothing(index_elements=['log_id'])
                    db.execute(stmt)
                    db.commit()
                    records_batch = []

                # Save checkpoint periodically
                if processed_count % CHECKPOINT_INTERVAL == 0:
                    checkpoint_mgr.save_checkpoint(CHECKPOINT_NAME, current_line)

            except json.JSONDecodeError as e:
                logger.warning(f"Failed to parse line {current_line}: {e}")
                skipped_count += 1
                continue
            except Exception as e:
                logger.error(f"Error processing line {current_line}: {e}")
                # Save checkpoint before failing
                checkpoint_mgr.save_checkpoint(CHECKPOINT_NAME, current_line - 1)
                raise

        # Insert remaining records with ON CONFLICT DO NOTHING
        if records_batch:
            stmt = insert(ProblemUser).values(records_batch)
            stmt = stmt.on_conflict_do_nothing(index_elements=['log_id'])
            db.execute(stmt)
            db.commit()

    # Save final checkpoint
    checkpoint_mgr.save_checkpoint(CHECKPOINT_NAME, current_line)
    logger.success(f"Loaded {processed_count:,} problem-user records successfully!")
    if skipped_count > 0:
        logger.warning(f"Skipped {skipped_count:,} records total")
        if skipped_missing_problem > 0:
            logger.warning(f"  - {skipped_missing_problem:,} records skipped due to missing problem_id")
        other_skips = skipped_count - skipped_missing_problem
        if other_skips > 0:
            logger.warning(f"  - {other_skips:,} records skipped due to other errors")


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(description="Load problem-user data into database")
    parser.add_argument(
        "--data-dir",
        type=str,
        default="../MOOCCubeX",
        help="Path to MOOCCubeX data directory"
    )
    args = parser.parse_args()

    # Setup paths
    data_dir = Path(args.data_dir)
    data_file = data_dir / "relations" / "user-problem.json"

    if not data_file.exists():
        logger.error(f"Data file not found: {data_file}")
        sys.exit(1)

    # Test database connection
    if not test_connection():
        logger.error("Cannot connect to database. Please check your configuration.")
        sys.exit(1)

    # Initialize database (create tables)
    logger.info("Initializing database...")
    init_db()

    # Setup checkpoint manager
    checkpoint_mgr = CheckpointManager()

    # Check if checkpoint exists
    checkpoint_info = checkpoint_mgr.get_checkpoint_info(CHECKPOINT_NAME)
    if checkpoint_info["exists"]:
        logger.info(f"Found checkpoint at line {checkpoint_info['value']}")
        logger.info("To start fresh, delete: checkpoints/problem_user.txt")

    # Load problem-user data (auto-resumes if checkpoint exists)
    db = SessionLocal()
    try:
        load_problem_user(data_file, db, checkpoint_mgr)
    except KeyboardInterrupt:
        logger.warning("\nInterrupted by user. Progress saved to checkpoint.")
        sys.exit(0)
    except Exception as e:
        logger.error(f"ETL failed: {e}")
        db.rollback()
        sys.exit(1)
    finally:
        db.close()

    logger.success("Problem-user data loaded successfully!")


if __name__ == "__main__":
    main()