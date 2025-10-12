"""Load Exercises from MOOCCubeX course.json into PostgreSQL.

Extracts exercise resources from course.json where resource_id starts with 'Ex_'.

Automatically resumes from checkpoint if one exists.
To start fresh, delete the checkpoint file: checkpoints/exercises.txt

Usage:
    python scripts/load_exercises.py                    # Load or resume
    python scripts/load_exercises.py --data-dir /path   # Custom data directory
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
from models import Exercise
from checkpoint import CheckpointManager


CHECKPOINT_NAME = "exercises"
CHECKPOINT_INTERVAL = 500  # Save checkpoint every N records
BATCH_SIZE = 200  # Insert in batches


def load_exercises(
    data_file: Path,
    db: Session,
    checkpoint_mgr: CheckpointManager
) -> None:
    """Load exercises from course.json file into database.

    Extracts exercise resources where resource_id starts with 'Ex_'.

    Args:
        data_file: Path to course.json file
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
    exercises_batch = []
    current_line = 0
    processed_count = 0
    skipped_count = 0

    with open(data_file, 'r', encoding='utf-8') as f:
        progress_bar = tqdm(total=total_lines, initial=start_line, desc="Loading exercises")

        for line in f:
            current_line += 1

            # Skip already processed lines
            if current_line <= start_line:
                progress_bar.update(1)
                continue

            try:
                course = json.loads(line.strip())
                course_id = course.get('id')
                resources = course.get('resource', [])

                # Extract exercises from resources
                for resource in resources:
                    resource_id = resource.get('resource_id', '')

                    # Only process exercise resources (resource_id starts with 'Ex_')
                    if not resource_id.startswith('Ex_'):
                        continue

                    # Create Exercise object
                    exercise = Exercise(
                        id=resource_id,
                        course_id=course_id,
                        chapter=resource.get('chapter'),
                        titles=resource.get('titles'),
                        extra_info=resource
                    )

                    exercises_batch.append(exercise)
                    processed_count += 1

                    # Batch insert
                    if len(exercises_batch) >= BATCH_SIZE:
                        db.bulk_save_objects(exercises_batch)
                        db.commit()
                        exercises_batch = []

                # Save checkpoint periodically (after processing each course)
                if current_line % CHECKPOINT_INTERVAL == 0:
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
        if exercises_batch:
            db.bulk_save_objects(exercises_batch)
            db.commit()

        progress_bar.close()

    # Save final checkpoint
    checkpoint_mgr.save_checkpoint(CHECKPOINT_NAME, current_line)
    logger.success(f"Loaded {processed_count} exercises successfully!")


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(description="Load exercises into database")
    parser.add_argument(
        "--data-dir",
        type=str,
        default="../MOOCCubeX",
        help="Path to MOOCCubeX data directory"
    )
    args = parser.parse_args()

    # Setup paths
    data_dir = Path(args.data_dir)
    data_file = data_dir / "entities" / "course.json"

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
        logger.info("To start fresh, delete: checkpoints/exercises.txt")

    # Load exercises (auto-resumes if checkpoint exists)
    db = SessionLocal()
    try:
        load_exercises(data_file, db, checkpoint_mgr)
    except KeyboardInterrupt:
        logger.warning("\nInterrupted by user. Progress saved to checkpoint.")
        sys.exit(0)
    except Exception as e:
        logger.error(f"ETL failed: {e}")
        db.rollback()
        sys.exit(1)
    finally:
        db.close()

    logger.success("Exercises loaded successfully!")


if __name__ == "__main__":
    main()
