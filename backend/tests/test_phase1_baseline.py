"""Phase 1 baseline tests: health endpoint, image store contract, and schema checks."""

from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.main import app
from app.models.schemas import SensorIngestRequest
from app.storage.image_store import LocalImageStore


client = TestClient(app)


def test_health_endpoint() -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["service"] == "cropguard-api"


def test_local_image_store_roundtrip(tmp_path: Path) -> None:
    store = LocalImageStore(tmp_path)
    assert store.backend_name == "local"

    key = store.save("user1", "farm1", "img1", b"fake-jpeg-bytes", "jpg")
    assert key == "user1/farm1/img1.jpg"
    assert store.load(key) == b"fake-jpeg-bytes"

    store.delete(key)
    with pytest.raises(FileNotFoundError):
        store.load(key)


def test_sensor_ingest_rejects_out_of_range_and_unsynced_ntp() -> None:
    # Valid NTP-synced moisture-only ESP32 payload
    valid = SensorIngestRequest.model_validate(
        {
            "soilMoisturePct": 55.0,
            "recordedAt": "2026-12-08T08:30:00Z",
        }
    )
    assert valid.soil_moisture_pct == 55.0

    # Rejects soilPh on ESP32 sensor ingest (pH is manual only)
    with pytest.raises(ValidationError):
        SensorIngestRequest.model_validate(
            {
                "soilMoisturePct": 55.0,
                "soilPh": 6.5,
                "recordedAt": "2026-12-08T08:30:00Z",
            }
        )

    # Rejects airTempC / airHumidityPct (sensors are soil moisture only)
    with pytest.raises(ValidationError):
        SensorIngestRequest.model_validate(
            {
                "airTempC": 28.5,
                "soilMoisturePct": 55.0,
                "recordedAt": "2026-12-08T08:30:00Z",
            }
        )

    # Rejects out-of-range soilMoisturePct > 100
    with pytest.raises(ValidationError):
        SensorIngestRequest.model_validate(
            {
                "soilMoisturePct": 115.0,
                "recordedAt": "2026-12-08T08:30:00Z",
            }
        )

    # Rejects unsynced 1970 epoch timestamp
    with pytest.raises(ValidationError):
        SensorIngestRequest.model_validate(
            {
                "soilMoisturePct": 50.0,
                "recordedAt": "1970-01-01T00:01:00Z",
            }
        )


def test_emulator_mode_uses_anonymous_credentials_without_adc(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import firebase_admin
    from google.auth.credentials import AnonymousCredentials
    from app.db import firebase_app

    for name in list(firebase_admin._apps.keys()):  # noqa: SLF001
        firebase_admin.delete_app(firebase_admin._apps[name])  # noqa: SLF001

    monkeypatch.setenv("FIRESTORE_EMULATOR_HOST", "127.0.0.1:8080")
    monkeypatch.delenv("GOOGLE_APPLICATION_CREDENTIALS", raising=False)
    monkeypatch.setenv("FIREBASE_PROJECT_ID", "demo-cropguard")

    try:
        fb_app = firebase_app.get_firebase_app()
        assert isinstance(fb_app.credential.get_credential(), AnonymousCredentials)
        fs_client = firebase_app.get_firestore_client()
        assert fs_client.project == "demo-cropguard"
    finally:
        for name in list(firebase_admin._apps.keys()):  # noqa: SLF001
            firebase_admin.delete_app(firebase_admin._apps[name])  # noqa: SLF001


def test_cors_restricts_localhost_to_development_mode(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from fastapi.testclient import TestClient
    from app.config import get_settings
    from app.main import create_app

    listed_origins = (
        "https://cropguard-6f5d3.web.app",
        "https://cropguard-6f5d3.firebaseapp.com",
        "https://cropguard-6f5d3-admin.web.app",
        "https://cropguard-6f5d3-admin.firebaseapp.com",
    )

    # 1. Production mode: only the 4 listed origins are allowed; localhost is rejected.
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("CORS_ALLOWED_ORIGINS", ",".join(listed_origins))
    get_settings.cache_clear()
    try:
        prod_client = TestClient(create_app())
        for origin in listed_origins:
            resp = prod_client.options(
                "/api/v1/health",
                headers={
                    "Origin": origin,
                    "Access-Control-Request-Method": "GET",
                },
            )
            assert resp.status_code == 200
            assert resp.headers.get("access-control-allow-origin") == origin

        for blocked in (
            "http://localhost:8080",
            "http://127.0.0.1:8080",
            "https://evil.example.com",
        ):
            resp = prod_client.options(
                "/api/v1/health",
                headers={
                    "Origin": blocked,
                    "Access-Control-Request-Method": "GET",
                },
            )
            assert resp.status_code == 400
            assert resp.headers.get("access-control-allow-origin") is None

        # 2. Development mode: localhost and listed origins are allowed.
        monkeypatch.setenv("APP_ENV", "development")
        get_settings.cache_clear()
        dev_client = TestClient(create_app())
        for origin in (*listed_origins, "http://localhost:8080", "http://127.0.0.1:8080"):
            resp = dev_client.options(
                "/api/v1/health",
                headers={
                    "Origin": origin,
                    "Access-Control-Request-Method": "GET",
                    "Access-Control-Request-Private-Network": "true",
                },
            )
            assert resp.status_code == 200
            assert resp.headers.get("access-control-allow-origin") == origin
            assert resp.headers.get("access-control-allow-private-network") == "true"

        evil = dev_client.options(
            "/api/v1/health",
            headers={"Origin": "https://evil.example.com", "Access-Control-Request-Method": "GET"},
        )
        assert evil.status_code == 400
    finally:
        get_settings.cache_clear()


def test_get_firebase_app_is_thread_safe(monkeypatch: pytest.MonkeyPatch) -> None:
    from concurrent.futures import ThreadPoolExecutor
    import firebase_admin
    from app.db import firebase_app

    for name in list(firebase_admin._apps.keys()):  # noqa: SLF001
        firebase_admin.delete_app(firebase_admin._apps[name])  # noqa: SLF001

    monkeypatch.setenv("FIRESTORE_EMULATOR_HOST", "127.0.0.1:8080")
    monkeypatch.delenv("GOOGLE_APPLICATION_CREDENTIALS", raising=False)
    monkeypatch.setenv("FIREBASE_PROJECT_ID", "demo-cropguard")

    try:
        with ThreadPoolExecutor(max_workers=8) as pool:
            apps = list(pool.map(lambda _: firebase_app.get_firebase_app(), range(8)))
        assert len({id(a) for a in apps}) == 1
    finally:
        for name in list(firebase_admin._apps.keys()):  # noqa: SLF001
            firebase_admin.delete_app(firebase_admin._apps[name])  # noqa: SLF001
