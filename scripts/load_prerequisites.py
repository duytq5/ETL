"""Load Prerequisites from MOOCCubeX data into PostgreSQL.

Loads prerequisite relationships between concepts from cs.json, math.json, and psy.json.
Only inserts records where ground_truth = 1 (actual prerequisite relationships).

Automatically resumes from checkpoint if one exists.
To start fresh, delete the checkpoint file: checkpoints/prerequisites.txt

Usage:
    python scripts/load_prerequisites.py                    # Load or resume
    python scripts/load_prerequisites.py --data-dir /path   # Custom data directory
"""

import json
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from tqdm import tqdm
from loguru import logger
from sqlalchemy.orm import Session
from sqlalchemy import text

from database import SessionLocal, init_db, test_connection
from models import Prerequisite, Concept
from checkpoint import CheckpointManager


CHECKPOINT_NAME = "prerequisites"
CHECKPOINT_INTERVAL = 500  # Save checkpoint every N records
BATCH_SIZE = 200  # Insert in batches

# Map of field files
FIELD_FILES = {
    'cs': 'cs.json',
    'math': 'math.json',
    'psy': 'psy.json'
}


def build_concept_name_to_id_map(db: Session) -> dict[str, str]:
    """Build a mapping from concept name to concept ID.

    Args:
        db: Database session

    Returns:
        Dictionary mapping concept name to concept ID
    """
    logger.info("Building concept name->ID map...")

    # Query all concepts (name is unique)
    concepts = db.query(Concept).all()

    # Build name -> id mapping
    name_to_id = {concept.name: concept.id for concept in concepts}

    logger.info(f"Built map with {len(name_to_id)} concepts")
    return name_to_id


def load_prerequisites_for_field(
    data_file: Path,
    field: str,
    db: Session,
    checkpoint_mgr: CheckpointManager,
    start_line: int = 0
) -> tuple[int, int]:
    """Load prerequisites for a specific field.

    Args:
        data_file: Path to field JSON file
        field: Field name (cs, math, or psy)
        db: Database session
        checkpoint_mgr: Checkpoint manager instance
        start_line: Line number to start from

    Returns:
        Tuple of (lines_processed, records_inserted)
    """
    logger.info(f"Loading {field} prerequisites from {data_file.name}...")

    # Build mapping from concept name to ID
    name_to_id = build_concept_name_to_id_map(db)

    # Count total lines
    with open(data_file, 'r', encoding='utf-8') as f:
        total_lines = sum(1 for _ in f)

    prerequisites_batch = []
    current_line = 0
    inserted_count = 0
    skipped_ground_truth = 0  # Skipped because ground_truth != 1
    skipped_not_found_c1_c2 = 0  # Skipped because c1 or c2 not found in database
    missing_concepts = set()

    with open(data_file, 'r', encoding='utf-8') as f:
        progress_bar = tqdm(
            total=total_lines,
            initial=start_line,
            desc=f"Loading {field} prerequisites"
        )

        for line in f:
            current_line += 1

            # Skip already processed lines
            if current_line <= start_line:
                progress_bar.update(1)
                continue

            try:
                record = json.loads(line.strip())

                # Only insert if ground_truth = 1 (actual prerequisite relationship)
                if record.get('ground_truth') != 1:
                    skipped_ground_truth += 1
                    progress_bar.update(1)
                    continue

                # Get concept names from JSON
                c1_name = record.get('c1')
                c2_name = record.get('c2')

                # Map names to IDs
                c1_id = name_to_id.get(c1_name)
                c2_id = name_to_id.get(c2_name)

                # Skip if either concept not found
                if not c1_id or not c2_id:
                    if not c1_id:
                        missing_concepts.add(c1_name)
                    if not c2_id:
                        missing_concepts.add(c2_name)
                    skipped_not_found_c1_c2 += 1
                    progress_bar.update(1)
                    continue

                # Extract prediction scores (use the second value which is confidence for positive class)
                text_predict = record.get('text_predict', [])
                graph_predict = record.get('graph_predict', [])

                text_score = text_predict[1] if len(text_predict) > 1 else None
                graph_score = graph_predict[1] if len(graph_predict) > 1 else None

                # Create Prerequisite object with concept IDs
                prerequisite = Prerequisite(
                    prerequisite_concept_id=c1_id,
                    postrequisite_concept_id=c2_id,
                    field=field,
                    text_predict_score=text_score,
                    graph_predict_score=graph_score
                )

                prerequisites_batch.append(prerequisite)
                inserted_count += 1

                # Batch insert
                if len(prerequisites_batch) >= BATCH_SIZE:
                    db.bulk_save_objects(prerequisites_batch)
                    db.commit()
                    prerequisites_batch = []

                progress_bar.update(1)

            except json.JSONDecodeError as e:
                logger.warning(f"Failed to parse line {current_line} in {field}: {e}")
                progress_bar.update(1)
                continue
            except Exception as e:
                logger.error(f"Error processing line {current_line} in {field}: {e}")
                raise

        # Insert remaining records
        if prerequisites_batch:
            db.bulk_save_objects(prerequisites_batch)
            db.commit()

        progress_bar.close()

    # Log results with detailed skip reasons
    total_skipped = skipped_ground_truth + skipped_not_found_c1_c2
    logger.info(f"{field}: Inserted {inserted_count} prerequisites")
    logger.info(f"{field}: Skipped {total_skipped} total (ground_truth!=1: {skipped_ground_truth}, concepts not found: {skipped_not_found_c1_c2})")

    if missing_concepts:
        logger.warning(f"{field}: {len(missing_concepts)} unique concept names not found in database")
        logger.debug(f"Missing concepts (first 10): {list(missing_concepts)[:10]}")

    return current_line, inserted_count


