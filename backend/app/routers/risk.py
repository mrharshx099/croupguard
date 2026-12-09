"""Risk assessment, history, and alert endpoints."""

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.auth.firebase_auth import AuthenticatedUser, get_current_user
from app.core.exceptions import MissingConfigurationError
from app.db.firestore_repo import DatabaseRepository
from app.dependencies import get_db_repo, get_owned_farm_or_403
from app.models.schemas import AssessRiskRequest
from app.services.assessment_service import evaluate_and_save_farm_assessment


router = APIRouter(prefix="/farms", tags=["risk"])


@router.post("/{farm_id}/assess", status_code=status.HTTP_201_CREATED)
def run_risk_assessment(
    farm_id: str,
    body: AssessRiskRequest,
    user: AuthenticatedUser = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_db_repo),
) -> dict[str, Any]:
    """Combine live weather, latest sensor/manual reading, NPK, pests, stage, and rules."""
    farm = get_owned_farm_or_403(repo, farm_id, user.uid, is_admin=user.is_admin)
    try:
        return evaluate_and_save_farm_assessment(
            repo,
            farm,
            insect_reports=body.insect_reports,
            leaf_image_id=body.leaf_image_id,
            triggered_by="manual",
        )
    except MissingConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc


@router.get("/{farm_id}/assessments")
def list_assessments(
    farm_id: str,
    limit: int = Query(default=20, ge=1, le=100),
    user: AuthenticatedUser = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_db_repo),
) -> list[dict[str, Any]]:
    """Fetch chronological assessment history for a farm."""
    get_owned_farm_or_403(repo, farm_id, user.uid, is_admin=user.is_admin)
    return repo.list_assessments(farm_id, limit=limit)


@router.get("/{farm_id}/alerts")
def list_alerts(
    farm_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_db_repo),
) -> list[dict[str, Any]]:
    """Fetch verified High-risk alerts for a farm."""
    get_owned_farm_or_403(repo, farm_id, user.uid, is_admin=user.is_admin)
    return repo.list_alerts(farm_id)


@router.patch("/{farm_id}/alerts/{alert_id}/read")
def mark_alert_read(
    farm_id: str,
    alert_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_db_repo),
) -> dict[str, str]:
    """Mark a farm alert as read."""
    get_owned_farm_or_403(repo, farm_id, user.uid, is_admin=user.is_admin)
    if not repo.mark_alert_read(farm_id, alert_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Alert not found.",
        )
    return {"status": "read"}
