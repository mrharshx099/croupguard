"""User profile sync endpoints (Google Sign-In)."""

from fastapi import APIRouter, Depends

from app.auth.firebase_auth import AuthenticatedUser, get_current_user
from app.db.firestore_repo import DatabaseRepository
from app.dependencies import get_db_repo
from app.models.schemas import UserProfileResponse, UserSyncRequest


router = APIRouter(prefix="/users", tags=["users"])


@router.post("/me/sync", response_model=UserProfileResponse)
def sync_current_user(
    body: UserSyncRequest,
    user: AuthenticatedUser = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_db_repo),
) -> UserProfileResponse:
    """Create or update user profile after Google Sign-In."""
    doc = repo.upsert_user(
        uid=user.uid,
        email=user.email,
        display_name=user.display_name,
        photo_url=user.photo_url,
        language=body.language,
        fcm_token=body.fcm_token,
    )
    role = "admin" if user.is_admin else doc.get("role", "farmer")
    return UserProfileResponse(
        uid=user.uid,
        email=doc.get("email"),
        displayName=doc.get("displayName"),
        role=role,
        language=doc.get("language", "en"),
    )
