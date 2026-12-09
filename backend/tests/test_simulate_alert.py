"""Tests for the offline Onion Purple Blotch alert proof script."""

import json
from pathlib import Path

from scripts.simulate_alert import (
    build_temporary_verified_purple_blotch_rule,
    run_simulated_alert_proof,
)


def test_simulate_alert_script_proves_verified_high_risk_push_and_cooldown() -> None:
    seed_path = (
        Path(__file__).resolve().parents[1] / "app" / "seed" / "rules_template.json"
    )
    before_raw = seed_path.read_text(encoding="utf-8")

    output = run_simulated_alert_proof()
    assert output["ruleId"] == "onion__purple_blotch"
    assert output["score"] == 100.0
    assert output["level"] == "high"
    matched_keys = {p["key"] for p in output["contributingParameters"]["matched"]}
    assert matched_keys == {"air_temp_c", "air_humidity_pct"}
    assert output["contributingParameters"]["unmatched"] == []
    assert output["contributingParameters"]["missing"] == []
    assert output["alertWouldBeCreated"] is True
    assert output["alertsTriggered"] == 1
    assert output["fcmPushWouldBeSent"] is True
    assert output["fcmPushCount"] == 1
    assert output["secondCheckWithin24hAlertsTriggered"] == 0

    # Confirm rules_template.json on disk stays untouched and verified=false
    after_raw = seed_path.read_text(encoding="utf-8")
    assert after_raw == before_raw
    pb_on_disk = next(
        r for r in json.loads(after_raw)["rules"] if r["ruleId"] == "onion__purple_blotch"
    )
    assert pb_on_disk["verified"] is False
    temp_rule = build_temporary_verified_purple_blotch_rule(seed_path)
    assert temp_rule["verified"] is True
