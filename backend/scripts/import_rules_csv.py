"""CLI script to validate docs/RULES_TO_RESEARCH.csv and import into JSON rules.

Usage (from backend/):
    .venv/bin/python scripts/import_rules_csv.py \
        --csv ../docs/RULES_TO_RESEARCH.csv \
        --out app/seed/rules_template.json
"""

import argparse
import sys
from pathlib import Path

# Allow running directly as a script from backend/ or repo root
BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.engine.csv_rules import import_csv_to_json  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate CropGuard research CSV and export disease rules JSON."
    )
    parser.add_argument(
        "--csv",
        default=str(BACKEND_DIR.parent / "docs" / "RULES_TO_RESEARCH.csv"),
        help="Path to RULES_TO_RESEARCH.csv",
    )
    parser.add_argument(
        "--out",
        default=str(BACKEND_DIR / "app" / "seed" / "rules_template.json"),
        help="Output JSON rules path",
    )
    args = parser.parse_args()

    result = import_csv_to_json(args.csv, args.out)
    if not result.is_valid:
        print("CSV validation FAILED:", file=sys.stderr)
        for err in result.errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print(
        f"CSV valid. Exported {len(result.rules_payload['rules'])} diseases "
        f"({result.total_rows} rows, {result.configured_rows} configured, "
        f"{result.verified_rows} verified) -> {args.out}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
