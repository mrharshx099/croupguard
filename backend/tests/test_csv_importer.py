"""Unit tests for docs/RULES_TO_RESEARCH.csv validation and JSON import."""

import csv
from pathlib import Path

from app.engine.csv_rules import (
    import_csv_to_json,
    validate_and_build_rules_from_csv,
    validate_rule_document,
)
from app.engine.risk_engine import FarmReadings, RiskFusionEngine
from app.engine.rule_loader import load_rules_from_json


REPO_CSV_PATH = (
    Path(__file__).resolve().parents[2] / "docs" / "RULES_TO_RESEARCH.csv"
)


def _write_csv(path: Path, rows: list[dict[str, str]]) -> Path:
    fieldnames = [
        "crop",
        "disease_id",
        "disease_name_en",
        "disease_name_mr",
        "disease_name_hi",
        "parameter_key",
        "parameter_label_en",
        "parameter_type",
        "unit",
        "min",
        "max",
        "favourable_values",
        "weight",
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


def test_repo_research_csv_has_9_diseases_with_8_configured_and_rhizome_rot_unconfigured() -> None:
    result = validate_and_build_rules_from_csv(REPO_CSV_PATH)
    assert result.is_valid, f"Unexpected errors: {result.errors}"
    assert result.total_rows == 135
    assert result.configured_rows == 16
    assert result.verified_rows == 0
    assert len(result.rules_payload["rules"]) == 9
    by_id = {r["ruleId"]: r for r in result.rules_payload["rules"]}
    assert {r["diseaseId"] for r in by_id.values() if r["crop"] == "groundnut"} == {
        "early_leaf_spot",
        "late_leaf_spot",
        "rust",
    }
    rhizome = by_id["turmeric__rhizome_rot"]
    assert all(p["weight"] is None for p in rhizome["parameters"])


def test_import_valid_filled_csv_roundtrip(tmp_path: Path) -> None:
    csv_file = _write_csv(
        tmp_path / "filled.csv",
        [
            {
                "crop": "cotton",
                "disease_id": "bacterial_blight",
                "disease_name_en": "Bacterial Blight",
                "parameter_key": "air_temp_c",
                "parameter_label_en": "Air Temperature",
                "parameter_type": "numeric",
                "unit": "°C",
                "min": "25",
                "max": "32",
                "weight": "50",
                "source": "ARTIFICIAL_FIXTURE_PAPER_2026",
                "verified": "true",
            },
            {
                "crop": "cotton",
                "disease_id": "bacterial_blight",
                "disease_name_en": "Bacterial Blight",
                "parameter_key": "pest_whitefly",
                "parameter_label_en": "Whitefly Activity",
                "parameter_type": "categorical",
                "favourable_values": "low|high",
                "weight": "50",
                "source": "ARTIFICIAL_FIXTURE_PAPER_2026",
                "verified": "true",
            },
        ],
    )
    out_json = tmp_path / "rules.json"
    result = import_csv_to_json(csv_file, out_json)
    assert result.is_valid
    assert result.configured_rows == 2
    assert result.verified_rows == 2
    assert out_json.is_file()

    rules = load_rules_from_json(out_json)
    assert len(rules) == 1
    assert rules[0].verified is True

    assessment = RiskFusionEngine().evaluate_disease(
        rules[0],
        FarmReadings({"air_temp_c": 29.0, "pest_whitefly": "high"}),
    )
    assert assessment.score == 100.0
    assert assessment.level == "high"


def test_csv_validation_rejects_bad_rows(tmp_path: Path) -> None:
    bad_csv = _write_csv(
        tmp_path / "bad.csv",
        [
            # min > max
            {
                "crop": "onion",
                "disease_id": "purple_blotch",
                "disease_name_en": "Purple Blotch",
                "parameter_key": "air_temp_c",
                "parameter_label_en": "Air Temperature",
                "parameter_type": "numeric",
                "min": "35",
                "max": "20",
                "weight": "40",
            },
            # verified=true with empty source
            {
                "crop": "onion",
                "disease_id": "purple_blotch",
                "disease_name_en": "Purple Blotch",
                "parameter_key": "air_humidity_pct",
                "parameter_label_en": "Humidity",
                "parameter_type": "numeric",
                "min": "70",
                "max": "95",
                "weight": "30",
                "verified": "true",
                "source": "",
            },
            # invalid pest categorical value
            {
                "crop": "onion",
                "disease_id": "purple_blotch",
                "disease_name_en": "Purple Blotch",
                "parameter_key": "pest_thrips",
                "parameter_label_en": "Thrips",
                "parameter_type": "categorical",
                "favourable_values": "extreme",
                "weight": "20",
            },
        ],
    )
    result = validate_and_build_rules_from_csv(bad_csv)
    assert not result.is_valid
    joined = "\n".join(result.errors)
    assert "cannot exceed max" in joined
    assert "non-empty 'source'" in joined
    assert "invalid pest levels" in joined


def test_csv_and_seed_reject_stray_partial_rain_and_invalid_unit_bounds(tmp_path: Path) -> None:
    bad_csv = _write_csv(
        tmp_path / "bad_bounds.csv",
        [
            {
                "crop": "onion",
                "disease_id": "purple_blotch",
                "disease_name_en": "Purple Blotch",
                "parameter_key": "rain_24h_mm",
                "parameter_label_en": "24h Rainfall",
                "parameter_type": "numeric",
                "unit": "mm",
                "min": "80",
                "max": "90",
                "weight": "",
            },
            {
                "crop": "onion",
                "disease_id": "purple_blotch",
                "disease_name_en": "Purple Blotch",
                "parameter_key": "air_humidity_pct",
                "parameter_label_en": "Humidity",
                "parameter_type": "numeric",
                "unit": "%",
                "min": "80",
                "max": "120",
                "weight": "50",
            },
        ],
    )
    res = validate_and_build_rules_from_csv(bad_csv)
    assert not res.is_valid
    joined = "\n".join(res.errors)
    assert "partial configuration for 'rain_24h_mm'" in joined
    assert "must be between 0 and 100" in joined

    errs = validate_rule_document(
        {
            "ruleId": "onion__purple_blotch",
            "parameters": [
                {"key": "rain_24h_mm", "type": "numeric", "unit": "mm", "min": 80, "max": 90, "weight": None}
            ],
        }
    )
    assert errs and "partial configuration" in errs[0]