def load_prerequisites(
    data_dir: Path,
    db: Session,
    checkpoint_mgr: CheckpointManager
) -> None:
    """Load all prerequisite relationships from cs, math, and psy files.

    Args:
        data_dir: Path to MOOCCubeX data directory
        db: Database session
        checkpoint_mgr: Checkpoint manager instance
    """
    # Check for existing checkpoint
    checkpoint_data = checkpoint_mgr.load_checkpoint(CHECKPOINT_NAME)
    if checkpoint_data is not None:
        logger.info(f"Resuming from checkpoint: {checkpoint_data}")
        # Checkpoint format: "field:line_number"
        start_field, start_line = checkpoint_data.split(':')
        start_line = int(start_line)
    else:
        start_field = None
        start_line = 0

    total_inserted = 0
    fields_to_process = list(FIELD_FILES.keys())

    # Skip fields that have already been completed
    if start_field:
        try:
            start_index = fields_to_process.index(start_field)
            fields_to_process = fields_to_process[start_index:]
        except ValueError:
            logger.warning(f"Unknown field in checkpoint: {start_field}, starting from beginning")
            start_field = None
            start_line = 0

    for field in fields_to_process:
        file_name = FIELD_FILES[field]
        data_file = data_dir / "prerequisites" / file_name

        if not data_file.exists():
            logger.warning(f"File not found: {data_file}, skipping {field}")
            continue

        # Use start_line only for the first field being processed
        field_start_line = start_line if field == start_field else 0

        try:
            lines_processed, inserted_count = load_prerequisites_for_field(
                data_file, field, db, checkpoint_mgr, field_start_line
            )
            total_inserted += inserted_count

            # Save checkpoint after each field
            checkpoint_mgr.save_checkpoint(CHECKPOINT_NAME, f"{field}:{lines_processed}")

        except Exception as e:
            logger.error(f"Failed to load {field} prerequisites: {e}")
            raise

    logger.success(f"Loaded {total_inserted} total prerequisite relationships!")


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(description="Load prerequisites into database")
    parser.add_argument(
        "--data-dir",
        type=str,
        default="../MOOCCubeX",
        help="Path to MOOCCubeX data directory"
    )
    args = parser.parse_args()

    # Setup paths
    data_dir = Path(args.data_dir)
    prerequisites_dir = data_dir / "prerequisites"

    if not prerequisites_dir.exists():
        logger.error(f"Prerequisites directory not found: {prerequisites_dir}")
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
        logger.info(f"Found checkpoint: {checkpoint_info}")
        logger.info("To start fresh, delete: checkpoints/prerequisites.txt")

    # Load prerequisites (auto-resumes if checkpoint exists)
    db = SessionLocal()
    try:
        load_prerequisites(data_dir, db, checkpoint_mgr)
    except KeyboardInterrupt:
        logger.warning("\nInterrupted by user. Progress saved to checkpoint.")
        sys.exit(0)
    except Exception as e:
        logger.error(f"ETL failed: {e}")
        db.rollback()
        sys.exit(1)
    finally:
        db.close()

    logger.success("Prerequisites loaded successfully!")


if __name__ == "__main__":
    main()