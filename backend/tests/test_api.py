"""FastAPI endpoint, authorization, weather cache, and alert tests.

Note: In-memory repository and mocked OpenWeatherMap payloads are used ONLY
inside this test suite so tests run offline without external keys. Production
code raises explicit 503 errors whenever keys are missing.
"""

from datetime import datetime, timedelta, timezone
import logging
from pathlib import Path
from typing import Any, Optional
import uuid

from fastapi.testclient import TestClient
import httpx
import pytest

from app.core.exceptions import SanitizingLogFilter, sanitize_error_message
from app.services.assessment_service import run_scheduled_risk_checks
from app.services.fcm_service import NotificationSenderInterface

from app.auth.firebase_auth import (
    AuthenticatedDevice,
    AuthenticatedUser,
    get_authenticated_device,
    get_current_user,
    hash_device_key,
)
from app.config import get_settings
from app.db.firestore_repo import DatabaseRepository
from app.dependencies import (
    get_db_repo,
    get_image_store,
    get_leaf_inference_service,
)
from app.main import app
from app.services.leaf_inference import LeafInferenceService
from app.services.weather_service import WeatherService, compute_trailing_24h_rain
from app.storage.image_store import LocalImageStore


class InMemoryRepo(DatabaseRepository):
    """Test-only in-memory implementation of DatabaseRepository."""

    def __init__(self) -> None:
        self.users: dict[str, dict[str, Any]] = {}
        self.farms: dict[str, dict[str, Any]] = {}
        self.devices: dict[str, dict[str, Any]] = {}
        self.readings: dict[str, list[dict[str, Any]]] = {}
        self.leaf_images: dict[tuple[str, str], dict[str, Any]] = {}
        self.assessments: dict[str, list[dict[str, Any]]] = {}
        self.alerts: dict[str, list[dict[str, Any]]] = {}
        self.rules: dict[str, dict[str, Any]] = {}
        self.weather_cache: dict[str, dict[str, Any]] = {}

    def upsert_user(
        self,
        uid: str,
        email: Optional[str],
        display_name: Optional[str],
        photo_url: Optional[str],
        language: str,
        fcm_token: Optional[str],
    ) -> dict[str, Any]:
        existing = self.users.get(uid, {})
        tokens = list(existing.get("fcmTokens") or [])
        if fcm_token and fcm_token not in tokens:
            tokens.append(fcm_token)
        doc = {
            "uid": uid,
            "email": email,
            "displayName": display_name,
            "photoUrl": photo_url,
            "role": existing.get("role", "farmer"),
            "language": language,
            "fcmTokens": tokens,
        }
        self.users[uid] = doc
        return doc

    def get_user(self, uid: str) -> Optional[dict[str, Any]]:
        return self.users.get(uid)

    def list_farms_for_owner(self, owner_uid: str) -> list[dict[str, Any]]:
        return [f for f in self.farms.values() if f["ownerUid"] == owner_uid]

    def list_all_farms(self) -> list[dict[str, Any]]:
        return list(self.farms.values())

    def get_farm(self, farm_id: str) -> Optional[dict[str, Any]]:
        return self.farms.get(farm_id)

    def create_farm(self, owner_uid: str, payload: dict[str, Any]) -> dict[str, Any]:
        farm_id = uuid.uuid4().hex[:12]
        doc = {
            "farmId": farm_id,
            "ownerUid": owner_uid,
            "pairedDeviceId": None,
            "lastAlertSentAtByDisease": {},
            "active": True,
            **payload,
        }
        self.farms[farm_id] = doc
        return doc

    def update_farm(self, farm_id: str, updates: dict[str, Any]) -> dict[str, Any]:
        self.farms[farm_id].update(updates)
        return self.farms[farm_id]

    def get_device(self, device_id: str) -> Optional[dict[str, Any]]:
        return self.devices.get(device_id)

    def list_devices(self) -> list[dict[str, Any]]:
        out = []
        for dev in self.devices.values():
            safe = dict(dev)
            safe.pop("apiKeyHash", None)
            out.append(safe)
        return out

    def create_device(self, device_id: str, api_key_hash: str) -> dict[str, Any]:
        doc = {
            "deviceId": device_id,
            "farmId": None,
            "ownerUid": None,
            "apiKeyHash": api_key_hash,
            "status": "active",
            "firmwareVersion": "1.0.0",
            "ntpSyncedLastSeen": False,
            "lastSeenAt": None,
            "lastReadingAt": None,
        }
        self.devices[device_id] = doc
        safe = dict(doc)
        safe.pop("apiKeyHash", None)
        return safe

    def pair_device(self, device_id: str, farm_id: str, owner_uid: str) -> None:
        self.devices[device_id]["farmId"] = farm_id
        self.devices[device_id]["ownerUid"] = owner_uid
        self.farms[farm_id]["pairedDeviceId"] = device_id

    def revoke_device(self, device_id: str) -> bool:
        if device_id not in self.devices:
            return False
        self.devices[device_id]["status"] = "revoked"
        return True

    def update_device_seen(
        self, device_id: str, recorded_at: datetime, ntp_synced: bool = True
    ) -> None:
        self.devices[device_id]["lastSeenAt"] = datetime.now(timezone.utc)
        self.devices[device_id]["lastReadingAt"] = recorded_at
        self.devices[device_id]["ntpSyncedLastSeen"] = ntp_synced

    def add_reading(self, farm_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        reading_id = uuid.uuid4().hex[:12]
        doc = {"readingId": reading_id, "receivedAt": datetime.now(timezone.utc), **payload}
        self.readings.setdefault(farm_id, []).append(doc)
        return doc

    def get_latest_reading(self, farm_id: str) -> Optional[dict[str, Any]]:
        items = self.readings.get(farm_id, [])
        if not items:
            return None
        return max(items, key=lambda r: r["recordedAt"])

    def list_recent_readings(
        self, farm_id: str, limit: int = 200
    ) -> list[dict[str, Any]]:
        items = self.readings.get(farm_id, [])
        ordered = sorted(items, key=lambda r: r["recordedAt"], reverse=True)
        return ordered[:limit]

    def save_leaf_image_meta(
        self, farm_id: str, image_id: str, payload: dict[str, Any]
    ) -> dict[str, Any]:
        doc = {"imageId": image_id, **payload}
        self.leaf_images[(farm_id, image_id)] = doc
        return doc

    def get_leaf_image_meta(
        self, farm_id: str, image_id: str
    ) -> Optional[dict[str, Any]]:
        return self.leaf_images.get((farm_id, image_id))

    def save_assessment(self, farm_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        aid = uuid.uuid4().hex[:12]
        doc = {"assessmentId": aid, "createdAt": datetime.now(timezone.utc), **payload}
        self.assessments.setdefault(farm_id, []).insert(0, doc)
        return doc

    def list_assessments(
        self, farm_id: str, limit: int = 20
    ) -> list[dict[str, Any]]:
        return self.assessments.get(farm_id, [])[:limit]

    def create_alert(self, farm_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        alert_id = uuid.uuid4().hex[:12]
        now = datetime.now(timezone.utc)
        doc = {"alertId": alert_id, "sentAt": now, "read": False, **payload}
        self.alerts.setdefault(farm_id, []).insert(0, doc)
        self.farms[farm_id]["lastAlertSentAtByDisease"][payload["diseaseId"]] = now
        return doc

    def list_alerts(self, farm_id: str) -> list[dict[str, Any]]:
        return self.alerts.get(farm_id, [])

    def mark_alert_read(self, farm_id: str, alert_id: str) -> bool:
        for alert in self.alerts.get(farm_id, []):
            if alert["alertId"] == alert_id:
                alert["read"] = True
                return True
        return False

    def list_rules(self, crop: Optional[str] = None) -> list[dict[str, Any]]:
        if crop:
            return [r for r in self.rules.values() if r["crop"] == crop]
        return list(self.rules.values())

    def get_rule(self, rule_id: str) -> Optional[dict[str, Any]]:
        return self.rules.get(rule_id)

    def upsert_rule(self, rule_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        doc = {"ruleId": rule_id, **payload}
        self.rules[rule_id] = doc
        return doc

    def get_weather_cache(self, grid_key: str) -> Optional[dict[str, Any]]:
        return self.weather_cache.get(grid_key)

    def save_weather_cache(self, grid_key: str, payload: dict[str, Any]) -> None:
        self.weather_cache[grid_key] = payload


@pytest.fixture()
def test_context(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    repo = InMemoryRepo()
    store = LocalImageStore(tmp_path / "leaf_images")
    active_user = {"user": AuthenticatedUser(uid="farmerA", email="a@example.com")}

    def override_user() -> AuthenticatedUser:
        return active_user["user"]

    def override_device() -> AuthenticatedDevice:
        dev = repo.get_device("esp32-1")
        if not dev or dev.get("status") != "active":
            from fastapi import HTTPException

            raise HTTPException(status_code=403, detail="Device revoked or missing.")
        return AuthenticatedDevice(
            device_id="esp32-1",
            farm_id=dev["farmId"],
            owner_uid=dev["ownerUid"],
        )

    app.dependency_overrides[get_db_repo] = lambda: repo
    app.dependency_overrides[get_image_store] = lambda: store
    app.dependency_overrides[get_current_user] = override_user
    app.dependency_overrides[get_authenticated_device] = override_device
    empty_model_dir = tmp_path / "no_model_dir"
    empty_model_dir.mkdir(exist_ok=True)
    app.dependency_overrides[get_leaf_inference_service] = lambda: LeafInferenceService(
        model_dir=empty_model_dir
    )

    # Prevent tests that only stub _fetch_from_owm from hitting api.open-meteo.com.
    monkeypatch.setattr(WeatherService, "_fetch_past_24h_rain", lambda self, lat, lon, now=None: 0.0)

    yield TestClient(app), repo, active_user, monkeypatch

    app.dependency_overrides.clear()
    get_settings.cache_clear()


def test_missing_keys_return_explicit_errors_never_fake_data(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    app.dependency_overrides.clear()
    monkeypatch.setenv("OPENWEATHER_API_KEY", "")
    monkeypatch.delenv("FIRESTORE_EMULATOR_HOST", raising=False)
    monkeypatch.delenv("FIREBASE_AUTH_EMULATOR_HOST", raising=False)
    monkeypatch.setenv("FIREBASE_CREDENTIALS_PATH", "./nonexistent-sa.json")
    get_settings.cache_clear()

    raw_client = TestClient(app)
    health = raw_client.get("/api/v1/health")
    assert health.status_code == 200
    body = health.json()
    assert body["firebaseConfigured"] is False
    assert body["openweatherConfigured"] is False

    # Missing Bearer token -> 401
    assert raw_client.get("/api/v1/farms").status_code == 401

    # Even with valid user dependency, missing Firebase creds -> explicit 503
    app.dependency_overrides[get_current_user] = lambda: AuthenticatedUser(uid="u1")
    try:
        farms_resp = raw_client.get("/api/v1/farms")
        assert farms_resp.status_code == 503
        assert "Firebase credentials not configured" in farms_resp.json()["detail"]
    finally:
        app.dependency_overrides.clear()
        get_settings.cache_clear()


def test_farmer_isolation_and_admin_role_checks(test_context) -> None:
    client, repo, active_user, _ = test_context

    # Farmer A creates a farm
    create_resp = client.post(
        "/api/v1/farms",
        json={
            "name": "Jalgaon Plot 1",
            "crop": "cotton",
            "sowingDate": "2026-06-20",
            "district": "Jalgaon",
            "latitude": 21.01,
            "longitude": 75.56,
        },
    )
    assert create_resp.status_code == 201
    farm_id = create_resp.json()["farmId"]

    # Farmer B cannot view, edit, read sensors, assess, or upload leaf images for Farmer A's farm
    active_user["user"] = AuthenticatedUser(uid="farmerB", email="b@example.com")
    assert client.get("/api/v1/farms").json() == []
    assert client.patch(f"/api/v1/farms/{farm_id}", json={"name": "Stolen"}).status_code == 403
    assert client.get(f"/api/v1/farms/{farm_id}/readings/latest").status_code == 403
    assert client.get(f"/api/v1/farms/{farm_id}/assessments").status_code == 403
    assert client.get(f"/api/v1/farms/{farm_id}/alerts").status_code == 403
    assert (
        client.post(
            f"/api/v1/farms/{farm_id}/leaf-analyze",
            data={"crop": "cotton"},
            files={"file": ("leaf.jpg", b"jpeg-bytes", "image/jpeg")},
        ).status_code
        == 403
    )
    assert client.get("/api/v1/admin/overview").status_code == 403

    # Admin can access admin routes, overview risk counts, analytics, and rule verification
    active_user["user"] = AuthenticatedUser(uid="admin1", is_admin=True)
    ov = client.get("/api/v1/admin/overview")
    assert ov.status_code == 200
    assert ov.json()["totalFarms"] == 1
    assert ov.json()["riskCounts"]["unassessed"] == 1
    assert ov.json()["farms"][0]["farmId"] == farm_id

    an = client.get("/api/v1/admin/analytics")
    assert an.status_code == 200
    assert an.json()["byCrop"]["cotton"] == 1
    assert an.json()["riskByDistrict"]["Jalgaon"]["unassessed"] == 1

    # Verified rule without source is rejected 422; with source succeeds 200
    bad_rule = client.put(
        "/api/v1/admin/rules/cotton__bacterial_blight",
        json={"crop": "cotton", "diseaseId": "bacterial_blight", "verified": True, "source": ""},
    )
    assert bad_rule.status_code == 422
    ok_rule = client.put(
        "/api/v1/admin/rules/cotton__bacterial_blight",
        json={
            "crop": "cotton",
            "diseaseId": "bacterial_blight",
            "verified": True,
            "source": "ICAR-CICR Advisory",
            "parameters": [],
        },
    )
    assert ok_rule.status_code == 200
    assert ok_rule.json()["verified"] is True


def test_assess_weather_caching_and_verified_24h_alert_dedup(test_context) -> None:
    client, repo, active_user, monkeypatch = test_context

    # Missing OPENWEATHER_API_KEY -> 503 on assess
    monkeypatch.setenv("OPENWEATHER_API_KEY", "")
    get_settings.cache_clear()

    farm_id = client.post(
        "/api/v1/farms",
        json={
            "name": "Akola Cotton",
            "crop": "cotton",
            "sowingDate": "2026-06-15",
            "district": "Akola",
            "latitude": 20.70,
            "longitude": 77.00,
        },
    ).json()["farmId"]

    no_key_resp = client.post(f"/api/v1/farms/{farm_id}/assess", json={})
    assert no_key_resp.status_code == 503
    assert "OPENWEATHER_API_KEY" in no_key_resp.json()["detail"]

    # Provide test API key and mock OWM HTTP call ONLY inside this test
    monkeypatch.setenv("OPENWEATHER_API_KEY", "test-only-key")
    get_settings.cache_clear()

    fetch_calls = {"count": 0}

    def fake_fetch(self, lat: float, lon: float, api_key: str):
        fetch_calls["count"] += 1
        return (
            {
                "main": {"temp": 29.0, "humidity": 85.0},
                "rain": {"1h": 2.0},
                "weather": [{"description": "light rain"}],
            },
            {
                "list": [
                    {"main": {"temp": 28.0, "humidity": 88.0}, "rain": {"3h": 3.0}}
                ]
            },
        )

    monkeypatch.setattr(WeatherService, "_fetch_from_owm", fake_fetch)

    # Seed one UNVERIFIED High-risk rule -> must NOT trigger push alert
    repo.upsert_rule(
        "cotton__bacterial_blight",
        {
            "crop": "cotton",
            "diseaseId": "bacterial_blight",
            "names": {"en": "Bacterial Blight"},
            "verified": False,
            "source": "",
            "parameters": [
                {
                    "key": "air_temp_c",
                    "label": {"en": "Air Temperature"},
                    "type": "numeric",
                    "unit": "°C",
                    "min": 25.0,
                    "max": 32.0,
                    "weight": 100.0,
                    "verified": False,
                    "source": "",
                }
            ],
        },
    )

    first_assess = client.post(f"/api/v1/farms/{farm_id}/assess", json={})
    assert first_assess.status_code == 201
    assert first_assess.json()["results"][0]["level"] == "high"
    assert first_assess.json()["alertsTriggered"] == 0
    assert first_assess.json()["weatherSnapshot"]["cached"] is False
    assert fetch_calls["count"] == 1

    # Flip rule to VERIFIED with citation -> triggers 1 alert & reuses cached weather
    repo.upsert_rule(
        "cotton__bacterial_blight",
        {
            "crop": "cotton",
            "diseaseId": "bacterial_blight",
            "names": {"en": "Bacterial Blight"},
            "verified": True,
            "source": "TEST_CITATION_2026",
            "parameters": [
                {
                    "key": "air_temp_c",
                    "label": {"en": "Air Temperature"},
                    "type": "numeric",
                    "unit": "°C",
                    "min": 25.0,
                    "max": 32.0,
                    "weight": 100.0,
                    "verified": True,
                    "source": "TEST_CITATION_2026",
                }
            ],
        },
    )

    second_assess = client.post(f"/api/v1/farms/{farm_id}/assess", json={})
    assert second_assess.status_code == 201
    assert second_assess.json()["alertsTriggered"] == 1
    assert second_assess.json()["weatherSnapshot"]["cached"] is True
    assert fetch_calls["count"] == 1  # Still cached!

    # Re-assess within 24 hours -> alert deduplicated (0 triggered)
    third_assess = client.post(f"/api/v1/farms/{farm_id}/assess", json={})
    assert third_assess.status_code == 201
    assert third_assess.json()["alertsTriggered"] == 0
    assert len(client.get(f"/api/v1/farms/{farm_id}/alerts").json()) == 1


def test_leaf_upload_owner_only_and_device_provisioning(test_context) -> None:
    client, repo, active_user, _ = test_context

    # Farmer A creates farm
    farm_id = client.post(
        "/api/v1/farms",
        json={
            "name": "Nashik Onion",
            "crop": "onion",
            "sowingDate": "2026-10-01",
            "district": "Nashik",
            "latitude": 19.99,
            "longitude": 73.79,
        },
    ).json()["farmId"]

    # Farmer A uploads leaf image (backend storage, no Firebase Storage)
    upload = client.post(
        f"/api/v1/farms/{farm_id}/leaf-analyze",
        data={"crop": "onion"},
        files={"file": ("leaf.png", b"\x89PNG\r\n\x1a\nfake", "image/png")},
    )
    assert upload.status_code == 201
    assert upload.json()["accepted"] is False
    assert upload.json()["reason"] == "ml_model_not_trained_yet"
    image_id = upload.json()["imageId"]

    # Owner can fetch image bytes
    img_resp = client.get(f"/api/v1/farms/{farm_id}/leaf-images/{image_id}")
    assert img_resp.status_code == 200
    assert img_resp.content == b"\x89PNG\r\n\x1a\nfake"

    # Farmer B is blocked
    active_user["user"] = AuthenticatedUser(uid="farmerB")
    assert client.get(f"/api/v1/farms/{farm_id}/leaf-images/{image_id}").status_code == 403

    # Admin provisions device, Farmer A pairs & ingests, Admin revokes
    active_user["user"] = AuthenticatedUser(uid="admin1", is_admin=True)
    prov = client.post("/api/v1/admin/devices", json={"deviceId": "esp32-1"})
    assert prov.status_code == 201
    raw_key = prov.json()["deviceKey"]

    active_user["user"] = AuthenticatedUser(uid="farmerA")
    pair = client.post(
        f"/api/v1/farms/{farm_id}/pair-device",
        json={"deviceId": "esp32-1", "deviceKey": raw_key},
    )
    assert pair.status_code == 200

    # Moisture-only ESP32 ingest
    ingest = client.post(
        "/api/v1/sensors/ingest",
        json={
            "soilMoisturePct": 58.0,
            "recordedAt": "2026-12-08T08:45:00Z",
        },
    )
    assert ingest.status_code == 201
    assert ingest.json()["source"] == "esp32"

    # Rejects soilPh on ESP32 ingest (pH is entered manually by the farmer)
    bad_ph_ingest = client.post(
        "/api/v1/sensors/ingest",
        json={
            "soilMoisturePct": 58.0,
            "soilPh": 6.4,
            "recordedAt": "2026-12-08T08:45:30Z",
        },
    )
    assert bad_ph_ingest.status_code == 422

    # Rejects airTempC on sensor ingest
    bad_temp_ingest = client.post(
        "/api/v1/sensors/ingest",
        json={
            "airTempC": 29.0,
            "soilMoisturePct": 58.0,
            "recordedAt": "2026-12-08T08:46:00Z",
        },
    )
    assert bad_temp_ingest.status_code == 422

    # pH-only manual entry + moisture-only simulated sensor merge independently
    manual_ph = client.post(
        f"/api/v1/farms/{farm_id}/readings/manual",
        json={"soilPh": 6.5},
    )
    assert manual_ph.status_code == 201
    assert manual_ph.json()["source"] == "manual"

    sim = client.post(
        f"/api/v1/farms/{farm_id}/readings/simulated",
        json={"soilMoisturePct": 62.5},
    )
    assert sim.status_code == 201
    assert sim.json()["source"] == "simulated"
    latest = client.get(f"/api/v1/farms/{farm_id}/readings/latest")
    assert latest.status_code == 200
    assert latest.json()["moisture"]["value"] == 62.5
    assert latest.json()["moisture"]["source"] == "simulated"
    assert latest.json()["ph"]["value"] == 6.5
    assert latest.json()["ph"]["source"] == "manual"
    assert "airTempC" not in latest.json()["reading"]

    active_user["user"] = AuthenticatedUser(uid="admin1", is_admin=True)
    assert client.post("/api/v1/admin/devices/esp32-1/revoke").status_code == 200
    assert (
        client.post(
            "/api/v1/sensors/ingest",
            json={"soilMoisturePct": 60.0, "recordedAt": "2026-12-08T09:00:00Z"},
        ).status_code
        == 403
    )


def test_weather_failure_without_cache_marks_weather_params_missing(
    test_context,
) -> None:
    client, repo, _, monkeypatch = test_context
    monkeypatch.setenv("OPENWEATHER_API_KEY", "test-only-key")
    get_settings.cache_clear()

    farm_id = client.post(
        "/api/v1/farms",
        json={
            "name": "Sangli Turmeric",
            "crop": "turmeric",
            "sowingDate": "2026-06-10",
            "district": "Sangli",
            "latitude": 16.85,
            "longitude": 74.58,
        },
    ).json()["farmId"]

    # Provide soil reading only (no weather available)
    assert (
        client.post(
            f"/api/v1/farms/{farm_id}/readings/manual",
            json={"soilMoisturePct": 72.0, "soilPh": 6.3},
        ).status_code
        == 201
    )

    repo.upsert_rule(
        "turmeric__rhizome_rot",
        {
            "crop": "turmeric",
            "diseaseId": "rhizome_rot",
            "names": {"en": "Rhizome Rot"},
            "verified": False,
            "source": "",
            "parameters": [
                {
                    "key": "air_temp_c",
                    "label": {"en": "Air Temperature"},
                    "type": "numeric",
                    "unit": "°C",
                    "min": 24.0,
                    "max": 32.0,
                    "weight": 30.0,
                },
                {
                    "key": "air_humidity_pct",
                    "label": {"en": "Air Relative Humidity"},
                    "type": "numeric",
                    "unit": "%",
                    "min": 75.0,
                    "max": 95.0,
                    "weight": 30.0,
                },
                {
                    "key": "rain_24h_mm",
                    "label": {"en": "24h Rainfall"},
                    "type": "numeric",
                    "unit": "mm",
                    "min": 5.0,
                    "max": 80.0,
                    "weight": 20.0,
                },
                {
                    "key": "soil_moisture_pct",
                    "label": {"en": "Soil Moisture"},
                    "type": "numeric",
                    "unit": "%",
                    "min": 65.0,
                    "max": 90.0,
                    "weight": 20.0,
                },
            ],
        },
    )

    def failing_owm(self, lat: float, lon: float, api_key: str):
        raise RuntimeError("OpenWeatherMap timeout")

    monkeypatch.setattr(WeatherService, "_fetch_from_owm", failing_owm)

    assess_resp = client.post(f"/api/v1/farms/{farm_id}/assess", json={})
    assert assess_resp.status_code == 201
    data = assess_resp.json()

    assert data["weatherSnapshot"]["source"] == "Weather API"
    assert data["weatherSnapshot"]["status"] == "unavailable"
    assert data["weatherSnapshot"]["tempC"] is None
    assert data["sensorSnapshot"]["source"] == "manual"
    assert "airTempC" not in data["sensorSnapshot"]

    res = data["results"][0]
    assert res["level"] == "insufficient_data"
    assert res["score"] is None
    missing_keys = {m["key"] for m in res["missing"]}
    assert missing_keys == {"air_temp_c", "air_humidity_pct", "rain_24h_mm"}


def test_temperature_reads_from_weather_and_stale_cache_is_labeled(
    test_context,
) -> None:
    client, repo, _, monkeypatch = test_context
    monkeypatch.setenv("OPENWEATHER_API_KEY", "test-only-key")
    get_settings.cache_clear()

    farm_id = client.post(
        "/api/v1/farms",
        json={
            "name": "Pune Onion",
            "crop": "onion",
            "sowingDate": "2026-10-01",
            "district": "Pune",
            "latitude": 18.52,
            "longitude": 73.86,
        },
    ).json()["farmId"]

    # Seed an expired weather cache entry, then fail live OWM -> must return stale cached weather
    past = datetime.now(timezone.utc) - timedelta(hours=2)
    repo.save_weather_cache(
        "18.52_73.86",
        {
            "lat": 18.52,
            "lon": 73.86,
            "current": {
                "tempC": 27.0,
                "humidityPct": 80.0,
                "rain24hMm": 4.0,
                "description": "clouds",
            },
            "forecastSummary": {
                "minTempC": 22.0,
                "maxTempC": 29.0,
                "maxHumidityPct": 85.0,
                "rainMm": 6.0,
            },
            "fetchedAt": past,
            "expiresAt": past + timedelta(minutes=30),
        },
    )

    repo.upsert_rule(
        "onion__purple_blotch",
        {
            "crop": "onion",
            "diseaseId": "purple_blotch",
            "names": {"en": "Purple Blotch"},
            "verified": False,
            "source": "",
            "parameters": [
                {
                    "key": "air_temp_c",
                    "label": {"en": "Air Temperature"},
                    "type": "numeric",
                    "unit": "°C",
                    "min": 21.0,
                    "max": 30.0,
                    "weight": 100.0,
                }
            ],
        },
    )

    def failing_owm(self, lat: float, lon: float, api_key: str):
        raise RuntimeError("No internet")

    monkeypatch.setattr(WeatherService, "_fetch_from_owm", failing_owm)

    resp = client.post(f"/api/v1/farms/{farm_id}/assess", json={})
    assert resp.status_code == 201
    body = resp.json()
    assert body["weatherSnapshot"]["source"] == "Weather API"
    assert body["weatherSnapshot"]["cached"] is True
    assert body["weatherSnapshot"]["stale"] is True
    assert body["weatherSnapshot"]["fetchedAt"] is not None
    assert body["results"][0]["matched"][0]["actual_value"] == 27.0
    assert body["results"][0]["matched"][0]["key"] == "air_temp_c"
    assert "reason" not in body["results"][0]["matched"][0]
    assert "summary_reason" not in body["results"][0]
    assert "preventive_actions_localized" in body["results"][0]
    assert body["results"][0]["score"] == 100.0


def test_cached_weather_older_than_24_hours_marks_weather_missing(
    test_context,
) -> None:
    client, repo, _, monkeypatch = test_context
    monkeypatch.setenv("OPENWEATHER_API_KEY", "test-only-key")
    get_settings.cache_clear()

    farm_id = client.post(
        "/api/v1/farms",
        json={
            "name": "Nashik Onion",
            "crop": "onion",
            "sowingDate": "2026-10-01",
            "district": "Nashik",
            "latitude": 20.00,
            "longitude": 73.79,
        },
    ).json()["farmId"]

    # Cache entry 25 hours old (> 24h max stale window)
    old = datetime.now(timezone.utc) - timedelta(hours=25)
    repo.save_weather_cache(
        "20.00_73.79",
        {
            "lat": 20.0,
            "lon": 73.79,
            "current": {"tempC": 27.0, "humidityPct": 80.0, "rain24hMm": 4.0},
            "forecastSummary": {"maxHumidityPct": 85.0, "rainMm": 6.0},
            "fetchedAt": old,
            "expiresAt": old + timedelta(minutes=30),
        },
    )

    repo.upsert_rule(
        "onion__purple_blotch",
        {
            "crop": "onion",
            "diseaseId": "purple_blotch",
            "names": {"en": "Purple Blotch"},
            "verified": False,
            "source": "",
            "parameters": [
                {
                    "key": "air_temp_c",
                    "label": {"en": "Air Temperature"},
                    "type": "numeric",
                    "unit": "°C",
                    "min": 20.0,
                    "max": 30.0,
                    "weight": 40.0,
                },
                {
                    "key": "air_humidity_pct",
                    "label": {"en": "Air Relative Humidity"},
                    "type": "numeric",
                    "unit": "%",
                    "min": 75.0,
                    "max": 98.0,
                    "weight": 30.0,
                },
                {
                    "key": "rain_24h_mm",
                    "label": {"en": "24h Rainfall"},
                    "type": "numeric",
                    "unit": "mm",
                    "min": 1.0,
                    "max": 50.0,
                    "weight": 30.0,
                },
            ],
        },
    )

    def failing_owm(self, lat: float, lon: float, api_key: str):
        raise RuntimeError("Offline")

    monkeypatch.setattr(WeatherService, "_fetch_from_owm", failing_owm)

    resp = client.post(f"/api/v1/farms/{farm_id}/assess", json={})
    assert resp.status_code == 201
    body = resp.json()
    assert body["weatherSnapshot"]["status"] == "expired"
    assert "older than 24 hours" in body["weatherSnapshot"]["error"]
    assert body["weatherSnapshot"]["tempC"] is None
    res = body["results"][0]
    assert res["level"] == "insufficient_data"
    assert {m["key"] for m in res["missing"]} == {
        "air_temp_c",
        "air_humidity_pct",
        "rain_24h_mm",
    }


def test_soil_reading_older_than_24_hours_marks_soil_missing(
    test_context,
) -> None:
    client, repo, _, monkeypatch = test_context
    monkeypatch.setenv("OPENWEATHER_API_KEY", "test-only-key")
    get_settings.cache_clear()

    farm_id = client.post(
        "/api/v1/farms",
        json={
            "name": "Wardha Cotton",
            "crop": "cotton",
            "sowingDate": "2026-06-20",
            "district": "Wardha",
            "latitude": 20.75,
            "longitude": 78.60,
        },
    ).json()["farmId"]

    # Insert a 31-day-old soil reading (both >24h moisture and >30d pH expired)
    old_time = datetime.now(timezone.utc) - timedelta(days=31)
    repo.add_reading(
        farm_id,
        {
            "source": "manual",
            "deviceId": None,
            "soilMoisturePct": 65.0,
            "soilPh": 6.8,
            "recordedAt": old_time,
        },
    )

    latest_resp = client.get(f"/api/v1/farms/{farm_id}/readings/latest")
    assert latest_resp.status_code == 200
    assert latest_resp.json()["expired"] is True
    assert latest_resp.json()["moisture"]["expired"] is True
    assert latest_resp.json()["moisture"]["value"] is None
    assert latest_resp.json()["ph"]["expired"] is True
    assert latest_resp.json()["ph"]["value"] is None

    def ok_owm(self, lat: float, lon: float, api_key: str):
        return (
            {"main": {"temp": 28.0, "humidity": 80.0}, "weather": [{"description": "clear"}]},
            {"list": [{"main": {"temp": 27.0, "humidity": 85.0}}]},
        )

    monkeypatch.setattr(WeatherService, "_fetch_from_owm", ok_owm)

    repo.upsert_rule(
        "cotton__bacterial_blight",
        {
            "crop": "cotton",
            "diseaseId": "bacterial_blight",
            "names": {"en": "Bacterial Blight"},
            "verified": False,
            "source": "",
            "parameters": [
                {
                    "key": "air_temp_c",
                    "label": {"en": "Air Temperature"},
                    "type": "numeric",
                    "unit": "°C",
                    "min": 24.0,
                    "max": 33.0,
                    "weight": 40.0,
                },
                {
                    "key": "soil_moisture_pct",
                    "label": {"en": "Soil Moisture"},
                    "type": "numeric",
                    "unit": "%",
                    "min": 50.0,
                    "max": 85.0,
                    "weight": 30.0,
                },
                {
                    "key": "soil_ph",
                    "label": {"en": "Soil pH"},
                    "type": "numeric",
                    "unit": "pH",
                    "min": 5.8,
                    "max": 7.4,
                    "weight": 30.0,
                },
            ],
        },
    )

    resp = client.post(f"/api/v1/farms/{farm_id}/assess", json={})
    assert resp.status_code == 201
    body = resp.json()
    assert body["sensorSnapshot"]["status"] == "expired"
    assert body["sensorSnapshot"]["soilMoisturePct"] is None
    assert body["sensorSnapshot"]["soilPh"] is None
    assert body["sensorSnapshot"]["moisture"]["expired"] is True
    assert body["sensorSnapshot"]["ph"]["expired"] is True

    res = body["results"][0]
    assert res["level"] == "insufficient_data"
    assert {m["key"] for m in res["missing"]} == {"soil_moisture_pct", "soil_ph"}


def test_merged_moisture_and_manual_ph_and_missing_ph_excluded(
    test_context,
) -> None:
    client, repo, active_user, monkeypatch = test_context
    monkeypatch.setenv("OPENWEATHER_API_KEY", "test-only-key")
    get_settings.cache_clear()

    def ok_owm(self, lat: float, lon: float, api_key: str):
        return (
            {"main": {"temp": 29.0, "humidity": 78.0}, "weather": [{"description": "clear"}]},
            {"list": [{"main": {"temp": 28.0, "humidity": 82.0}}]},
        )

    monkeypatch.setattr(WeatherService, "_fetch_from_owm", ok_owm)

    farm_id = client.post(
        "/api/v1/farms",
        json={
            "name": "Akola Cotton",
            "crop": "cotton",
            "sowingDate": "2026-06-20",
            "district": "Akola",
            "latitude": 20.70,
            "longitude": 77.00,
        },
    ).json()["farmId"]

    repo.upsert_rule(
        "cotton__bacterial_blight",
        {
            "crop": "cotton",
            "diseaseId": "bacterial_blight",
            "names": {"en": "Bacterial Blight"},
            "verified": False,
            "source": "",
            "parameters": [
                {
                    "key": "air_temp_c",
                    "label": {"en": "Air Temperature"},
                    "type": "numeric",
                    "unit": "°C",
                    "min": 24.0,
                    "max": 33.0,
                    "weight": 40.0,
                },
                {
                    "key": "soil_moisture_pct",
                    "label": {"en": "Soil Moisture"},
                    "type": "numeric",
                    "unit": "%",
                    "min": 50.0,
                    "max": 85.0,
                    "weight": 40.0,
                },
                {
                    "key": "soil_ph",
                    "label": {"en": "Soil pH"},
                    "type": "numeric",
                    "unit": "pH",
                    "min": 5.8,
                    "max": 7.4,
                    "weight": 20.0,
                },
            ],
        },
    )

    # 1) Moisture-only ESP32 reading when no pH exists -> pH excluded from score
    assert (
        client.post(
            f"/api/v1/farms/{farm_id}/readings/simulated",
            json={"soilMoisturePct": 62.0},
        ).status_code
        == 201
    )
    first_assess = client.post(f"/api/v1/farms/{farm_id}/assess", json={})
    assert first_assess.status_code == 201
    first_res = first_assess.json()["results"][0]
    assert first_res["available_weight"] == 80.0
    assert {m["key"] for m in first_res["missing"]} == {"soil_ph"}
    assert first_res["score"] == 100.0

    # 2) Pair device, add an older valid manual pH reading (5 days ago) + newer ESP32 moisture reading
    repo.update_farm(farm_id, {"pairedDeviceId": "esp32-merge-1"})
    repo.readings[farm_id].clear()
    ph_time = datetime.now(timezone.utc) - timedelta(days=5)
    repo.add_reading(
        farm_id,
        {
            "source": "manual",
            "deviceId": None,
            "soilMoisturePct": None,
            "soilPh": 6.4,
            "recordedAt": ph_time,
        },
    )
    esp_time = datetime.now(timezone.utc) - timedelta(minutes=20)
    repo.add_reading(
        farm_id,
        {
            "source": "esp32",
            "deviceId": "esp32-merge-1",
            "soilMoisturePct": 70.0,
            "soilPh": None,
            "recordedAt": esp_time,
        },
    )

    merged_assess = client.post(f"/api/v1/farms/{farm_id}/assess", json={})
    assert merged_assess.status_code == 201
    merged_body = merged_assess.json()
    snap = merged_body["sensorSnapshot"]
    assert snap["moisture"]["value"] == 70.0
    assert snap["moisture"]["source"] == "esp32"
    assert snap["ph"]["value"] == 6.4
    assert snap["ph"]["source"] == "manual"
    assert merged_body["results"][0]["available_weight"] == 100.0
    assert merged_body["results"][0]["missing"] == []

    # 3) Moisture 25h old (>24h expired), manual pH 5 days old (still valid)
    repo.readings[farm_id] = [
        {
            "readingId": "m-old",
            "source": "esp32",
            "deviceId": "esp32-merge-1",
            "soilMoisturePct": 70.0,
            "soilPh": None,
            "recordedAt": datetime.now(timezone.utc) - timedelta(hours=25),
        },
        {
            "readingId": "ph-ok",
            "source": "manual",
            "deviceId": None,
            "soilMoisturePct": None,
            "soilPh": 6.4,
            "recordedAt": datetime.now(timezone.utc) - timedelta(days=5),
        },
    ]
    partial_latest = client.get(f"/api/v1/farms/{farm_id}/readings/latest").json()
    assert partial_latest["moisture"]["expired"] is True
    assert partial_latest["moisture"]["value"] is None
    assert partial_latest["ph"]["expired"] is False
    assert partial_latest["ph"]["value"] == 6.4

    # 4) Manual pH 31 days old (>30d expired) -> treated as missing and excluded from score
    repo.readings[farm_id] = [
        {
            "readingId": "m-ok",
            "source": "esp32",
            "deviceId": "esp32-merge-1",
            "soilMoisturePct": 68.0,
            "soilPh": None,
            "recordedAt": datetime.now(timezone.utc) - timedelta(minutes=10),
        },
        {
            "readingId": "ph-old",
            "source": "manual",
            "deviceId": None,
            "soilMoisturePct": None,
            "soilPh": 6.4,
            "recordedAt": datetime.now(timezone.utc) - timedelta(days=31),
        },
    ]
    expired_ph_assess = client.post(f"/api/v1/farms/{farm_id}/assess", json={}).json()
    assert expired_ph_assess["sensorSnapshot"]["ph"]["expired"] is True
    assert expired_ph_assess["sensorSnapshot"]["ph"]["value"] is None
    assert expired_ph_assess["sensorSnapshot"]["soilMoisturePct"] == 68.0
    res_ph_old = expired_ph_assess["results"][0]
    assert res_ph_old["available_weight"] == 80.0
    assert {m["key"] for m in res_ph_old["missing"]} == {"soil_ph"}


def test_leaf_upload_accepts_magic_bytes_with_wrong_or_missing_content_type(
    test_context,
) -> None:
    client, _, _, _ = test_context
    farm_id = client.post(
        "/api/v1/farms",
        json={
            "name": "Pune Cotton",
            "crop": "cotton",
            "sowingDate": "2026-06-20",
            "district": "Pune",
            "latitude": 18.52,
            "longitude": 73.86,
        },
    ).json()["farmId"]

    png_bytes = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDRfake-png-payload"
    jpeg_bytes = b"\xff\xd8\xff\xe0\x00\x10JFIFfake-jpeg-payload"

    # PNG with generic octet-stream (common when Content-Type is omitted)
    up_octet = client.post(
        f"/api/v1/farms/{farm_id}/leaf-analyze",
        data={"crop": "cotton"},
        files={"file": ("web_blob", png_bytes, "application/octet-stream")},
    )
    assert up_octet.status_code == 201
    img_id_octet = up_octet.json()["imageId"]
    fetch_png = client.get(f"/api/v1/farms/{farm_id}/leaf-images/{img_id_octet}")
    assert fetch_png.status_code == 200
    assert fetch_png.headers["content-type"].startswith("image/png")

    # PNG with wrong declared Content-Type (text/plain) or empty content type
    for bad_ct in ("", "text/plain"):
        up_wrong = client.post(
            f"/api/v1/farms/{farm_id}/leaf-analyze",
            data={"crop": "cotton"},
            files={"file": ("leaf.bin", png_bytes, bad_ct)},
        )
        assert up_wrong.status_code == 201
        fetch = client.get(
            f"/api/v1/farms/{farm_id}/leaf-images/{up_wrong.json()['imageId']}"
        )
        assert fetch.headers["content-type"].startswith("image/png")

    # JPEG with octet-stream -> detected & stored as image/jpeg
    up_jpg = client.post(
        f"/api/v1/farms/{farm_id}/leaf-analyze",
        data={"crop": "cotton"},
        files={"file": ("photo", jpeg_bytes, "application/octet-stream")},
    )
    assert up_jpg.status_code == 201
    fetch_jpg = client.get(
        f"/api/v1/farms/{farm_id}/leaf-images/{up_jpg.json()['imageId']}"
    )
    assert fetch_jpg.headers["content-type"].startswith("image/jpeg")

    # Non-image bytes with non-image content type -> still rejected 415
    bad_file = client.post(
        f"/api/v1/farms/{farm_id}/leaf-analyze",
        data={"crop": "cotton"},
        files={"file": ("notes.txt", b"plain text not an image", "text/plain")},
    )
    assert bad_file.status_code == 415


def test_weather_errors_never_leak_api_key_or_upstream_url(
    test_context,
    caplog: pytest.LogCaptureFixture,
) -> None:
    client, repo, _, monkeypatch = test_context
    sentinel_key = "SECRET_OWM_SENTINEL_987654"
    monkeypatch.setenv("OPENWEATHER_API_KEY", sentinel_key)
    get_settings.cache_clear()

    farm_id = client.post(
        "/api/v1/farms",
        json={
            "name": "Nagpur Onion",
            "crop": "onion",
            "sowingDate": "2026-10-15",
            "district": "Nagpur",
            "latitude": 21.15,
            "longitude": 79.09,
        },
    ).json()["farmId"]

    repo.upsert_rule(
        "onion__purple_blotch",
        {
            "crop": "onion",
            "diseaseId": "purple_blotch",
            "names": {"en": "Purple Blotch"},
            "verified": False,
            "source": "",
            "parameters": [
                {
                    "key": "air_temp_c",
                    "label": {"en": "Air Temperature"},
                    "type": "numeric",
                    "unit": "°C",
                    "min": 21.0,
                    "max": 30.0,
                    "weight": 35.0,
                }
            ],
        },
    )

    secret_url = (
        f"https://api.openweathermap.org/data/2.5/weather"
        f"?lat=21.15&lon=79.09&appid={sentinel_key}&units=metric"
    )

    def failing_http_status(self, lat: float, lon: float, api_key: str):
        req = httpx.Request("GET", secret_url)
        resp = httpx.Response(401, request=req)
        raise httpx.HTTPStatusError(
            f"Client error '401 Unauthorized' for url '{secret_url}'",
            request=req,
            response=resp,
        )

    monkeypatch.setattr(WeatherService, "_fetch_from_owm", failing_http_status)
    caplog.set_level(logging.INFO)
    httpx_logger = logging.getLogger("httpx")
    assert httpx_logger.level >= logging.WARNING

    # Direct SanitizingLogFilter redacts any accidental secret URL in logs
    sanitized = sanitize_error_message(
        f"GET {secret_url} failed with token=abc123"
    )
    assert sentinel_key not in sanitized
    assert "api.openweathermap.org" not in sanitized
    assert "token=abc123" not in sanitized

    resp = client.post(f"/api/v1/farms/{farm_id}/assess", json={})
    assert resp.status_code == 201
    err_text = resp.json()["weatherSnapshot"]["error"] or ""
    assert "401" in err_text
    assert sentinel_key not in err_text
    assert "api.openweathermap.org" not in err_text
    assert "appid=" not in err_text
    assert sentinel_key not in resp.text
    assert sentinel_key not in caplog.text
    assert "api.openweathermap.org" not in caplog.text


def test_unpaired_farm_ignores_esp32_and_shows_simulated_or_manual(
    test_context,
) -> None:
    client, repo, _, monkeypatch = test_context
    monkeypatch.setenv("OPENWEATHER_API_KEY", "test-only-key")
    get_settings.cache_clear()

    def ok_owm(self, lat: float, lon: float, api_key: str):
        return (
            {"main": {"temp": 25.0, "humidity": 85.0}, "weather": [{"description": "clear"}]},
            {"list": [{"main": {"temp": 24.0, "humidity": 88.0}}]},
        )

    monkeypatch.setattr(WeatherService, "_fetch_from_owm", ok_owm)

    farm_id = client.post(
        "/api/v1/farms",
        json={
            "name": "No-Sensor Onion Plot",
            "crop": "onion",
            "sowingDate": "2026-10-15",
            "district": "Nashik",
            "latitude": 19.99,
            "longitude": 73.79,
        },
    ).json()["farmId"]
    assert repo.get_farm(farm_id)["pairedDeviceId"] is None

    # Orphaned/older esp32 reading alongside simulated reading
    repo.add_reading(
        farm_id,
        {
            "source": "esp32",
            "deviceId": "esp32-old",
            "soilMoisturePct": 99.0,
            "soilPh": None,
            "recordedAt": datetime.now(timezone.utc) - timedelta(minutes=1),
        },
    )
    assert (
        client.post(
            f"/api/v1/farms/{farm_id}/readings/simulated",
            json={"soilMoisturePct": 61.5},
        ).status_code
        == 201
    )

    latest = client.get(f"/api/v1/farms/{farm_id}/readings/latest")
    assert latest.status_code == 200
    assert latest.json()["moisture"]["source"] == "simulated"
    assert latest.json()["moisture"]["value"] == 61.5
    assert latest.json()["moisture"]["source"] != "esp32"

    # Even if ONLY an esp32 reading exists while unpaired, it must not show as active Sensor
    repo.readings[farm_id] = [repo.readings[farm_id][0]]
    latest_unpaired = client.get(f"/api/v1/farms/{farm_id}/readings/latest")
    assert latest_unpaired.json()["moisture"]["status"] == "unavailable"
    assert latest_unpaired.json()["moisture"]["source"] is None


class RecordingNotifier(NotificationSenderInterface):
    def __init__(self) -> None:
        self.sent: list[tuple[list[str], str, str]] = []

    def send_high_risk_push(
        self, tokens, farm: dict[str, Any], alert: dict[str, Any]
    ) -> int:
        clean = list(tokens)
        self.sent.append((clean, farm["farmId"], alert["diseaseId"]))
        return len(clean)


def test_scheduled_risk_checks_and_verified_only_fcm_push_with_24h_cooldown(
    test_context,
) -> None:
    client, repo, active_user, monkeypatch = test_context
    monkeypatch.setenv("OPENWEATHER_API_KEY", "test-only-key")
    get_settings.cache_clear()

    def ok_owm(self, lat: float, lon: float, api_key: str):
        return (
            {"main": {"temp": 25.0, "humidity": 88.0}, "weather": [{"description": "humid"}]},
            {"list": [{"main": {"temp": 24.0, "humidity": 90.0}}]},
        )

    monkeypatch.setattr(WeatherService, "_fetch_from_owm", ok_owm)

    # Register farmer FCM token via /users/me/sync
    assert (
        client.post(
            "/api/v1/users/me/sync",
            json={"language": "en", "fcmToken": "fcm-device-tok-1"},
        ).status_code
        == 200
    )

    active_farm_id = client.post(
        "/api/v1/farms",
        json={
            "name": "Active Nashik Onion",
            "crop": "onion",
            "sowingDate": "2026-10-15",
            "district": "Nashik",
            "latitude": 19.99,
            "longitude": 73.79,
        },
    ).json()["farmId"]
    inactive_farm_id = client.post(
        "/api/v1/farms",
        json={
            "name": "Inactive Pune Onion",
            "crop": "onion",
            "sowingDate": "2026-10-15",
            "district": "Pune",
            "latitude": 18.52,
            "longitude": 73.86,
        },
    ).json()["farmId"]
    repo.update_farm(inactive_farm_id, {"active": False})

    # Unverified High-risk rule -> 0 alerts and 0 FCM pushes
    repo.upsert_rule(
        "onion__purple_blotch",
        {
            "crop": "onion",
            "diseaseId": "purple_blotch",
            "names": {"en": "Purple Blotch"},
            "verified": False,
            "source": "",
            "parameters": [
                {
                    "key": "air_temp_c",
                    "label": {"en": "Air Temperature"},
                    "type": "numeric",
                    "unit": "°C",
                    "min": 21.0,
                    "max": 30.0,
                    "weight": 35.0,
                },
                {
                    "key": "air_humidity_pct",
                    "label": {"en": "Air Relative Humidity"},
                    "type": "numeric",
                    "unit": "%",
                    "min": 80.0,
                    "max": 100.0,
                    "weight": 65.0,
                },
            ],
        },
    )

    notifier = RecordingNotifier()
    first = run_scheduled_risk_checks(repo, notifier=notifier)
    assert first["farmsChecked"] == 1
    assert first["skippedInactive"] == 1
    assert first["assessmentsSaved"] == 1
    assert first["alertsTriggered"] == 0
    assert first["pushesSent"] == 0
    assert notifier.sent == []

    # Verify the rule and its parameters -> High-risk alert created and pushed once
    existing_rule = dict(repo.get_rule("onion__purple_blotch") or {})
    verified_params = [
        {**p, "verified": True, "source": "MPKV Verified Advisory"}
        for p in existing_rule.get("parameters", [])
    ]
    repo.upsert_rule(
        "onion__purple_blotch",
        {
            **existing_rule,
            "verified": True,
            "source": "MPKV Verified Advisory",
            "parameters": verified_params,
        },
    )
    second = run_scheduled_risk_checks(repo, notifier=notifier)
    assert second["farmsChecked"] == 1
    assert second["alertsTriggered"] == 1
    assert second["pushesSent"] == 1
    assert notifier.sent == [(["fcm-device-tok-1"], active_farm_id, "purple_blotch")]

    # Re-run within 24 hours -> deduplicated (0 new alerts, 0 new pushes)
    third = run_scheduled_risk_checks(repo, notifier=notifier)
    assert third["alertsTriggered"] == 0
    assert third["pushesSent"] == 0
    assert len(notifier.sent) == 1

    # Admin HTTP endpoint requires admin claim (farmer 403, admin 200)
    assert client.post("/api/v1/admin/run-scheduled-checks").status_code == 403
    active_user["user"] = AuthenticatedUser(uid="admin1", is_admin=True)
    admin_run = client.post("/api/v1/admin/run-scheduled-checks")
    assert admin_run.status_code == 200
    assert admin_run.json()["farmsChecked"] == 1

    # Admin rule update rejects partial rain_24h_mm (min/max without weight)
    bad_rule_resp = client.put(
        "/api/v1/admin/rules/onion__purple_blotch",
        json={
            **existing_rule,
            "parameters": [
                {
                    "key": "rain_24h_mm",
                    "type": "numeric",
                    "unit": "mm",
                    "min": 80,
                    "max": 90,
                    "weight": None,
                }
            ],
        },
    )
    assert bad_rule_resp.status_code == 422
    assert "partial configuration" in bad_rule_resp.json()["detail"].lower()


_REAL_FETCH_PAST_24H_RAIN = WeatherService._fetch_past_24h_rain


def test_open_meteo_24h_rain_sum_failure_and_partial_data(
    test_context,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Verify trailing-24h Open-Meteo rain sum, error -> None/missing, and partial data -> None/missing."""
    client, repo, _, monkeypatch = test_context
    monkeypatch.setenv("OPENWEATHER_API_KEY", "test-only-key")
    monkeypatch.setattr(WeatherService, "_fetch_past_24h_rain", _REAL_FETCH_PAST_24H_RAIN)
    get_settings.cache_clear()

    def seed_cotton_rain_rule() -> None:
        repo.upsert_rule(
            "cotton__bacterial_blight",
            {
                "crop": "cotton",
                "diseaseId": "bacterial_blight",
                "names": {"en": "Bacterial Blight"},
                "verified": False,
                "source": "",
                "parameters": [
                    {
                        "key": "air_temp_c",
                        "label": {"en": "Air Temperature"},
                        "type": "numeric",
                        "unit": "°C",
                        "min": 25.0,
                        "max": 35.0,
                        "weight": 50.0,
                    },
                    {
                        "key": "rain_24h_mm",
                        "label": {"en": "24h Rainfall"},
                        "type": "numeric",
                        "unit": "mm",
                        "min": 10.0,
                        "max": 30.0,
                        "weight": 50.0,
                    },
                ],
            },
        )

    seed_cotton_rain_rule()
    farm_id = client.post(
        "/api/v1/farms",
        json={
            "name": "Jalgaon Cotton",
            "crop": "cotton",
            "sowingDate": "2026-06-20",
            "district": "Jalgaon",
            "latitude": 21.01,
            "longitude": 75.56,
        },
    ).json()["farmId"]

    mode = {"open_meteo": "sum_24h"}
    open_meteo_calls = {"count": 0}

    def transport_handler(request: httpx.Request) -> httpx.Response:
        host = request.url.host
        if host == "api.openweathermap.org" and request.url.path.endswith("/weather"):
            # Even if OWM includes rain.1h=99.0, rain24hMm must come from Open-Meteo.
            return httpx.Response(
                200,
                json={
                    "main": {"temp": 30.0, "humidity": 82.0},
                    "rain": {"1h": 99.0},
                    "weather": [{"description": "moderate rain"}],
                },
            )
        if host == "api.openweathermap.org" and request.url.path.endswith("/forecast"):
            return httpx.Response(
                200,
                json={"list": [{"main": {"temp": 29.0, "humidity": 85.0}, "rain": {"3h": 4.0}}]},
            )
        if host == "api.open-meteo.com":
            open_meteo_calls["count"] += 1
            q = request.url.params
            assert q.get("hourly") == "rain"
            assert q.get("past_days") == "1"
            assert q.get("forecast_days") == "1"
            assert q.get("timezone") == "UTC"
            now_hour = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
            if mode["open_meteo"] == "sum_24h":
                # 48h window: earlier hours (10.0), trailing 24h ending at current UTC hour (18.6 mm),
                # PLUS future hours (> current UTC hour) containing 99.0 mm that MUST be excluded.
                start_hour = now_hour - timedelta(hours=35)
                times = [(start_hour + timedelta(hours=i)).strftime("%Y-%m-%dT%H:%M") for i in range(44)]
                rains = [10.0] * 12 + [0.5] * 12 + [1.05] * 12 + [99.0] * 8
                assert len(times) == len(rains)
                return httpx.Response(200, json={"hourly": {"time": times, "rain": rains}})
            if mode["open_meteo"] == "http_503":
                return httpx.Response(503, text="Upstream Open-Meteo down")
            if mode["open_meteo"] == "timeout":
                raise httpx.ReadTimeout("timed out", request=request)
            if mode["open_meteo"] == "too_few":
                times = [(now_hour - timedelta(hours=22 - i)).strftime("%Y-%m-%dT%H:%M") for i in range(23)]
                return httpx.Response(200, json={"hourly": {"time": times, "rain": [1.0] * 23}})
            if mode["open_meteo"] == "has_null":
                times = [(now_hour - timedelta(hours=23 - i)).strftime("%Y-%m-%dT%H:%M") for i in range(24)]
                return httpx.Response(
                    200, json={"hourly": {"time": times, "rain": [1.0] * 23 + [None]}}
                )
        raise AssertionError(f"Unexpected URL requested: {request.url}")

    mock_client = httpx.Client(transport=httpx.MockTransport(transport_handler))
    orig_init = WeatherService.__init__

    def patched_init(self, repo_arg, http_client=None):
        orig_init(self, repo_arg, http_client=http_client or mock_client)

    monkeypatch.setattr(WeatherService, "__init__", patched_init)

    # (a) Correct trailing-24h sum (18.6 mm) + cache reuse
    resp_ok = client.post(f"/api/v1/farms/{farm_id}/assess", json={})
    assert resp_ok.status_code == 201
    body_ok = resp_ok.json()
    assert body_ok["weatherSnapshot"]["rain24hMm"] == 18.6
    assert body_ok["weatherSnapshot"]["cached"] is False
    assert open_meteo_calls["count"] == 1
    assert body_ok["results"][0]["score"] == 100.0
    assert {m["key"]: m["actual_value"] for m in body_ok["results"][0]["matched"]} == {
        "air_temp_c": 30.0,
        "rain_24h_mm": 18.6,
    }

    # Immediate re-assess uses fresh cache (<30m) and does NOT call Open-Meteo again
    resp_cached = client.post(f"/api/v1/farms/{farm_id}/assess", json={})
    assert resp_cached.status_code == 201
    assert resp_cached.json()["weatherSnapshot"]["cached"] is True
    assert resp_cached.json()["weatherSnapshot"]["rain24hMm"] == 18.6
    assert open_meteo_calls["count"] == 1

    # (b) Open-Meteo HTTP error & timeout -> None (never 0.0) & rain_24h_mm marked missing, no URL leak
    caplog.set_level(logging.WARNING)
    for err_mode in ("http_503", "timeout"):
        repo.weather_cache.clear()
        mode["open_meteo"] = err_mode
        resp_err = client.post(f"/api/v1/farms/{farm_id}/assess", json={})
        assert resp_err.status_code == 201
        body_err = resp_err.json()
        assert body_err["weatherSnapshot"]["rain24hMm"] is None
        assert body_err["weatherSnapshot"]["tempC"] == 30.0
        res_err = body_err["results"][0]
        assert res_err["score"] == 100.0  # air_temp_c=50/50 matched; rain_24h_mm excluded
        assert [m["key"] for m in res_err["missing"]] == ["rain_24h_mm"]
        assert "api.open-meteo.com" not in caplog.text
        assert "api.open-meteo.com" not in resp_err.text

    # Confirm exceptions.py strips full Open-Meteo URLs as well
    om_sanitized = sanitize_error_message(
        "Failed GET https://api.open-meteo.com/v1/forecast?latitude=21.01&longitude=75.56"
    )
    assert "api.open-meteo.com" not in om_sanitized

    # (c) Partial Open-Meteo payloads (<24 hours or containing null) -> None / missing
    for partial_mode in ("too_few", "has_null"):
        repo.weather_cache.clear()
        mode["open_meteo"] = partial_mode
        resp_part = client.post(f"/api/v1/farms/{farm_id}/assess", json={})
        assert resp_part.status_code == 201
        body_part = resp_part.json()
        assert body_part["weatherSnapshot"]["rain24hMm"] is None
        res_part = body_part["results"][0]
        assert [m["key"] for m in res_part["missing"]] == ["rain_24h_mm"]


def test_compute_trailing_24h_rain_excludes_future_hours_and_stale_date_blocks() -> None:
    """Verify exact UTC window ending at current hour: future hours & yesterday-only blocks fail/exclude."""
    fixed_now = datetime(2026, 12, 9, 14, 38, tzinfo=timezone.utc)

    # 48-hour series (yesterday 00:00Z .. today 23:00Z):
    # - 2026-12-08T00..14 (15h): 5.0 each -> older than 24h, excluded
    # - 2026-12-08T15..2026-12-09T14 (24h): 0.25 each -> sum = 6.0 mm
    # - 2026-12-09T15..23 (9h future): 50.0 each -> future hours, MUST be excluded
    day_start = datetime(2026, 12, 8, 0, 0, tzinfo=timezone.utc)
    times = [(day_start + timedelta(hours=i)).strftime("%Y-%m-%dT%H:%M") for i in range(48)]
    rains = [5.0] * 15 + [0.25] * 24 + [50.0] * 9
    assert compute_trailing_24h_rain({"hourly": {"time": times, "rain": rains}}, now=fixed_now) == 6.0

    # Stale fixed yesterday block (ends 2026-12-08T23:00Z, 15 hours before fixed_now) -> None
    assert compute_trailing_24h_rain(
        {"hourly": {"time": times[:24], "rain": [1.0] * 24}},
        now=fixed_now,
    ) is None
