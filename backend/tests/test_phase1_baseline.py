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
    # Valid NTP-synced soil-only payload
    valid = SensorIngestRequest.model_validate(
        {
            "soilMoisturePct": 55.0,
            "soilPh": 6.5,
            "recordedAt": "2026-12-08T08:30:00Z",
        }
    )
    assert valid.soil_ph == 6.5
    assert valid.soil_moisture_pct == 55.0

    # Rejects airTempC / airHumidityPct (sensors are soil-only)
    with pytest.raises(ValidationError):
        SensorIngestRequest.model_validate(
            {
                "airTempC": 28.5,
                "soilMoisturePct": 55.0,
                "recordedAt": "2026-12-08T08:30:00Z",
            }
        )

    # Rejects pH > 14
    with pytest.raises(ValidationError):
        SensorIngestRequest.model_validate(
            {
                "soilPh": 15.2,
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
