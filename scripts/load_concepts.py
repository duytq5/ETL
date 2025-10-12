"""Load Concepts from MOOCCubeX data into PostgreSQL.

Automatically resumes from checkpoint if one exists.
To start fresh, delete the checkpoint file: checkpoints/concepts.txt

Usage:
    python scripts/load_concepts.py                    # Load or resume
    python scripts/load_concepts.py --data-dir /path   # Custom data directory
"""

import json
import sys
from pathlib import Path
from typing import Optional

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from tqdm import tqdm
from loguru import logger
from sqlalchemy.orm import Session

from database import SessionLocal, init_db, test_connection
from models import Concept
from checkpoint import CheckpointManager


CHECKPOINT_NAME = "concepts"
CHECKPOINT_INTERVAL = 1000  # Save checkpoint every N records
BATCH_SIZE = 500  # Insert in batches


def load_concepts(
    data_file: Path,
    db: Session,
    checkpoint_mgr: CheckpointManager
) -> None:
    """Load concepts from JSON file into database.

    Args:
        data_file: Path to concepts JSON file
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
    concepts_batch = []
    current_line = 0
    processed_count = 0

    with open(data_file, 'r', encoding='utf-8') as f:
        progress_bar = tqdm(total=total_lines, initial=start_line, desc="Loading concepts")

        for line in f:
            current_line += 1

            # Skip already processed lines
            if current_line <= start_line:
                progress_bar.update(1)
                continue

            try:
                record = json.loads(line.strip())

                # Extract field from ID (format: K_{name}_{field})
                concept_id = record.get('id', '')
                field = None
                if concept_id.startswith('K_'):
                    # Split by underscore and take the last part as field
                    parts = concept_id.split('_')
                    if len(parts) >= 3:
                        field = parts[-1]  # Last part is the field

                # Create Concept object
                concept = Concept(
                    id=concept_id,
                    name=record.get('name', ''),
                    field=field,
                    extra_info=record
                )

                concepts_batch.append(concept)
                processed_count += 1

                # Batch insert
                if len(concepts_batch) >= BATCH_SIZE:
                    db.bulk_save_objects(concepts_batch)
                    db.commit()
                    concepts_batch = []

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
        if concepts_batch:
            db.bulk_save_objects(concepts_batch)
            db.commit()

        progress_bar.close()

    # Save final checkpoint
    checkpoint_mgr.save_checkpoint(CHECKPOINT_NAME, current_line)
    logger.success(f"Loaded {processed_count} concepts successfully!")


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(description="Load concepts into database")
    parser.add_argument(
        "--data-dir",
        type=str,
        default="../MOOCCubeX",
        help="Path to MOOCCubeX data directory"
    )
    args = parser.parse_args()

    # Setup paths
    data_dir = Path(args.data_dir)
    data_file = data_dir / "entities" / "concept.json"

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
        logger.info(f"Found checkpoint at line {checkpoint_info['line_number']}")
        logger.info("To start fresh, delete: checkpoints/concepts.txt")

    # Load concepts (auto-resumes if checkpoint exists)
    db = SessionLocal()
    try:
        load_concepts(data_file, db, checkpoint_mgr)
    except KeyboardInterrupt:
        logger.warning("\nInterrupted by user. Progress saved to checkpoint.")
        sys.exit(0)
    except Exception as e:
        logger.error(f"ETL failed: {e}")
        db.rollback()
        sys.exit(1)
    finally:
        db.close()

    logger.success("Concepts loaded successfully!")


if __name__ == "__main__":
    main()