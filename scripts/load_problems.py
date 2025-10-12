"""Load Problems from MOOCCubeX data into PostgreSQL.

Automatically resumes from checkpoint if one exists.
To start fresh, delete the checkpoint file: checkpoints/problems.txt

Usage:
    python scripts/load_problems.py                    # Load or resume
    python scripts/load_problems.py --data-dir /path   # Custom data directory
"""

import json
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from tqdm import tqdm
from loguru import logger
from sqlalchemy.orm import Session

from database import SessionLocal, init_db, test_connection
from models import Problem
from checkpoint import CheckpointManager


CHECKPOINT_NAME = "problems"
CHECKPOINT_INTERVAL = 1000  # Save checkpoint every N records
BATCH_SIZE = 500  # Insert in batches


def sanitize_string(value):
    """Remove NUL (0x00) characters from strings.

    PostgreSQL does not allow NUL characters in string literals.
    """
    if value is None:
        return None
    if isinstance(value, str):
        return value.replace('\x00', '')
    return value


def sanitize_dict(data):
    """Recursively remove NUL characters from dictionary values."""
    if isinstance(data, dict):
        return {k: sanitize_dict(v) for k, v in data.items()}
    elif isinstance(data, list):
        return [sanitize_dict(item) for item in data]
    elif isinstance(data, str):
        return data.replace('\x00', '')
    return data


def load_problems(
    data_file: Path,
    db: Session,
    checkpoint_mgr: CheckpointManager
) -> None:
    """Load problems from JSON file into database.

    Args:
        data_file: Path to problem.json file
        db: Database session
        checkpoint_mgr: Checkpoint manager instance
    """
    # Always check for existing checkpoint
    start_line = 0
    saved_line = checkpoint_mgr.load_checkpoint(CHECKPOINT_NAME)
    if saved_line is not None:
        start_line = int(saved_line)
        logger.info(f"Resuming from checkpoint at line {start_line}")

    # Count total lines for progress bar
    logger.info("Counting total records...")
    with open(data_file, 'r', encoding='utf-8') as f:
        total_lines = sum(1 for _ in f)
    logger.info(f"Total records: {total_lines}")

    # Load data
    problems_batch = []
    current_line = 0
    processed_count = 0

    with open(data_file, 'r', encoding='utf-8') as f:
        progress_bar = tqdm(total=total_lines, initial=start_line, desc="Loading problems")

        for line in f:
            current_line += 1

            # Skip already processed lines
            if current_line <= start_line:
                progress_bar.update(1)
                continue

            try:
                record = json.loads(line.strip())

                # Sanitize the entire record to remove NUL characters
                record = sanitize_dict(record)

                # Create Problem ID in format: Pm_{problem_id}
                problem_id = record.get('problem_id')
                problem_full_id = f"Pm_{problem_id}"

                # Create Problem object with sanitized data
                problem = Problem(
                    id=problem_full_id,
                    problem_id=problem_id,
                    title=sanitize_string(record.get('title')),
                    content=sanitize_string(record.get('content')),
                    option=record.get('option'),
                    answer=sanitize_string(record.get('answer')),
                    score=record.get('score'),
                    type=record.get('type'),
                    typetext=sanitize_string(record.get('typetext')),
                    location=sanitize_string(record.get('location')),
                    context_id=record.get('context_id'),
                    exercise_id=sanitize_string(record.get('exercise_id')),
                    language=sanitize_string(record.get('language')),
                    extra_info=record
                )

                problems_batch.append(problem)
                processed_count += 1

                # Batch insert
                if len(problems_batch) >= BATCH_SIZE:
                    db.bulk_save_objects(problems_batch)
                    db.commit()
                    problems_batch = []

                # Save checkpoint periodically
                if processed_count % CHECKPOINT_INTERVAL == 0:
                    checkpoint_mgr.save_checkpoint(CHECKPOINT_NAME, current_line)

                progress_bar.update(1)

            except json.JSONDecodeError as e:
                logger.warning(f"Failed to parse line {current_line}: {e}")
                progress_bar.update(1)
                continue
            except Exception as e:
                logger.error(f"Error processing line {current_line}: {e}")
                # Save checkpoint before failing
                checkpoint_mgr.save_checkpoint(CHECKPOINT_NAME, current_line - 1)
                raise

        # Insert remaining records
        if problems_batch:
            db.bulk_save_objects(problems_batch)
            db.commit()

        progress_bar.close()

    # Save final checkpoint
    checkpoint_mgr.save_checkpoint(CHECKPOINT_NAME, current_line)
    logger.success(f"Loaded {processed_count} problems successfully!")


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(description="Load problems into database")
    parser.add_argument(
        "--data-dir",
        type=str,
        default="../MOOCCubeX",
        help="Path to MOOCCubeX data directory"
    )
    args = parser.parse_args()

    # Setup paths
    data_dir = Path(args.data_dir)
    data_file = data_dir / "entities" / "problem.json"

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
        logger.info("To start fresh, delete: checkpoints/problems.txt")

    # Load problems (auto-resumes if checkpoint exists)
    db = SessionLocal()
    try:
        load_problems(data_file, db, checkpoint_mgr)
    except KeyboardInterrupt:
        logger.warning("\nInterrupted by user. Progress saved to checkpoint.")
        sys.exit(0)
    except Exception as e:
        logger.error(f"ETL failed: {e}")
        db.rollback()
        sys.exit(1)
    finally:
        db.close()

    logger.success("Problems loaded successfully!")


if __name__ == "__main__":
    main()
