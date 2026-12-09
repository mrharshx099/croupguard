"""Unit tests for the pure Python Risk Fusion Engine.

Note: Any numeric thresholds or pest criteria in this file are ARTIFICIAL TEST
FIXTURES constructed solely to verify engine math, boundary conditions,
missing-data handling, and categorical matching. They are NOT agronomic advice.
"""

import ast
from datetime import date
from pathlib import Path

import pytest

from app.engine.crop_stage import compute_crop_stage, merge_pest_observations
from app.engine.risk_engine import (
    DiseaseRule,
    EngineThresholds,
    FarmReadings,
    ParameterRule,
    RiskFusionEngine,
)
from app.engine.rule_loader import load_rules_from_json


RULES_TEMPLATE_PATH = (
    Path(__file__).resolve().parents[1] / "app" / "seed" / "rules_template.json"
)


def _make_artificial_rule(
    crop: str,
    disease_id: str,
    disease_name: str,
    pest_key: str,
    verified: bool = True,
) -> DiseaseRule:
    """Create an ARTIFICIAL TEST FIXTURE rule (not real agronomy)."""
    return DiseaseRule(
        rule_id=f"{crop}__{disease_id}",
        crop=crop,
        disease_id=disease_id,
        disease_name=disease_name,
        verified=verified,
        source="ARTIFICIAL_TEST_FIXTURE" if verified else "",
        parameters=(
            ParameterRule(
                key="air_temp_c",
                label="Air Temperature",
                param_type="numeric",
                unit="°C",
                min_value=20.0,
                max_value=30.0,
                weight=30.0,
                source="ARTIFICIAL_TEST_FIXTURE",
                verified=verified,
            ),
            ParameterRule(
                key="air_humidity_pct",
                label="Air Relative Humidity",
                param_type="numeric",
                unit="%",
                min_value=70.0,
                max_value=95.0,
                weight=30.0,
                source="ARTIFICIAL_TEST_FIXTURE",
                verified=verified,
            ),
            ParameterRule(
                key="soil_ph",
                label="Soil pH",
                param_type="numeric",
                unit="pH",
                min_value=5.5,
                max_value=7.0,
                weight=20.0,
                source="ARTIFICIAL_TEST_FIXTURE",
                verified=verified,
            ),
            ParameterRule(
                key=pest_key,
                label="Pest Activity",
                param_type="categorical",
                favourable_values=("low", "high"),
                weight=20.0,
                source="ARTIFICIAL_TEST_FIXTURE",
                verified=verified,
            ),
        ),
        preventive_actions=("Artificial test action 1",),
    )


