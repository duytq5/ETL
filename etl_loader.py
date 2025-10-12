"""ETL loader for MOOCCubeX data."""

import json
import os
from pathlib import Path
from typing import List, Dict, Any
from tqdm import tqdm
from loguru import logger
from sqlalchemy.orm import Session

from database import SessionLocal, init_db, test_connection
from models import (
    Course, Video, Problem, User, School, Teacher,
    Concept, Comment, Reply, UserVideo, UserProblem
)


class MOOCCubeXLoader:
    """Loader class for MOOCCubeX data."""

    def __init__(self, data_dir: str = "../MOOCCubeX"):
        """Initialize loader with data directory path."""
        self.data_dir = Path(data_dir)
        self.entities_dir = self.data_dir / "entities"
        self.relations_dir = self.data_dir / "relations"

    def load_json_file(self, file_path: Path) -> List[Dict[str, Any]]:
        """Load JSON file and return list of records."""
        logger.info(f"Loading {file_path.name}...")
        data = []

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                for line in tqdm(f, desc=f"Reading {file_path.name}"):
                    try:
                        record = json.loads(line.strip())
                        data.append(record)
                    except json.JSONDecodeError:
                        continue
        except Exception as e:
            logger.error(f"Error loading {file_path}: {e}")

        logger.success(f"Loaded {len(data)} records from {file_path.name}")
        return data

    def load_schools(self, db: Session, batch_size: int = 1000):
        """Load school entities."""
        file_path = self.entities_dir / "school.json"
        if not file_path.exists():
            logger.warning(f"{file_path} not found, skipping...")
            return

        data = self.load_json_file(file_path)

        schools = []
        for record in tqdm(data, desc="Processing schools"):
            school = School(
                id=record.get('id'),
                name=record.get('name'),
                province=record.get('province'),
                extra_info=record
            )
            schools.append(school)

            if len(schools) >= batch_size:
                db.bulk_save_objects(schools)
                db.commit()
                schools = []

        if schools:
            db.bulk_save_objects(schools)
            db.commit()

        logger.success(f"Loaded {len(data)} schools")

    def load_courses(self, db: Session, batch_size: int = 1000):
        """Load course entities."""
        file_path = self.entities_dir / "course.json"
        if not file_path.exists():
            logger.warning(f"{file_path} not found, skipping...")
            return

        data = self.load_json_file(file_path)

        courses = []
        for record in tqdm(data, desc="Processing courses"):
            course = Course(
                id=record.get('id'),
                name=record.get('name'),
                about=record.get('about'),
                school_id=record.get('school_id'),
                prerequisites=record.get('prerequisites'),
                extra_info=record
            )
            courses.append(course)

            if len(courses) >= batch_size:
                db.bulk_save_objects(courses)
                db.commit()
                courses = []

        if courses:
            db.bulk_save_objects(courses)
            db.commit()

        logger.success(f"Loaded {len(data)} courses")

    def load_videos(self, db: Session, batch_size: int = 1000):
        """Load video entities."""
        file_path = self.entities_dir / "video.json"
        if not file_path.exists():
            logger.warning(f"{file_path} not found, skipping...")
            return

        data = self.load_json_file(file_path)

        videos = []
        for record in tqdm(data, desc="Processing videos"):
            video = Video(
                id=record.get('id'),
                name=record.get('name'),
                course_id=record.get('course_id'),
                ccid=record.get('ccid'),
                caption=record.get('caption'),
                extra_info=record
            )
            videos.append(video)

            if len(videos) >= batch_size:
                db.bulk_save_objects(videos)
                db.commit()
                videos = []

        if videos:
            db.bulk_save_objects(videos)
            db.commit()

        logger.success(f"Loaded {len(data)} videos")

    def load_all_entities(self, db: Session):
        """Load all entity data in order."""
        logger.info("Starting ETL process for entities...")

        # Load in order to respect foreign key constraints
        self.load_schools(db)
        self.load_courses(db)
        self.load_videos(db)

        logger.success("All entities loaded successfully!")

    def run_etl(self):
        """Run the complete ETL process."""
        logger.info("Starting MOOCCubeX ETL process...")

        # Test connection
        if not test_connection():
            logger.error("Cannot connect to database. Please check your configuration.")
            return

        # Initialize database
        init_db()

        # Load data
        db = SessionLocal()
        try:
            self.load_all_entities(db)
        except Exception as e:
            logger.error(f"ETL process failed: {e}")
            db.rollback()
        finally:
            db.close()

        logger.success("ETL process completed!")


if __name__ == "__main__":
    loader = MOOCCubeXLoader()
    loader.run_etl()