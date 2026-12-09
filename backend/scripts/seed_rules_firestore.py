"""Seed disease_rules collection in Firestore (or Emulator) from rules JSON.

Usage (from backend/):
    FIRESTORE_EMULATOR_HOST=127.0.0.1:8080 .venv/bin/python scripts/seed_rules_firestore.py
"""

import argparse
import json
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.db.firestore_repo import FirestoreRepository  # noqa: E402
from app.engine.csv_rules import validate_rule_document  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Seed disease_rules into Firestore.")
    parser.add_argument(
        "--json",
        default=str(BACKEND_DIR / "app" / "seed" / "rules_template.json"),
        help="Path to rules JSON file",
    )
    args = parser.parse_args()

    data = json.loads(Path(args.json).read_text(encoding="utf-8"))
    rules = data.get("rules", [])
    for rule in rules:
        errs = validate_rule_document(rule)
        if errs:
            raise ValueError("Invalid seed rule(s): " + "; ".join(errs))

    repo = FirestoreRepository()

    for rule in rules:
        repo.upsert_rule(rule["ruleId"], rule)

    print(f"Seeded {len(rules)} disease rules into Firestore.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
