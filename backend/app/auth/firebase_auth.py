"""Firebase ID token verification, admin role check, and ESP32 device key auth."""

import hashlib
import hmac
from dataclasses import dataclass
from typing import Optional

from fastapi import Depends, Header, HTTPException, status
from firebase_admin import auth as firebase_auth

from app.core.exceptions import MissingConfigurationError
from app.db.firebase_app import get_firebase_app, get_firestore_client


@dataclass(frozen=True)
class AuthenticatedUser:
    """Identity extracted from a verified Firebase ID token."""

    uid: str
    email: Optional[str] = None
    display_name: Optional[str] = None
    photo_url: Optional[str] = None
    is_admin: bool = False


@dataclass(frozen=True)
class AuthenticatedDevice:
    """Identity extracted from verified ESP32 per-device headers."""

    device_id: str
    farm_id: str
    owner_uid: Optional[str] = None


def hash_device_key(raw_key: str) -> str:
    """Hash raw device key using SHA-256 for storage in Firestore."""
    return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()


def verify_id_token_string(id_token: str) -> AuthenticatedUser:
    """Verify a Firebase ID token and return AuthenticatedUser."""
    try:
        app = get_firebase_app()
    except MissingConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc

    try:
        decoded = firebase_auth.verify_id_token(id_token, app=app)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired Firebase ID token.",
        ) from exc

    return AuthenticatedUser(
        uid=decoded["uid"],
        email=decoded.get("email"),
        display_name=decoded.get("name"),
        photo_url=decoded.get("picture"),
        is_admin=bool(decoded.get("admin", False)),
    )


def get_current_user(
    authorization: Optional[str] = Header(default=None),
) -> AuthenticatedUser:
    """Extract and verify Bearer Firebase ID token from Authorization header."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing Bearer authorization header.",
        )
    token = authorization.removeprefix("Bearer ").strip()
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Empty Bearer token.",
        )
    return verify_id_token_string(token)


def require_admin(
    user: AuthenticatedUser = Depends(get_current_user),
) -> AuthenticatedUser:
    """Restrict endpoint to users carrying the custom claim `admin: true`."""
    if not user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin role claim required.",
        )
    return user


def get_authenticated_device(
    x_device_id: Optional[str] = Header(default=None, alias="X-Device-Id"),
    x_device_key: Optional[str] = Header(default=None, alias="X-Device-Key"),
) -> AuthenticatedDevice:
    """Authenticate an ESP32 device via per-device ID and SHA-256 hashed key."""
    if not x_device_id or not x_device_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="X-Device-Id and X-Device-Key headers are required.",
        )

    try:
        db = get_firestore_client()
    except MissingConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc

    doc = db.collection("devices").document(x_device_id).get()
    if not doc.exists:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unknown device ID.",
        )

    data = doc.to_dict() or {}
    if data.get("status") != "active":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Device has been revoked or is inactive.",
        )

    expected_hash = data.get("apiKeyHash") or ""
    actual_hash = hash_device_key(x_device_key)
    if not expected_hash or not hmac.compare_digest(expected_hash, actual_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid device key.",
        )

    farm_id = data.get("farmId")
    if not farm_id:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Device is not paired to any farm yet.",
        )

    return AuthenticatedDevice(
        device_id=x_device_id,
        farm_id=farm_id,
        owner_uid=data.get("ownerUid"),
    )
