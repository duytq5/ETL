# ETL Scripts

Individual scripts for loading MOOCCubeX data into PostgreSQL with checkpoint support.

All scripts automatically resume from checkpoint if one exists. To start fresh, simply delete the checkpoint file.

## Available Scripts

### 1. Load Concepts
```bash
python scripts/load_concepts.py
```

Loads concept entities from `entities/concept.json`. Checkpoints are saved every 1000 records.

**To start fresh:** Delete `checkpoints/concepts.txt`

### 2. Load Courses
```bash
python scripts/load_courses.py
```

Loads course entities from `entities/course.json`. Checkpoints are saved every 500 records.

**To start fresh:** Delete `checkpoints/courses.txt`

### 3. Load Concept-Course Mapping
```bash
python scripts/load_concept_course_mapping.py
```

Loads concept-course relationships from `relations/concept-course.txt`. Checkpoints are saved every 5000 records.

**To start fresh:** Delete `checkpoints/concept_course_mapping.txt`

## Checkpoint System

- **Automatic resume**: Scripts always check for existing checkpoints and resume automatically
- **Checkpoint files**: Stored in `checkpoints/*.txt` with the last processed line number
- **Interrupt handling**: Press Ctrl+C to pause - progress is saved automatically
- **Starting fresh**: Just delete the relevant checkpoint file

## Workflow

1. **Start PostgreSQL**
   ```bash
   docker-compose up -d
   ```

2. **Run scripts in order**
   ```bash
   # Step 1: Load concepts
   python scripts/load_concepts.py

   # Step 2: Load courses
   python scripts/load_courses.py

   # Step 3: Load concept-course relationships
   python scripts/load_concept_course_mapping.py
   ```

3. **If interrupted, just re-run**
   ```bash
   # The script will automatically resume from where it left off
   python scripts/load_concepts.py
   ```

## Configuration

Each script accepts a `--data-dir` parameter to specify a custom MOOCCubeX data directory:

```bash
python scripts/load_concepts.py --data-dir /path/to/MOOCCubeX
```

## Notes

- Concepts and Courses have a many-to-many relationship
- The concept-course mapping script should run after both concepts and courses are loaded
- Resources and school relationships will be populated in future scripts
- Batch sizes and checkpoint intervals can be adjusted in each script's constants