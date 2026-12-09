"""Proof script: simulates an Onion Purple Blotch forecast (28°C, 88% RH)
using a temporary in-memory verified rule without touching Firestore or real farm data.

Usage (from backend/):
    .venv/bin/python scripts/simulate_alert.py
"""

from __future__ import annotations

import copy
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sys
from typing import Any, Optional

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.db.firestore_repo import DatabaseRepository  # noqa: E402
from app.services.assessment_service import evaluate_and_save_farm_assessment  # noqa: E402
from app.services.fcm_service import NotificationSenderInterface  # noqa: E402


class _InMemoryProofRepo(DatabaseRepository):
    """Self-contained in-memory repository so zero Firestore reads/writes occur."""

    def __init__(self, temp_rule: dict[str, Any]) -> None:
        now = datetime.now(timezone.utc)
        self.user = {
            "uid": "sim-farmer",
            "fcmTokens": ["simulated-device-fcm-token-1"],
        }
        self.farm = {
            "farmId": "sim-onion-farm",
            "ownerUid": "sim-farmer",
            "name": "Pune Simulated Onion Plot",
            "crop": "onion",
            "district": "Pune",
            "latitude": 18.52,
            "longitude": 73.86,
            "sowingDate": (now.date() - timedelta(days=40)).isoformat(),
            "soilNpk": {},
            "pairedDeviceId": None,
            "lastAlertSentAtByDisease": {},
            "active": True,
        }
        self.rule = temp_rule
        self.weather_cache = {
            "18.52_73.86": {
                "lat": 18.52,
                "lon": 73.86,
                "current": {
                    "tempC": 28.0,
                    "humidityPct": 88.0,
                    "rain24hMm": None,
                    "description": "simulated humid overcast",
                },
                "forecastSummary": {
                    "minTempC": 24.0,
                    "maxTempC": 29.0,
                    "maxHumidityPct": 88.0,
                    "rainMm": 0.0,
                },
                "fetchedAt": now,
                "expiresAt": now + timedelta(minutes=30),
            }
        }
        self.alerts: list[dict[str, Any]] = []
        self.assessments: list[dict[str, Any]] = []

    def upsert_user(
        self,
        uid: str,
        email: Optional[str] = None,
        display_name: Optional[str] = None,
        photo_url: Optional[str] = None,
        language: str = "en",
        fcm_token: Optional[str] = None,
    ) -> dict[str, Any]:
        return self.user

    def get_user(self, uid: str) -> Optional[dict[str, Any]]:
        return self.user if uid == self.user["uid"] else None

    def create_farm(self, owner_uid: str, data: dict[str, Any]) -> dict[str, Any]:
        return self.farm

    def get_farm(self, farm_id: str) -> Optional[dict[str, Any]]:
        return self.farm if farm_id == self.farm["farmId"] else None

    def list_farms_for_owner(self, owner_uid: str) -> list[dict[str, Any]]:
        return [self.farm] if owner_uid == self.user["uid"] else []

    def list_all_farms(self) -> list[dict[str, Any]]:
        return [self.farm]

    def update_farm(self, farm_id: str, updates: dict[str, Any]) -> dict[str, Any]:
        self.farm.update(updates)
        return self.farm

    def get_device(self, device_id: str) -> Optional[dict[str, Any]]:
        return None

    def list_devices(self) -> list[dict[str, Any]]:
        return []

    def create_device(self, device_id: str, api_key_hash: str) -> dict[str, Any]:
        return {}

    def pair_device(self, device_id: str, farm_id: str, owner_uid: str) -> None:
        return None

    def revoke_device(self, device_id: str) -> bool:
        return False

    def update_device_seen(
        self, device_id: str, recorded_at: datetime, ntp_synced: bool = True
    ) -> None:
        return None

    def add_reading(self, farm_id: str, reading: dict[str, Any]) -> dict[str, Any]:
        return reading

    def get_latest_reading(self, farm_id: str) -> Optional[dict[str, Any]]:
        return None

    def list_recent_readings(
        self, farm_id: str, limit: int = 25
    ) -> list[dict[str, Any]]:
        return []

    def save_assessment(self, farm_id: str, assessment: dict[str, Any]) -> dict[str, Any]:
        saved = {"assessmentId": f"sim-assess-{len(self.assessments) + 1}", **assessment}
        self.assessments.append(saved)
        return saved

    def list_assessments(
        self, farm_id: str, limit: int = 20
    ) -> list[dict[str, Any]]:
        return self.assessments[:limit]

    def create_alert(self, farm_id: str, alert: dict[str, Any]) -> dict[str, Any]:
        now = datetime.now(timezone.utc)
        doc = {"alertId": f"sim-alert-{len(self.alerts) + 1}", "sentAt": now, **alert}
        self.alerts.append(doc)
        self.farm["lastAlertSentAtByDisease"][alert["diseaseId"]] = now
        return doc

    def list_alerts(self, farm_id: str) -> list[dict[str, Any]]:
        return list(self.alerts)

    def mark_alert_read(self, farm_id: str, alert_id: str) -> Optional[dict[str, Any]]:
        return None

    def save_leaf_image_meta(self, farm_id: str, image_id: str, meta: dict[str, Any]) -> None:
        return None

    def get_leaf_image_meta(self, farm_id: str, image_id: str) -> Optional[dict[str, Any]]:
        return None

    def list_rules(self, crop: Optional[str] = None) -> list[dict[str, Any]]:
        if crop and crop != self.rule["crop"]:
            return []
        return [self.rule]

    def get_rule(self, rule_id: str) -> Optional[dict[str, Any]]:
        return self.rule if rule_id == self.rule["ruleId"] else None

    def upsert_rule(self, rule_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        return payload

    def get_weather_cache(self, grid_key: str) -> Optional[dict[str, Any]]:
        return self.weather_cache.get(grid_key)

    def save_weather_cache(self, grid_key: str, payload: dict[str, Any]) -> None:
        self.weather_cache[grid_key] = payload


class _RecordingNotifier(NotificationSenderInterface):
    def __init__(self) -> None:
        self.sent_payloads: list[dict[str, Any]] = []

    def send_high_risk_push(
        self,
        tokens: list[str],
        farm: dict[str, Any],
        alert: dict[str, Any],
    ) -> int:
        if not tokens:
            return 0
        self.sent_payloads.append(
            {"tokensCount": len(tokens), "farmId": farm["farmId"], "diseaseId": alert["diseaseId"]}
        )
        return len(tokens)


def build_temporary_verified_purple_blotch_rule(
    rules_path: Path | None = None,
) -> dict[str, Any]:
    """Load cited onion__purple_blotch ranges and mark temporary in-memory copy verified."""
    seed_file = rules_path or (BACKEND_DIR / "app" / "seed" / "rules_template.json")
    data = json.loads(seed_file.read_text(encoding="utf-8"))
    base = next(r for r in data["rules"] if r["ruleId"] == "onion__purple_blotch")
    temp = copy.deepcopy(base)
    temp["verified"] = True
    for param in temp.get("parameters", []):
        if param.get("key") in {"air_temp_c", "air_humidity_pct"}:
            param["verified"] = True
    return temp


def run_simulated_alert_proof() -> dict[str, Any]:
    """Execute simulated 28°C / 88% RH check using real engine and alert/FCM pipeline."""
    temp_rule = build_temporary_verified_purple_blotch_rule()
    repo = _InMemoryProofRepo(temp_rule)
    notifier = _RecordingNotifier()

    first = evaluate_and_save_farm_assessment(
        repo=repo,
        farm=repo.farm,
        insect_reports={},
        triggered_by="scheduled",
        notifier=notifier,
    )
    second_within_cooldown = evaluate_and_save_farm_assessment(
        repo=repo,
        farm=repo.farm,
        insect_reports={},
        triggered_by="scheduled",
        notifier=notifier,
    )

    pb_result = first["results"][0]
    contributing = {
        "matched": [
            {
                "key": p["key"],
                "actual_value": p["actual_value"],
                "unit": p["unit"],
                "expected_range": f"{p['min_value']} to {p['max_value']} {p['unit']}",
                "weight": p["weight"],
            }
            for p in pb_result["matched"]
        ],
        "unmatched": pb_result["unmatched"],
        "missing": pb_result["missing"],
    }
    return {
        "note": "In-memory simulation ONLY; Firestore and rules_template.json remain untouched (verified: false).",
        "simulatedWeather": {"tempC": 28.0, "humidityPct": 88.0},
        "ruleId": pb_result["rule_id"],
        "score": pb_result["score"],
        "level": pb_result["level"],
        "contributingParameters": contributing,
        "alertWouldBeCreated": first["alertsTriggered"] > 0,
        "alertsTriggered": first["alertsTriggered"],
        "fcmPushWouldBeSent": len(notifier.sent_payloads) > 0,
        "fcmPushCount": len(notifier.sent_payloads),
        "secondCheckWithin24hAlertsTriggered": second_within_cooldown["alertsTriggered"],
    }


if __name__ == "__main__":
    print(json.dumps(run_simulated_alert_proof(), indent=2))
