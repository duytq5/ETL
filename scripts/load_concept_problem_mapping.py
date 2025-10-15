"""Load Concept-Problem mapping from MOOCCubeX data into PostgreSQL.

This script reads the concept-problem.txt file and populates the association table
that links concepts to problems.

File format: {concept_id}\t{problem_id}

Automatically resumes from checkpoint if one exists.
To start fresh, delete the checkpoint file: checkpoints/concept_problem_mapping.txt

Usage:
    python scripts/load_concept_problem_mapping.py                 # Load or resume
    python scripts/load_concept_problem_mapping.py --data-dir /path # Custom data directory
"""

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from tqdm import tqdm
from loguru import logger
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from database import SessionLocal, init_db, test_connection
from models import concept_problem_association, Concept, Problem
from checkpoint import CheckpointManager


CHECKPOINT_NAME = "concept_problem_mapping"
CHECKPOINT_INTERVAL = 5000  # Save checkpoint every N records
BATCH_SIZE = 1000  # Insert in batches


def load_concept_problem_mapping(
    data_file: Path,
    db: Session,
    checkpoint_mgr: CheckpointManager
) -> None:
    """Load concept-problem mappings from text file into association table.

    Args:
        data_file: Path to concept-problem.txt file
        db: Database session
        checkpoint_mgr: Checkpoint manager instance
    """
    # Load valid IDs from database for validation
    logger.info("Loading valid concept and problem IDs from database...")
    valid_concept_ids = set(c_id for (c_id,) in db.query(Concept.id).all())
    valid_problem_ids = set(p_id for (p_id,) in db.query(Problem.id).all())
    logger.info(f"Found {len(valid_concept_ids):,} concepts and {len(valid_problem_ids):,} problems in database")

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
    logger.info(f"Total records: {total_lines:,}")

    # Load data
    mappings_batch = []
    current_line = 0
    processed_count = 0
    skipped_count = 0
    skipped_invalid_format = 0
    skipped_missing_concept = 0
    skipped_missing_problem = 0

    with open(data_file, 'r', encoding='utf-8') as f:
        progress_bar = tqdm(total=total_lines, initial=start_line, desc="Loading concept-problem mappings")

        for line in f:
            current_line += 1

            # Skip already processed lines
            if current_line <= start_line:
                progress_bar.update(1)
                continue

            try:
                # Parse line: concept_id\tproblem_id
                parts = line.strip().split('\t')
                if len(parts) != 2:
                    logger.warning(f"Invalid format at line {current_line}: {line.strip()}")
                    skipped_invalid_format += 1
                    skipped_count += 1
                    progress_bar.update(1)
                    continue

                concept_id, problem_id = parts

                # Validate concept_id exists
                if concept_id not in valid_concept_ids:
                    skipped_missing_concept += 1
                    skipped_count += 1
                    progress_bar.update(1)
                    continue

                # Validate problem_id exists
                if problem_id not in valid_problem_ids:
                    skipped_missing_problem += 1
                    skipped_count += 1
                    progress_bar.update(1)
                    continue

                # Create mapping
                mapping = {
                    'concept_id': concept_id,
                    'problem_id': problem_id
                }

                mappings_batch.append(mapping)
                processed_count += 1

                # Batch insert
                if len(mappings_batch) >= BATCH_SIZE:
                    # Use insert with on_conflict_do_nothing to handle duplicates
                    stmt = insert(concept_problem_association).values(mappings_batch)
                    stmt = stmt.on_conflict_do_nothing()
                    db.execute(stmt)
                    db.commit()
                    mappings_batch = []

                # Save checkpoint periodically
                if processed_count % CHECKPOINT_INTERVAL == 0:
                    checkpoint_mgr.save_checkpoint(CHECKPOINT_NAME, current_line)

                progress_bar.update(1)

            except Exception as e:
                logger.error(f"Error processing line {current_line}: {e}")
                # Save checkpoint before failing
                checkpoint_mgr.save_checkpoint(CHECKPOINT_NAME, current_line - 1)
                raise

        # Insert remaining records
        if mappings_batch:
            stmt = insert(concept_problem_association).values(mappings_batch)
            stmt = stmt.on_conflict_do_nothing()
            db.execute(stmt)
            db.commit()

        progress_bar.close()

    # Save final checkpoint
    checkpoint_mgr.save_checkpoint(CHECKPOINT_NAME, current_line)
    logger.success(f"Loaded {processed_count:,} concept-problem mappings successfully!")
    if skipped_count > 0:
        logger.warning(f"Skipped {skipped_count:,} records total:")
        if skipped_invalid_format > 0:
            logger.warning(f"  - {skipped_invalid_format:,} records with invalid format")
        if skipped_missing_concept > 0:
            logger.warning(f"  - {skipped_missing_concept:,} records with missing concept_id")
        if skipped_missing_problem > 0:
            logger.warning(f"  - {skipped_missing_problem:,} records with missing problem_id")


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(description="Load concept-problem mappings into database")
    parser.add_argument(
        "--data-dir",
        type=str,
        default="../MOOCCubeX",
        help="Path to MOOCCubeX data directory"
    )
    args = parser.parse_args()

    # Setup paths
    data_dir = Path(args.data_dir)
    data_file = data_dir / "relations" / "concept-problem.txt"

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
        logger.info("To start fresh, delete: checkpoints/concept_problem_mapping.txt")

    # Load mappings (auto-resumes if checkpoint exists)
    db = SessionLocal()
    try:
        load_concept_problem_mapping(data_file, db, checkpoint_mgr)
    except KeyboardInterrupt:
        logger.warning("\nInterrupted by user. Progress saved to checkpoint.")
        sys.exit(0)
    except Exception as e:
        logger.error(f"ETL failed: {e}")
        db.rollback()
        sys.exit(1)
    finally:
        db.close()

    logger.success("Concept-problem mappings loaded successfully!")


if __name__ == "__main__":
    main()