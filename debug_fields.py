"""Debug script to check actual field values in concepts table."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from database import SessionLocal
from models import Concept

def main():
    db = SessionLocal()
    try:
        # Get all distinct field values
        print("Querying distinct field values in concepts table...")
        fields = db.query(Concept.field).distinct().all()

        print(f"\nFound {len(fields)} distinct field values:")
        for field_tuple in fields:
            field_value = field_tuple[0]
            count = db.query(Concept).filter(Concept.field == field_value).count()
            print(f"  - '{field_value}': {count} concepts")

        # Also check for the specific concepts mentioned by user
        print("\n\nChecking specific concepts mentioned by user:")
        test_names = ['操作命令', '重新启动']
        for name in test_names:
            concept = db.query(Concept).filter(Concept.name == name).first()
            if concept:
                print(f"  - '{name}': ID={concept.id}, field='{concept.field}'")
            else:
                print(f"  - '{name}': NOT FOUND")

    finally:
        db.close()

if __name__ == "__main__":
    main()