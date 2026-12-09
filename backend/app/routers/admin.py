"""Admin overview, analytics, and ESP32 device provisioning endpoints."""

import secrets
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status

from app.auth.firebase_auth import AuthenticatedUser, hash_device_key, require_admin
from app.db.firestore_repo import DatabaseRepository
from app.dependencies import get_db_repo
from app.models.schemas import DeviceCreateRequest
from app.services.assessment_service import run_scheduled_risk_checks


router = APIRouter(prefix="/admin", tags=["admin"])


def _empty_risk_bucket() -> dict[str, int]:
    return {
        "high": 0,
        "medium": 0,
        "low": 0,
        "insufficient_data": 0,
        "unassessed": 0,
        "total": 0,
    }


@router.get("/overview")
def admin_overview(
    admin_user: AuthenticatedUser = Depends(require_admin),
    repo: DatabaseRepository = Depends(get_db_repo),
) -> dict[str, Any]:
    """Summary metrics, per-farm latest risk status, and device counts for Admin UI."""
    _ = admin_user
    farms = repo.list_all_farms()
    devices = repo.list_devices()
    active_devices = [d for d in devices if d.get("status") == "active"]

    risk_counts = _empty_risk_bucket()
    farm_rows: list[dict[str, Any]] = []
    for farm in farms:
        latest = repo.list_assessments(farm["farmId"], limit=1)
        level = latest[0].get("highestLevel", "unassessed") if latest else "unassessed"
        last_assessed_at = latest[0].get("createdAt") if latest else None
        if level not in risk_counts:
            level = "unassessed"
        risk_counts[level] += 1
        risk_counts["total"] += 1
        farm_rows.append(
            {
                "farmId": farm["farmId"],
                "name": farm.get("name", ""),
                "crop": farm.get("crop", "unknown"),
                "district": farm.get("district", "unknown"),
                "ownerUid": farm.get("ownerUid", ""),
                "pairedDeviceId": farm.get("pairedDeviceId"),
                "active": bool(farm.get("active", True)),
                "latestHighestLevel": level,
                "lastAssessedAt": last_assessed_at,
            }
        )

    return {
        "totalFarms": len(farms),
        "totalDevices": len(devices),
        "activeDevices": len(active_devices),
        "riskCounts": risk_counts,
        "farms": farm_rows,
    }


@router.get("/analytics")
def admin_analytics(
    admin_user: AuthenticatedUser = Depends(require_admin),
    repo: DatabaseRepository = Depends(get_db_repo),
) -> dict[str, Any]:
    """Breakdown of farms and latest risk levels by crop and district."""
    _ = admin_user
    farms = repo.list_all_farms()
    by_crop: dict[str, int] = {}
    by_district: dict[str, int] = {}
    risk_by_crop: dict[str, dict[str, int]] = {}
    risk_by_district: dict[str, dict[str, int]] = {}

    for farm in farms:
        crop = farm.get("crop", "unknown")
        district = farm.get("district", "unknown")
        latest = repo.list_assessments(farm["farmId"], limit=1)
        level = latest[0].get("highestLevel", "unassessed") if latest else "unassessed"

        by_crop[crop] = by_crop.get(crop, 0) + 1
        by_district[district] = by_district.get(district, 0) + 1

        crop_bucket = risk_by_crop.setdefault(crop, _empty_risk_bucket())
        crop_bucket[level if level in crop_bucket else "unassessed"] += 1
        crop_bucket["total"] += 1

        dist_bucket = risk_by_district.setdefault(district, _empty_risk_bucket())
        dist_bucket[level if level in dist_bucket else "unassessed"] += 1
        dist_bucket["total"] += 1

    return {
        "byCrop": by_crop,
        "byDistrict": by_district,
        "riskByCrop": risk_by_crop,
        "riskByDistrict": risk_by_district,
    }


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


@router.post("/run-scheduled-checks")
def trigger_scheduled_checks(
    admin_user: AuthenticatedUser = Depends(require_admin),
    repo: DatabaseRepository = Depends(get_db_repo),
) -> dict[str, int]:
    """Admin endpoint to trigger the periodic risk check across all active farms."""
    _ = admin_user
    return run_scheduled_risk_checks(repo)
