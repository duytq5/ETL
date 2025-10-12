"""Debug script to check field values for sample concepts from each prerequisites file."""

import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from database import SessionLocal
from models import Concept

def main():
    db = SessionLocal()
    try:
        # Sample concept names from each prerequisites file
        samples = {
            'cs': '操作命令',
            'math': '函数的定义域',
            'psy': None  # Will get from psy.json
        }

        # Get a sample from psy.json
        psy_file = Path("../MOOCCubeX/prerequisites/psy.json")
        if psy_file.exists():
            with open(psy_file, 'r', encoding='utf-8') as f:
                first_line = f.readline()
                data = json.loads(first_line)
                samples['psy'] = data['c1']

        print("Checking field values for sample concepts:")
        print("=" * 60)

        field_mapping = {}
        for file_prefix, concept_name in samples.items():
            if concept_name:
                concept = db.query(Concept).filter(Concept.name == concept_name).first()
                if concept:
                    print(f"{file_prefix}.json:")
                    print(f"  Concept name: {concept_name}")
                    print(f"  Concept ID: {concept.id}")
                    print(f"  Field in DB: '{concept.field}'")
                    print()
                    field_mapping[file_prefix] = concept.field
                else:
                    print(f"{file_prefix}.json: Concept '{concept_name}' NOT FOUND")
                    print()

        print("=" * 60)
        print("Suggested FIELD_FILES mapping:")
        print("FIELD_FILES = {")
        for prefix, field_value in field_mapping.items():
            print(f"    '{field_value}': '{prefix}.json',")
        print("}")

    finally:
        db.close()

if __name__ == "__main__":
    main()
