# MOOCCubeX ETL Project

ETL pipeline for loading MOOCCubeX data into PostgreSQL database using SQLAlchemy.

## Prerequisites

- Docker and Docker Compose
- Python 3.8+
- [uv](https://github.com/astral-sh/uv) (recommended) or pip

## Setup

1. **Install uv** (if not already installed)

   ```bash
   # macOS/Linux
   curl -LsSf https://astral.sh/uv/install.sh | sh

   # Windows
   powershell -c "irm https://astral.sh/uv/install.ps1 | iex"
   ```

2. **Configure environment variables**

   Copy `.env.example` to `.env` and update with your credentials:
   ```bash
   cp .env.example .env
   ```

3. **Start PostgreSQL with Docker**

   ```bash
   docker-compose up -d
   ```

   This will start:
   - PostgreSQL on port 5432
   - pgAdmin on port 5050 (http://localhost:5050)

4. **Install Python dependencies**

   Using uv (recommended - much faster):
   ```bash
   uv sync
   ```

   Or using pip:
   ```bash
   pip install -r requirements.txt
   ```

## Usage

### Test Database Connection

```bash
# With uv
uv run python -c "from database import test_connection; test_connection()"

# Or with python directly
python -c "from database import test_connection; test_connection()"
```

### Run ETL Process

```bash
# With uv
uv run python etl_loader.py

# Or with python directly
python etl_loader.py
```

### Access pgAdmin

1. Open http://localhost:5050
2. Login with:
   - Email: admin@mooccubex.local
   - Password: admin

## Docker Commands

- Start services: `docker-compose up -d`
- Stop services: `docker-compose down`
- View logs: `docker-compose logs -f postgres`
- Restart services: `docker-compose restart`

## Project Structure

```
ETL/
├── .env                    # Environment variables (not in git)
├── .env.example           # Example environment file
├── .python-version        # Python version specification
├── docker-compose.yml     # Docker services configuration
├── pyproject.toml         # Project metadata and dependencies (uv)
├── requirements.txt       # Python dependencies (pip fallback)
├── database.py           # Database connection setup
├── models.py             # SQLAlchemy models
├── etl_loader.py         # ETL pipeline script
└── README.md             # This file
```

## Database Schema

The database includes tables for:
- Courses, Videos, Problems
- Users, Schools, Teachers
- Concepts, Comments, Replies
- User interactions (UserVideo, UserProblem)