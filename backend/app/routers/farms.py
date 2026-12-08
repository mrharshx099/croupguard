"""Farm CRUD and ESP32 device pairing endpoints."""

import hmac
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status

from app.auth.firebase_auth import AuthenticatedUser, get_current_user, hash_device_key
from app.db.firestore_repo import DatabaseRepository
from app.dependencies import get_db_repo, get_owned_farm_or_403
from app.models.schemas import FarmCreateRequest, FarmUpdateRequest, PairDeviceRequest


router = APIRouter(prefix="/farms", tags=["farms"])


@router.get("")
def list_my_farms(
    user: AuthenticatedUser = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_db_repo),
) -> list[dict[str, Any]]:
    """List only farms owned by the authenticated farmer."""
    return repo.list_farms_for_owner(user.uid)


@router.post("", status_code=status.HTTP_201_CREATED)
def create_farm(
    body: FarmCreateRequest,
    user: AuthenticatedUser = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_db_repo),
) -> dict[str, Any]:
    """Create a new farm for the authenticated farmer."""
    npk = body.soil_npk.model_dump() if body.soil_npk else {"n": None, "p": None, "k": None}
    payload = {
        "name": body.name,
        "crop": body.crop,
        "sowingDate": body.sowing_date.isoformat(),
        "district": body.district,
        "latitude": body.latitude,
        "longitude": body.longitude,
        "soilNpk": npk,
    }
    return repo.create_farm(user.uid, payload)


@router.patch("/{farm_id}")
def update_farm(
    farm_id: str,
    body: FarmUpdateRequest,
    user: AuthenticatedUser = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_db_repo),
) -> dict[str, Any]:
    """Update crop, sowing date, location, or NPK for an owned farm."""
    get_owned_farm_or_403(repo, farm_id, user.uid, is_admin=user.is_admin)
    updates: dict[str, Any] = {}
    if body.name is not None:
        updates["name"] = body.name
    if body.crop is not None:
        updates["crop"] = body.crop
    if body.sowing_date is not None:
        updates["sowingDate"] = body.sowing_date.isoformat()
    if body.district is not None:
        updates["district"] = body.district
    if body.latitude is not None:
        updates["latitude"] = body.latitude
    if body.longitude is not None:
        updates["longitude"] = body.longitude
    if body.soil_npk is not None:
        updates["soilNpk"] = body.soil_npk.model_dump()
    if body.active is not None:
        updates["active"] = body.active

    if not updates:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No fields provided to update.",
        )
    return repo.update_farm(farm_id, updates)


@router.post("/{farm_id}/pair-device")
def pair_device(
    farm_id: str,
    body: PairDeviceRequest,
    user: AuthenticatedUser = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_db_repo),
) -> dict[str, str]:
    """Pair a provisioned ESP32 device to an owned farm using its secret key."""
    farm = get_owned_farm_or_403(repo, farm_id, user.uid, is_admin=user.is_admin)
    device = repo.get_device(body.device_id)
    if device is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Device ID not found. Provision it in Admin first.",
        )
    if device.get("status") != "active":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Device is revoked.",
        )

    expected_hash = device.get("apiKeyHash") or ""
    if not hmac.compare_digest(expected_hash, hash_device_key(body.device_key)):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid device key.",
        )

    existing_owner = device.get("ownerUid")
    if existing_owner and existing_owner != farm["ownerUid"] and not user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Device is already paired to another farmer.",
        )

    repo.pair_device(body.device_id, farm_id, farm["ownerUid"])
    return {"status": "paired", "farmId": farm_id, "deviceId": body.device_id}
