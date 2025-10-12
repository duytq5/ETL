"""Run all ETL scripts in order.

This master script runs all ETL scripts in the correct order to load
the complete MOOCCubeX dataset from scratch.

Usage:
    python run_all.py                    # Run all scripts
    python run_all.py --data-dir /path   # Custom data directory
"""

import sys
import subprocess
from pathlib import Path
from loguru import logger


def run_script(script_path: Path, data_dir: str = None) -> bool:
    """Run a single ETL script.

    Args:
        script_path: Path to the script to run
        data_dir: Optional custom data directory

    Returns:
        True if script succeeded, False otherwise
    """
    logger.info(f"{'='*60}")
    logger.info(f"Running: {script_path.name}")
    logger.info(f"{'='*60}")

    cmd = [sys.executable, str(script_path)]
    if data_dir:
        cmd.extend(["--data-dir", data_dir])

    try:
        result = subprocess.run(
            cmd,
            check=True,
            capture_output=False,  # Show output in real-time
            text=True
        )
        logger.success(f"✓ {script_path.name} completed successfully!")
        return True
    except subprocess.CalledProcessError as e:
        logger.error(f"✗ {script_path.name} failed with exit code {e.returncode}")
        return False
    except KeyboardInterrupt:
        logger.warning(f"\n✗ {script_path.name} interrupted by user")
        return False


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(
        description="Run all ETL scripts in order",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Scripts will be run in this order:
  1. load_concepts.py              - Load concept entities
  2. load_courses.py               - Load course entities
  3. load_concept_course_mapping.py - Load concept-course relationships
  4. load_prerequisites.py         - Load prerequisite relationships
  5. load_problems.py              - Load problem entities
  6. load_exercises.py             - Load exercise entities from courses
  7. load_problem_exercise_mapping.py - Load problem-exercise relationships

Each script automatically resumes from checkpoint if interrupted.
To start completely fresh, delete all files in the checkpoints/ directory.
        """
    )
    parser.add_argument(
        "--data-dir",
        type=str,
        default="../MOOCCubeX",
        help="Path to MOOCCubeX data directory"
    )
    parser.add_argument(
        "--skip",
        type=str,
        nargs="+",
        help="Scripts to skip (e.g., --skip concepts courses)"
    )
    args = parser.parse_args()

    # Define scripts in order
    scripts_dir = Path(__file__).parent / "scripts"
    scripts = [
        "load_concepts.py",
        "load_courses.py",
        "load_concept_course_mapping.py",
        "load_prerequisites.py",
        "load_problems.py",
        "load_exercises.py",
        "load_problem_exercise_mapping.py",
    ]

    # Filter out skipped scripts
    skip_list = args.skip or []
    scripts_to_run = []
    for script in scripts:
        # Check if script name (without .py) is in skip list
        script_name = script.replace("load_", "").replace(".py", "")
        if script_name in skip_list:
            logger.info(f"Skipping {script} (--skip flag)")
            continue
        scripts_to_run.append(script)

    logger.info("="*60)
    logger.info("MOOCCubeX ETL - Running All Scripts")
    logger.info("="*60)
    logger.info(f"Data directory: {args.data_dir}")
    logger.info(f"Scripts to run: {len(scripts_to_run)}")
    for i, script in enumerate(scripts_to_run, 1):
        logger.info(f"  {i}. {script}")
    logger.info("="*60)
    logger.info("")

    # Run each script
    failed_scripts = []
    for i, script_name in enumerate(scripts_to_run, 1):
        script_path = scripts_dir / script_name

        if not script_path.exists():
            logger.error(f"Script not found: {script_path}")
            failed_scripts.append(script_name)
            continue

        logger.info(f"\n[{i}/{len(scripts_to_run)}] Starting {script_name}...")

        success = run_script(script_path, args.data_dir)

        if not success:
            failed_scripts.append(script_name)
            logger.error(f"\n{'='*60}")
            logger.error(f"ETL FAILED at {script_name}")
            logger.error(f"{'='*60}")
            logger.info("To resume, run this script again. It will automatically continue from checkpoints.")
            sys.exit(1)

        logger.info("")

    # Summary
    logger.info("="*60)
    if failed_scripts:
        logger.error(f"ETL FAILED - {len(failed_scripts)} script(s) failed:")
        for script in failed_scripts:
            logger.error(f"  ✗ {script}")
        sys.exit(1)
    else:
        logger.success("="*60)
        logger.success("ALL ETL SCRIPTS COMPLETED SUCCESSFULLY!")
        logger.success("="*60)
        logger.success(f"Loaded data:")
        logger.success("  ✓ Concepts")
        logger.success("  ✓ Courses")
        logger.success("  ✓ Concept-Course mappings")
        logger.success("  ✓ Prerequisites (cs, math, psy)")
        logger.success("  ✓ Problems")
        logger.success("  ✓ Exercises")
        logger.success("  ✓ Problem-Exercise mappings")
        logger.success("="*60)


if __name__ == "__main__":
    main()