"""Disease rules endpoints for farmers (read) and admins (update)."""

from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.auth.firebase_auth import AuthenticatedUser, get_current_user, require_admin
from app.db.firestore_repo import DatabaseRepository
from app.dependencies import get_db_repo
from app.engine.csv_rules import validate_rule_document
from app.models.schemas import CropType


router = APIRouter(tags=["rules"])


@router.get("/rules")
def list_disease_rules(
    crop: Optional[CropType] = Query(default=None),
    user: AuthenticatedUser = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_db_repo),
) -> list[dict[str, Any]]:
    """Return disease rules (includes verified flag and source citation)."""
    _ = user  # Authenticated access enforced by dependency
    return repo.list_rules(crop=crop)


@router.put("/admin/rules/{rule_id}")
def upsert_disease_rule(
    rule_id: str,
    body: dict[str, Any],
    admin_user: AuthenticatedUser = Depends(require_admin),
    repo: DatabaseRepository = Depends(get_db_repo),
) -> dict[str, Any]:
    """Admin-only update of disease rule ranges, weights, sources, and verified status."""
    verified = bool(body.get("verified", False))
    source = (body.get("source") or "").strip()
    if verified and not source:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Verified rules must include a non-empty source citation.",
        )

    param_errors = validate_rule_document({"ruleId": rule_id, **body})
    if param_errors:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="; ".join(param_errors),
        )

    payload = {
        **body,
        "updatedByUid": admin_user.uid,
    }
    return repo.upsert_rule(rule_id, payload)
