"""Sensor ingestion (ESP32) and manual reading endpoints."""

from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, status

from app.auth.firebase_auth import (
    AuthenticatedDevice,
    AuthenticatedUser,
    get_authenticated_device,
    get_current_user,
)
from app.db.firestore_repo import DatabaseRepository
from app.dependencies import get_db_repo, get_owned_farm_or_403
from app.models.schemas import ManualReadingRequest, SensorIngestRequest


router = APIRouter(tags=["sensors"])


@router.post("/sensors/ingest", status_code=status.HTTP_201_CREATED)
def ingest_esp32_reading(
    body: SensorIngestRequest,
    device: AuthenticatedDevice = Depends(get_authenticated_device),
    repo: DatabaseRepository = Depends(get_db_repo),
) -> dict[str, Any]:
    """Accept validated, NTP-timestamped readings from a paired ESP32 device."""
    reading = repo.add_reading(
        device.farm_id,
        {
            "source": "esp32",
            "deviceId": device.device_id,
            "airTempC": body.air_temp_c,
            "airHumidityPct": body.air_humidity_pct,
            "soilMoisturePct": body.soil_moisture_pct,
            "soilPh": body.soil_ph,
            "recordedAt": body.recorded_at,
        },
    )
    repo.update_device_seen(device.device_id, body.recorded_at, ntp_synced=True)
    return {
        "readingId": reading["readingId"],
        "farmId": device.farm_id,
        "recordedAt": body.recorded_at.isoformat(),
    }


@router.post("/farms/{farm_id}/readings/manual", status_code=status.HTTP_201_CREATED)
def add_manual_reading(
    farm_id: str,
    body: ManualReadingRequest,
    user: AuthenticatedUser = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_db_repo),
) -> dict[str, Any]:
    """Store manual soil/air reading entered by the farmer."""
    get_owned_farm_or_403(repo, farm_id, user.uid, is_admin=user.is_admin)
    now = datetime.now(timezone.utc)
    reading = repo.add_reading(
        farm_id,
        {
            "source": "manual",
            "deviceId": None,
            "airTempC": body.air_temp_c,
            "airHumidityPct": body.air_humidity_pct,
            "soilMoisturePct": body.soil_moisture_pct,
            "soilPh": body.soil_ph,
            "recordedAt": now,
        },
    )
    return {
        "readingId": reading["readingId"],
        "farmId": farm_id,
        "recordedAt": now.isoformat(),
    }


@router.get("/farms/{farm_id}/readings/latest")
def get_latest_reading(
    farm_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_db_repo),
) -> dict[str, Any]:
    """Return latest reading and how old it is, or null if none exists."""
    get_owned_farm_or_403(repo, farm_id, user.uid, is_admin=user.is_admin)
    latest = repo.get_latest_reading(farm_id)
    if latest is None:
        return {"reading": None}

    recorded_at = latest.get("recordedAt")
    age_minutes = None
    if isinstance(recorded_at, datetime):
        rec_utc = (
            recorded_at.replace(tzinfo=timezone.utc)
            if recorded_at.tzinfo is None
            else recorded_at.astimezone(timezone.utc)
        )
        age_minutes = round((datetime.now(timezone.utc) - rec_utc).total_seconds() / 60.0, 1)

    return {"reading": latest, "ageMinutes": age_minutes}
