"""Soil sensor ingestion (ESP32, manual, and simulated) endpoints.

Sensors provide ONLY soil moisture (%) and soil pH (0-14).
Temperature, humidity, and rainfall always come from the OpenWeatherMap API.
"""

from datetime import datetime, timezone
from typing import Any, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, status

from app.auth.firebase_auth import (
    AuthenticatedDevice,
    AuthenticatedUser,
    get_authenticated_device,
    get_current_user,
)
from app.config import get_settings
from app.db.firestore_repo import DatabaseRepository
from app.dependencies import get_db_repo, get_owned_farm_or_403
from app.models.schemas import (
    ManualReadingRequest,
    SensorIngestRequest,
    SimulatedReadingRequest,
    SoilOnlyReadingBase,
)
from app.services.soil_service import resolve_latest_soil_state


router = APIRouter(tags=["sensors"])

SoilReadingSource = Literal["esp32", "manual", "simulated"]


def store_soil_reading(
    repo: DatabaseRepository,
    farm_id: str,
    payload: SoilOnlyReadingBase | SensorIngestRequest,
    source: SoilReadingSource,
    recorded_at: datetime,
    device_id: Optional[str] = None,
) -> dict[str, Any]:
    """Shared ingestion path for ESP32 (moisture-only), manual, and simulated soil readings."""
    soil_moisture = payload.soil_moisture_pct
    soil_ph = getattr(payload, "soil_ph", None)
    if soil_moisture is None and soil_ph is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Provide at least one of soilMoisturePct or soilPh.",
        )

    reading = repo.add_reading(
        farm_id,
        {
            "source": source,
            "deviceId": device_id,
            "soilMoisturePct": soil_moisture,
            "soilPh": soil_ph,
            "recordedAt": recorded_at,
        },
    )
    return {
        "readingId": reading["readingId"],
        "farmId": farm_id,
        "source": source,
        "recordedAt": recorded_at.isoformat(),
    }


@router.post("/sensors/ingest", status_code=status.HTTP_201_CREATED)
def ingest_esp32_reading(
    body: SensorIngestRequest,
    device: AuthenticatedDevice = Depends(get_authenticated_device),
    repo: DatabaseRepository = Depends(get_db_repo),
) -> dict[str, Any]:
    """Accept validated, NTP-timestamped soil readings from a paired ESP32."""
    result = store_soil_reading(
        repo=repo,
        farm_id=device.farm_id,
        payload=body,
        source="esp32",
        recorded_at=body.recorded_at,
        device_id=device.device_id,
    )
    repo.update_device_seen(device.device_id, body.recorded_at, ntp_synced=True)
    return result


@router.post("/farms/{farm_id}/readings/manual", status_code=status.HTTP_201_CREATED)
def add_manual_reading(
    farm_id: str,
    body: ManualReadingRequest,
    user: AuthenticatedUser = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_db_repo),
) -> dict[str, Any]:
    """Store manual soil moisture/pH reading entered by the farmer."""
    get_owned_farm_or_403(repo, farm_id, user.uid, is_admin=user.is_admin)
    return store_soil_reading(
        repo=repo,
        farm_id=farm_id,
        payload=body,
        source="manual",
        recorded_at=datetime.now(timezone.utc),
    )


@router.post("/farms/{farm_id}/readings/simulated", status_code=status.HTTP_201_CREATED)
def add_simulated_reading(
    farm_id: str,
    body: SimulatedReadingRequest,
    user: AuthenticatedUser = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_db_repo),
) -> dict[str, Any]:
    """Store a simulated soil reading through the shared soil ingest interface."""
    get_owned_farm_or_403(repo, farm_id, user.uid, is_admin=user.is_admin)
    return store_soil_reading(
        repo=repo,
        farm_id=farm_id,
        payload=body,
        source="simulated",
        recorded_at=datetime.now(timezone.utc),
    )


@router.get("/farms/{farm_id}/readings/latest")
def get_latest_reading(
    farm_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_db_repo),
) -> dict[str, Any]:
    """Return latest merged soil moisture (24h TTL) and soil pH (30d TTL) state."""
    farm = get_owned_farm_or_403(repo, farm_id, user.uid, is_admin=user.is_admin)
    settings = get_settings()
    state = resolve_latest_soil_state(
        repo,
        farm_id,
        moisture_max_hours=settings.soil_max_stale_hours,
        ph_max_days=settings.soil_ph_max_stale_days,
        allow_esp32=bool(farm.get("pairedDeviceId")),
    )
    latest = state["latestReading"]
    if latest is None:
        return {
            "moisture": state["moisture"],
            "ph": state["ph"],
            "reading": None,
            "ageMinutes": None,
            "expired": False,
        }

    # If all present parameters have expired, mark summary expired=True.
    present_statuses = [
        m["status"] for m in (state["moisture"], state["ph"]) if m["status"] != "unavailable"
    ]
    all_expired = bool(present_statuses) and all(s == "expired" for s in present_statuses)
    return {
        "moisture": state["moisture"],
        "ph": state["ph"],
        "reading": latest,
        "ageMinutes": state["latestAgeMinutes"],
        "expired": all_expired,
    }
