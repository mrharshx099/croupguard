"""Admin overview, analytics, and ESP32 device provisioning endpoints."""

import secrets
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status

from app.auth.firebase_auth import AuthenticatedUser, hash_device_key, require_admin
from app.db.firestore_repo import DatabaseRepository
from app.dependencies import get_db_repo
from app.models.schemas import DeviceCreateRequest


router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/overview")
def admin_overview(
    admin_user: AuthenticatedUser = Depends(require_admin),
    repo: DatabaseRepository = Depends(get_db_repo),
) -> dict[str, Any]:
    """Summary metrics for the Admin dashboard."""
    _ = admin_user
    farms = repo.list_all_farms()
    devices = repo.list_devices()
    active_devices = [d for d in devices if d.get("status") == "active"]
    return {
        "totalFarms": len(farms),
        "totalDevices": len(devices),
        "activeDevices": len(active_devices),
    }


@router.get("/analytics")
def admin_analytics(
    admin_user: AuthenticatedUser = Depends(require_admin),
    repo: DatabaseRepository = Depends(get_db_repo),
) -> dict[str, Any]:
    """Breakdown of farms by crop and district."""
    _ = admin_user
    farms = repo.list_all_farms()
    by_crop: dict[str, int] = {}
    by_district: dict[str, int] = {}
    for farm in farms:
        crop = farm.get("crop", "unknown")
        district = farm.get("district", "unknown")
        by_crop[crop] = by_crop.get(crop, 0) + 1
        by_district[district] = by_district.get(district, 0) + 1
    return {"byCrop": by_crop, "byDistrict": by_district}


@router.get("/devices")
def list_devices(
    admin_user: AuthenticatedUser = Depends(require_admin),
    repo: DatabaseRepository = Depends(get_db_repo),
) -> list[dict[str, Any]]:
    """List provisioned ESP32 devices (apiKeyHash stripped)."""
    _ = admin_user
    return repo.list_devices()


@router.post("/devices", status_code=status.HTTP_201_CREATED)
def provision_device(
    body: DeviceCreateRequest,
    admin_user: AuthenticatedUser = Depends(require_admin),
    repo: DatabaseRepository = Depends(get_db_repo),
) -> dict[str, Any]:
    """Provision a new ESP32 device and return its raw secret key once."""
    _ = admin_user
    if repo.get_device(body.device_id) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Device ID already exists.",
        )

    raw_key = secrets.token_urlsafe(24)
    device = repo.create_device(body.device_id, hash_device_key(raw_key))
    return {**device, "deviceKey": raw_key}


@router.post("/devices/{device_id}/revoke")
def revoke_device(
    device_id: str,
    admin_user: AuthenticatedUser = Depends(require_admin),
    repo: DatabaseRepository = Depends(get_db_repo),
) -> dict[str, str]:
    """Revoke an ESP32 device key immediately."""
    _ = admin_user
    if not repo.revoke_device(device_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Device not found.",
        )
    return {"status": "revoked", "deviceId": device_id}
