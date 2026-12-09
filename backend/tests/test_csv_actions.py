"""Unit tests for PREVENTIVE_ACTIONS_TO_RESEARCH.csv validation and non-destructive merge."""

import csv
import json
from pathlib import Path

from app.engine.csv_actions import merge_actions_csv_into_json, validate_actions_csv
from app.engine.csv_rules import import_csv_to_json


REPO_ACTIONS_CSV = (
    Path(__file__).resolve().parents[2] / "docs" / "PREVENTIVE_ACTIONS_TO_RESEARCH.csv"
)
REPO_RULES_CSV = (
    Path(__file__).resolve().parents[2] / "docs" / "RULES_TO_RESEARCH.csv"
)


def _write_actions_csv(path: Path, rows: list[dict[str, str]]) -> Path:
    fieldnames = [
        "crop",
        "disease_id",
        "disease_name_en",
        "action_order",
        "action_en",
        "action_mr",
        "action_hi",
        "source",
        "verified",
        "notes",
    ]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            full = {k: "" for k in fieldnames}
            full.update(row)
            writer.writerow(full)
    return path


def test_repo_actions_csv_has_9_diseases_with_cited_unverified_actions() -> None:
    res = validate_actions_csv(REPO_ACTIONS_CSV)
    assert res.is_valid, f"Unexpected errors: {res.errors}"
    assert res.total_rows == 29
    assert res.configured_rows == 29
    assert res.verified_rows == 0
    assert len(res.actions_by_rule_id) == 9
    expected_counts = {
        "cotton__bacterial_blight": 4,
        "cotton__alternaria_leaf_spot": 3,
        "onion__purple_blotch": 5,
        "onion__stemphylium_blight": 5,
        "turmeric__leaf_blotch": 3,
        "turmeric__rhizome_rot": 4,
        "groundnut__early_leaf_spot": 2,
        "groundnut__late_leaf_spot": 1,
        "groundnut__rust": 2,
    }
    for rid, expected in expected_counts.items():
        items = res.actions_by_rule_id[rid]
        assert len(items) == expected
        assert all(item["verified"] is False for item in items)
        assert all(bool(item["source"]) for item in items)


def test_merge_actions_does_not_overwrite_existing_parameters(tmp_path: Path) -> None:
    # Start with a rules JSON containing configured parameter values
    rules_json = tmp_path / "rules.json"
    rules_csv = tmp_path / "rules.csv"
    rules_csv.write_text(REPO_RULES_CSV.read_text(encoding="utf-8"), encoding="utf-8")

    # Inject one artificial parameter value into empty cotton row copy
    with REPO_RULES_CSV.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        fnames = reader.fieldnames or []
        rule_rows = list(reader)
    for row in rule_rows:
        if (
            row["crop"] == "cotton"
            and row["disease_id"] == "bacterial_blight"
            and row["parameter_key"] == "air_temp_c"
        ):
            row["min"] = "25"
            row["max"] = "32"
            row["weight"] = "40"
            row["source"] = "TEST_SOURCE"
            row["verified"] = "true"
    with rules_csv.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fnames)
        writer.writeheader()
        writer.writerows(rule_rows)
    assert import_csv_to_json(rules_csv, rules_json).is_valid

    actions_csv = _write_actions_csv(
        tmp_path / "actions.csv",
        [
            {
                "crop": "cotton",
                "disease_id": "bacterial_blight",
                "disease_name_en": "Bacterial Blight",
                "action_order": "1",
                "action_en": "Test English advice",
                "action_mr": "चाचणी मराठी सल्ला",
                "action_hi": "परीक्षण हिंदी सलाह",
                "source": "TEST_ADVISORY_2026",
                "verified": "true",
            }
        ],
    )

    merge_res = merge_actions_csv_into_json(actions_csv, rules_json)
    assert merge_res.is_valid
    assert merge_res.configured_rows == 1
    assert merge_res.verified_rows == 1

    data = json.loads(rules_json.read_text(encoding="utf-8"))
    cotton_blight = next(r for r in data["rules"] if r["ruleId"] == "cotton__bacterial_blight")
    temp_param = next(p for p in cotton_blight["parameters"] if p["key"] == "air_temp_c")
    assert temp_param["min"] == 25.0
    assert temp_param["max"] == 32.0
    assert temp_param["weight"] == 40.0
    assert len(cotton_blight["preventiveActions"]) == 1
    assert cotton_blight["preventiveActions"][0]["mr"] == "चाचणी मराठी सल्ला"

    # Re-importing rules_csv must preserve preventiveActions too
    assert import_csv_to_json(rules_csv, rules_json).is_valid
    data_after = json.loads(rules_json.read_text(encoding="utf-8"))
    cotton_blight_after = next(
        r for r in data_after["rules"] if r["ruleId"] == "cotton__bacterial_blight"
    )
    assert len(cotton_blight_after["preventiveActions"]) == 1


def test_actions_csv_rejects_missing_translations_or_source_when_verified(
    tmp_path: Path,
) -> None:
    bad = _write_actions_csv(
        tmp_path / "bad_actions.csv",
        [
            {
                "crop": "onion",
                "disease_id": "purple_blotch",
                "disease_name_en": "Purple Blotch",
                "action_order": "1",
                "action_en": "Only English text",
                "action_mr": "",
                "action_hi": "",
                "source": "",
                "verified": "true",
            }
        ],
    )
    res = validate_actions_csv(bad)
    assert not res.is_valid
    joined = "\n".join(res.errors)
    assert "all three languages" in joined
    assert "non-empty 'source'" in joined
