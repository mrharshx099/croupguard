"""CLI script to validate docs/PREVENTIVE_ACTIONS_TO_RESEARCH.csv and merge into rules JSON.

Does not modify docs/RULES_TO_RESEARCH.csv or overwrite parameter ranges.

Usage (from backend/):
    .venv/bin/python scripts/import_actions_csv.py \
        --csv ../docs/PREVENTIVE_ACTIONS_TO_RESEARCH.csv \
        --json app/seed/rules_template.json
"""

import argparse
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.engine.csv_actions import merge_actions_csv_into_json  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate preventive actions CSV and merge into rules JSON."
    )
    parser.add_argument(
        "--csv",
        default=str(BACKEND_DIR.parent / "docs" / "PREVENTIVE_ACTIONS_TO_RESEARCH.csv"),
        help="Path to PREVENTIVE_ACTIONS_TO_RESEARCH.csv",
    )
    parser.add_argument(
        "--json",
        default=str(BACKEND_DIR / "app" / "seed" / "rules_template.json"),
        help="Existing rules JSON file to merge preventiveActions into",
    )
    args = parser.parse_args()

    result = merge_actions_csv_into_json(args.csv, args.json)
    if not result.is_valid:
        print("Preventive actions CSV validation FAILED:", file=sys.stderr)
        for err in result.errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print(
        f"Preventive actions CSV valid. Merged into {args.json} "
        f"({result.total_rows} rows, {result.configured_rows} configured, "
        f"{result.verified_rows} verified)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
