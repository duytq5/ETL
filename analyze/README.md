# Analysis Scripts

This directory contains scripts for analyzing data from the MOOCCubeX database.

## accuracy_rate.py

Calculate the accuracy rate from the `problem_user` table.

### What it calculates

**Accuracy Rate**: The average ratio of correct answers to attempts across all student submissions.

Formula: `Average of (is_correct / attempts)` for all records

### Usage

Basic usage (shows overall accuracy):
```bash
python analyze/accuracy_rate.py
```

Show accuracy by user (top 10 users):
```bash
python analyze/accuracy_rate.py --by-user
```

Show accuracy by problem (top 10 problems by submission count):
```bash
python analyze/accuracy_rate.py --by-problem
```

Show both user and problem statistics:
```bash
python analyze/accuracy_rate.py --by-user --by-problem
```

Customize the limit for grouped results:
```bash
python analyze/accuracy_rate.py --by-user --limit 20
```

### Output

The script provides:
- **Total Records Analyzed**: Number of valid submissions
- **Average Accuracy Rate**: Average of (is_correct / attempts) for each record
- **Overall Accuracy**: Total correct answers / Total attempts across all submissions
- **Top Users by Accuracy**: Users with highest accuracy rates (optional)
- **Top Problems by Submissions**: Problems with most submissions (optional)

### Notes

- Records with `attempts = 0` are excluded to avoid division by zero
- Records with `NULL` values in `is_correct` or `attempts` are filtered out
- The script uses SQLAlchemy to query the PostgreSQL database
- Ensure your database connection is configured in `.env` file