def test_engine_has_no_framework_or_network_imports() -> None:
    forbidden = {"fastapi", "firebase_admin", "pydantic", "httpx", "requests", "urllib"}
    engine_dir = Path(__file__).resolve().parents[1] / "app" / "engine"
    for py_file in engine_dir.glob("*.py"):
        tree = ast.parse(py_file.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert alias.name.split(".")[0] not in forbidden
            elif isinstance(node, ast.ImportFrom) and node.module:
                assert node.module.split(".")[0] not in forbidden


@pytest.mark.parametrize(
    ("matched_w", "unmatched_w", "expected_raw", "expected_level"),
    [
        (0.0, 100.0, 0.0, "low"),
        (39.5, 60.5, 39.5, "low"),
        # 39.999 rounds to 40.00 at 2 decimals, but unrounded score < 40 -> low
        (39.999, 60.001, 39.999, "low"),
        (40.0, 60.0, 40.0, "medium"),
        (69.5, 30.5, 69.5, "medium"),
        # 69.999 rounds to 70.00 at 2 decimals, but unrounded score < 70 -> medium
        (69.999, 30.001, 69.999, "medium"),
        (70.0, 30.0, 70.0, "high"),
        (100.0, 0.0, 100.0, "high"),
    ],
)
def test_score_boundaries_and_unrounded_classification(
    matched_w: float,
    unmatched_w: float,
    expected_raw: float,
    expected_level: str,
) -> None:
    rule = DiseaseRule(
        rule_id="test__boundary",
        crop="cotton",
        disease_id="boundary",
        disease_name="Boundary Fixture",
        verified=False,
        source="",
        parameters=(
            ParameterRule(
                key="p1",
                label="Param 1",
                param_type="numeric",
                min_value=10.0,
                max_value=20.0,
                weight=matched_w if matched_w > 0 else 0.001,
            ),
            ParameterRule(
                key="p2",
                label="Param 2",
                param_type="numeric",
                min_value=10.0,
                max_value=20.0,
                weight=unmatched_w if unmatched_w > 0 else 0.001,
            ),
        ),
    )

    readings = FarmReadings(
        {
            "p1": 15.0 if matched_w > 0 else 99.0,
            "p2": 99.0 if unmatched_w > 0 else 15.0,
        }
    )
    result = RiskFusionEngine().evaluate_disease(rule, readings)

    assert result.level == expected_level
    assert result.raw_score == pytest.approx(expected_raw, abs=1e-3)


def test_configurable_thresholds() -> None:
    engine = RiskFusionEngine(EngineThresholds(medium_min=30.0, high_min=60.0))
    rule = _make_artificial_rule("cotton", "bacterial_blight", "Bacterial Blight", "pest_whitefly")
    # Match air_temp_c (30) + soil_ph (20) = 50 / 100 -> medium under 30/60
    readings = FarmReadings(
        {
            "air_temp_c": 25.0,
            "air_humidity_pct": 40.0,
            "soil_ph": 6.2,
            "pest_whitefly": "none",
        }
    )
    result = engine.evaluate_disease(rule, readings)
    assert result.score == 50.0
    assert result.level == "medium"


def test_missing_data_excluded_and_under_half_returns_insufficient_data() -> None:
    engine = RiskFusionEngine()
    rule = _make_artificial_rule("cotton", "bacterial_blight", "Bacterial Blight", "pest_whitefly")

    # Only soil_ph (20) + pest_whitefly (20) = 40/100 (< 50%) -> insufficient_data
    low_completeness = engine.evaluate_disease(
        rule,
        FarmReadings({"soil_ph": 6.5, "pest_whitefly": "high"}),
    )
    assert low_completeness.level == "insufficient_data"
    assert low_completeness.score is None
    assert low_completeness.data_completeness_pct == 40.0
    assert "Not enough data" in low_completeness.summary_reason
    assert len(low_completeness.missing) == 2
    assert {m.key for m in low_completeness.missing} == {"air_temp_c", "air_humidity_pct"}
    assert all(m.actual_value is None and m.reason for m in low_completeness.missing)

    # Exactly 50% available weight (air_temp_c=30 matched + soil_ph=20 unmatched -> 30/50 = 60.0)
    exact_half = engine.evaluate_disease(
        rule,
        FarmReadings({"air_temp_c": 24.0, "soil_ph": 8.2}),
    )
    assert exact_half.data_completeness_pct == 50.0
    assert exact_half.score == 60.0
    assert exact_half.level == "medium"
    assert [m.key for m in exact_half.matched] == ["air_temp_c"]
    assert [u.key for u in exact_half.unmatched] == ["soil_ph"]
    assert {m.key for m in exact_half.missing} == {"air_humidity_pct", "pest_whitefly"}


def test_empty_and_unconfigured_rules_do_not_count_as_matched_or_unmatched() -> None:
    empty_rule = DiseaseRule(
        rule_id="test__empty",
        crop="cotton",
        disease_id="empty",
        disease_name="Empty Rule",
        verified=False,
        source="",
        parameters=(
            ParameterRule(key="air_temp_c", label="Air Temperature", param_type="numeric", unit="°C"),
            ParameterRule(key="soil_ph", label="Soil pH", param_type="numeric", unit="pH"),
        ),
    )

    res = RiskFusionEngine().evaluate_disease(
        empty_rule,
        FarmReadings({"air_temp_c": 28.0, "soil_ph": 6.4}),
    )
    assert res.total_configured_weight == 0.0
    assert res.available_weight == 0.0
    assert res.score is None
    assert res.level == "insufficient_data"
    assert res.verified_rule is False
    assert len(res.matched) == 0
    assert len(res.unmatched) == 0
    assert len(res.missing) == 0
    assert len(res.not_configured) == 2
    assert all(item.status == "not_configured" for item in res.not_configured)


CONFIGURED_EIGHT_RULE_IDS = [
    "cotton__bacterial_blight",
    "cotton__alternaria_leaf_spot",
    "onion__purple_blotch",
    "onion__stemphylium_blight",
    "turmeric__leaf_blotch",
    "groundnut__early_leaf_spot",
    "groundnut__late_leaf_spot",
    "groundnut__rust",
]

UNCONFIGURED_RULE_IDS = [
    "turmeric__rhizome_rot",
]


@pytest.mark.parametrize("rule_id", UNCONFIGURED_RULE_IDS)
def test_unconfigured_turmeric_rhizome_rot_stays_not_configured(rule_id: str) -> None:
    rules = {r.rule_id: r for r in load_rules_from_json(RULES_TEMPLATE_PATH)}
    assert len(rules) == 9
    rule = rules[rule_id]
    assert rule.verified is False
    assert rule.source == ""
    assert len(rule.preventive_actions) == 4

    result = RiskFusionEngine().evaluate_disease(
        rule,
        FarmReadings({"air_temp_c": 26.0, "air_humidity_pct": 85.0}),
    )
    assert result.level == "insufficient_data"
    assert result.score is None
    assert result.matched == ()
    assert result.unmatched == ()
    assert len(result.not_configured) == len(rule.parameters)


@pytest.mark.parametrize("rule_id", CONFIGURED_EIGHT_RULE_IDS)
@pytest.mark.parametrize("target_level", ["low", "medium", "high"])
def test_eight_configured_diseases_reach_low_medium_high_with_35_65_weights(
    rule_id: str,
    target_level: str,
) -> None:
    rules = {r.rule_id: r for r in load_rules_from_json(RULES_TEMPLATE_PATH)}
    rule = rules[rule_id]
    assert rule.verified is False
    assert rule.source != ""
    expected_action_counts = {
        "cotton__bacterial_blight": 4,
        "cotton__alternaria_leaf_spot": 3,
        "onion__purple_blotch": 5,
        "onion__stemphylium_blight": 5,
        "turmeric__leaf_blotch": 3,
        "groundnut__early_leaf_spot": 2,
        "groundnut__late_leaf_spot": 1,
        "groundnut__rust": 2,
    }
    assert len(rule.preventive_actions) == expected_action_counts[rule_id]

    configured = {p.key: p for p in rule.parameters if p.is_configured()}
    assert set(configured.keys()) == {"air_temp_c", "air_humidity_pct"}
    assert configured["air_temp_c"].weight == 35.0
    assert configured["air_humidity_pct"].weight == 65.0

    temp_p = configured["air_temp_c"]
    hum_p = configured["air_humidity_pct"]
    assert temp_p.min_value is not None and temp_p.max_value is not None
    assert hum_p.min_value is not None and hum_p.max_value is not None

    temp_in = (temp_p.min_value + temp_p.max_value) / 2.0
    temp_out = temp_p.max_value + 15.0
    hum_in = (hum_p.min_value + hum_p.max_value) / 2.0
    hum_out = 40.0

    if target_level == "low":
        # Only air_temp_c (weight 35) matches -> 35.0 (Low)
        values = {"air_temp_c": temp_in, "air_humidity_pct": hum_out}
    elif target_level == "medium":
        # Only air_humidity_pct (weight 65) matches -> 65.0 (Medium)
        values = {"air_temp_c": temp_out, "air_humidity_pct": hum_in}
    else:
        values = {"air_temp_c": temp_in, "air_humidity_pct": hum_in}

    result = RiskFusionEngine().evaluate_disease(rule, FarmReadings(values))
    assert result.verified_rule is False
    assert result.level == target_level
    assert result.score is not None
    assert len(result.not_configured) == len(rule.parameters) - 2
    if target_level == "low":
        assert result.score < 40.0
    elif target_level == "medium":
        assert 40.0 <= result.score < 70.0
    else:
        assert result.score >= 70.0


def test_partially_configured_rule_separates_not_configured_parameters() -> None:
    rule = DiseaseRule(
        rule_id="onion__purple_blotch",
        crop="onion",
        disease_id="purple_blotch",
        disease_name="Purple Blotch",
        verified=False,
        source="",
        parameters=(
            ParameterRule(
                key="air_temp_c",
                label="Air Temperature",
                param_type="numeric",
                unit="°C",
                min_value=20.0,
                max_value=30.0,
                weight=60.0,
            ),
            ParameterRule(
                key="pest_thrips",
                label="Thrips Activity",
                param_type="categorical",
                favourable_values=("low", "high"),
                weight=40.0,
            ),
            # Unconfigured parameter: has no range and no weight
            ParameterRule(
                key="soil_n",
                label="Soil Nitrogen (N)",
                param_type="numeric",
                unit="kg/ha",
                min_value=None,
                max_value=None,
                weight=None,
            ),
        ),
    )

    result = RiskFusionEngine().evaluate_disease(
        rule,
        FarmReadings({"air_temp_c": 26.0, "pest_thrips": "NONE", "soil_n": 120.0}),
    )
    assert result.total_configured_weight == 100.0
    assert result.score == 60.0
    assert result.level == "medium"
    assert [m.key for m in result.matched] == ["air_temp_c"]
    assert [u.key for u in result.unmatched] == ["pest_thrips"]
    assert [nc.key for nc in result.not_configured] == ["soil_n"]
    assert result.not_configured[0].actual_value == 120.0


def test_all_four_crops_with_categorical_pests_and_explanations() -> None:
    fixtures = [
        _make_artificial_rule("cotton", "bacterial_blight", "Bacterial Blight", "pest_whitefly"),
        _make_artificial_rule("cotton", "alternaria_leaf_spot", "Alternaria Leaf Spot", "pest_thrips"),
        _make_artificial_rule("onion", "purple_blotch", "Purple Blotch", "pest_thrips"),
        _make_artificial_rule("onion", "stemphylium_blight", "Stemphylium Blight", "pest_caterpillar"),
        _make_artificial_rule("turmeric", "leaf_blotch", "Leaf Blotch", "pest_thrips"),
        _make_artificial_rule("turmeric", "rhizome_rot", "Rhizome Rot", "pest_rhizome_fly"),
        _make_artificial_rule("groundnut", "early_leaf_spot", "Early Leaf Spot (Tikka)", "pest_aphid"),
        _make_artificial_rule("groundnut", "late_leaf_spot", "Late Leaf Spot (Tikka)", "pest_thrips"),
        _make_artificial_rule("groundnut", "rust", "Rust", "pest_leaf_miner"),
    ]

    merged_pests = merge_pest_observations(
        farmer_reports={
            "pest_whitefly": "high",
            "pest_thrips": "LOW",
            "pest_caterpillar": "none",
            "pest_rhizome_fly": "high",
            "pest_aphid": "low",
            "pest_leaf_miner": "none",
        },
        seasonal_defaults={"pest_whitefly": "none", "pest_bollworm": "low"},
    )
    assert merged_pests["pest_whitefly"] == "high"
    assert merged_pests["pest_bollworm"] == "low"

    readings = FarmReadings(
        {
            "air_temp_c": 26.0,
            "air_humidity_pct": 85.0,
            "soil_ph": 6.4,
            **merged_pests,
        }
    )

    results = RiskFusionEngine().evaluate_crop(fixtures, readings)
    assert len(results) == 9
    by_id = {r.rule_id: r for r in results}

    assert by_id["cotton__bacterial_blight"].score == 100.0
    assert by_id["cotton__bacterial_blight"].level == "high"
    assert by_id["onion__stemphylium_blight"].score == 80.0
    assert by_id["groundnut__rust"].score == 80.0
    for res in results:
        assert res.verified_rule is True
        for item in (*res.matched, *res.unmatched, *res.missing):
            assert item.reason
            if item.status != "missing":
                assert item.actual_value is not None


def test_crop_stage_computation() -> None:
    ref = date(2026, 8, 1)
    assert compute_crop_stage(date(2026, 8, 5), ref) == "pre_sowing"
    assert compute_crop_stage(date(2026, 7, 20), ref) == "establishment"
    assert compute_crop_stage(date(2026, 6, 20), ref) == "vegetative"
    assert compute_crop_stage(date(2026, 5, 1), ref) == "reproductive"
    assert compute_crop_stage(date(2026, 3, 1), ref) == "maturity"
    assert compute_crop_stage(None, ref) is None


def test_missing_weather_parameters_excluded_and_soil_temperature_ignored() -> None:
    # Weather parameters (temp, humidity, rain) absent -> marked missing, never safe.
    rule = DiseaseRule(
        rule_id="cotton__alternaria_leaf_spot",
        crop="cotton",
        disease_id="alternaria_leaf_spot",
        disease_name="Alternaria Leaf Spot",
        verified=False,
        source="",
        parameters=(
            ParameterRule(
                key="air_temp_c",
                label="Air Temperature",
                param_type="numeric",
                unit="°C",
                min_value=24.0,
                max_value=32.0,
                weight=35.0,
            ),
            ParameterRule(
                key="air_humidity_pct",
                label="Air Relative Humidity",
                param_type="numeric",
                unit="%",
                min_value=75.0,
                max_value=95.0,
                weight=35.0,
            ),
            ParameterRule(
                key="soil_moisture_pct",
                label="Soil Moisture",
                param_type="numeric",
                unit="%",
                min_value=50.0,
                max_value=80.0,
                weight=30.0,
            ),
        ),
    )

    result = RiskFusionEngine().evaluate_disease(
        rule,
        FarmReadings({"soil_moisture_pct": 62.0}),
    )
    assert result.level == "insufficient_data"
    assert result.score is None
    assert {m.key for m in result.missing} == {"air_temp_c", "air_humidity_pct"}
    assert [m.key for m in result.matched] == ["soil_moisture_pct"]


def test_soil_ph_does_not_repeat_unit_in_reason() -> None:
    rule = DiseaseRule(
        rule_id="cotton__ph_test",
        crop="cotton",
        disease_id="bacterial_blight",
        disease_name="Bacterial Blight",
        verified=False,
        source="",
        parameters=(
            ParameterRule(
                key="soil_ph",
                label="Soil pH",
                param_type="numeric",
                unit="pH",
                min_value=5.8,
                max_value=7.4,
                weight=100.0,
            ),
        ),
    )
    res = RiskFusionEngine().evaluate_disease(rule, FarmReadings({"soil_ph": 6.8}))
    assert "6.8 pH" not in res.matched[0].reason
    assert "7.4 pH" not in res.matched[0].reason
    assert "Soil pH is 6.8, within favourable range (5.8 to 7.4)." == res.matched[0].reason
