"""Safely list or delete explicitly named test farms from Firestore.

Dry-run by default: nothing is deleted unless ``--confirm-delete`` is passed.
Only farms whose exact ``name`` or ``farmId`` matches the supplied arguments
are removed (along with their ``readings``, ``assessments``, ``alerts``, and
``leaf_images`` subcollections).

Usage (from backend/):
    .venv/bin/python scripts/delete_farms.py --list
    .venv/bin/python scripts/delete_farms.py --name eefr --name hddbhd
    .venv/bin/python scripts/delete_farms.py --name eefr --name hddbhd --confirm-delete
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys
from typing import Any, Iterable, Optional

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

SUBCOLLECTIONS = ("readings", "assessments", "alerts", "leaf_images")


def summarize_farms(db: Any) -> list[dict[str, Any]]:
    """Return non-secret summaries and subcollection counts for all farms."""
    summaries: list[dict[str, Any]] = []
    for doc in db.collection("farms").stream():
        data = doc.to_dict() or {}
        subcounts = {
            sub: sum(1 for _ in doc.reference.collection(sub).stream())
            for sub in SUBCOLLECTIONS
        }
        summaries.append(
            {
                "farmId": doc.id,
                "name": data.get("name", ""),
                "crop": data.get("crop", ""),
                "district": data.get("district", ""),
                "sowingDate": data.get("sowingDate", ""),
                "pairedDeviceId": data.get("pairedDeviceId"),
                "subcollections": subcounts,
            }
        )
    return sorted(summaries, key=lambda item: (item["name"], item["farmId"]))


def delete_named_farms(
    db: Any,
    *,
    names: Iterable[str] = (),
    farm_ids: Iterable[str] = (),
    confirm_delete: bool = False,
) -> dict[str, Any]:
    """Delete only farms matching exact ``names`` or ``farm_ids``.

    When ``confirm_delete`` is False, performs a strict dry-run and writes nothing.
    """
    target_names = {n for n in names if isinstance(n, str) and n != ""}
    target_ids = {fid.strip() for fid in farm_ids if isinstance(fid, str) and fid.strip()}
    if not target_names and not target_ids:
        raise ValueError("Specify at least one exact --name or --farm-id to target.")

    matched: list[dict[str, Any]] = []
    skipped: list[dict[str, Any]] = []
    deleted_subdocs = 0

    for doc in db.collection("farms").stream():
        data = doc.to_dict() or {}
        farm_name = data.get("name", "")
        is_match = (doc.id in target_ids) or (farm_name in target_names)
        entry = {
            "farmId": doc.id,
            "name": farm_name,
            "crop": data.get("crop", ""),
            "district": data.get("district", ""),
        }
        if not is_match:
            skipped.append(entry)
            continue

        subcounts = {}
        for sub in SUBCOLLECTIONS:
            subdocs = list(doc.reference.collection(sub).stream())
            subcounts[sub] = len(subdocs)
            if confirm_delete:
                for subdoc in subdocs:
                    subdoc.reference.delete()
                    deleted_subdocs += 1

        paired_device_id = data.get("pairedDeviceId")
        if confirm_delete:
            if paired_device_id:
                dev_ref = db.collection("devices").document(str(paired_device_id))
                if dev_ref.get().exists:
                    dev_ref.update({"farmId": None})
            doc.reference.delete()

        matched.append({**entry, "subcollections": subcounts})

    return {
        "dryRun": not confirm_delete,
        "matchedCount": len(matched),
        "skippedCount": len(skipped),
        "deletedSubcollectionDocs": deleted_subdocs if confirm_delete else 0,
        "matched": sorted(matched, key=lambda item: (item["name"], item["farmId"])),
        "skipped": sorted(skipped, key=lambda item: (item["name"], item["farmId"])),
    }


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="List or safely delete explicitly named farms from Firestore."
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List all farms and exit without deleting anything.",
    )
    parser.add_argument(
        "--name",
        action="append",
        default=[],
        help="Exact farm name to delete (repeatable).",
    )
    parser.add_argument(
        "--farm-id",
        action="append",
        default=[],
        help="Exact farm document ID to delete (repeatable).",
    )
    parser.add_argument(
        "--confirm-delete",
        action="store_true",
        help="Actually delete matched farms and their subcollections (otherwise dry-run).",
    )
    args = parser.parse_args(argv)

    from app.db.firebase_app import get_firestore_client

    db = get_firestore_client()

    if args.list:
        farms = summarize_farms(db)
        print(f"Total farms: {len(farms)}")
        for farm in farms:
            print(
                f"  - farmId={farm['farmId']} | name={farm['name']!r} | "
                f"crop={farm['crop']} | district={farm['district']} | "
                f"sowingDate={farm['sowingDate']} | subcollections={farm['subcollections']}"
            )
        return 0

    try:
        report = delete_named_farms(
            db,
            names=args.name,
            farm_ids=args.farm_id,
            confirm_delete=args.confirm_delete,
        )
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    mode = "DRY RUN (nothing deleted)" if report["dryRun"] else "DELETED"
    print(
        f"[{mode}] matched={report['matchedCount']} | skipped={report['skippedCount']} | "
        f"deletedSubcollectionDocs={report['deletedSubcollectionDocs']}"
    )
    for farm in report["matched"]:
        print(
            f"  MATCH: farmId={farm['farmId']} name={farm['name']!r} "
            f"({farm['crop']}, {farm['district']}) subcollections={farm['subcollections']}"
        )
    for farm in report["skipped"]:
        print(f"  KEEP : farmId={farm['farmId']} name={farm['name']!r}")

    if report["dryRun"] and report["matchedCount"] > 0:
        print("Re-run with --confirm-delete to perform deletion.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
