"""Leaf image upload and owner/admin-protected retrieval (no Firebase Storage)."""

from typing import Optional
import uuid

from fastapi import APIRouter, Depends, File, Form, HTTPException, Response, UploadFile, status

from app.auth.firebase_auth import AuthenticatedUser, get_current_user
from app.config import get_settings
from app.db.firestore_repo import DatabaseRepository
from app.dependencies import get_db_repo, get_image_store, get_owned_farm_or_403
from app.models.schemas import CropType, LeafAnalysisResponse
from app.storage.image_store import ImageStorageInterface


router = APIRouter(prefix="/farms", tags=["leaf-images"])

ALLOWED_CONTENT_TYPES = {
    "image/jpeg": ("image/jpeg", "jpg"),
    "image/jpg": ("image/jpeg", "jpg"),
    "image/png": ("image/png", "png"),
}


def detect_image_type_from_bytes(content: bytes) -> Optional[tuple[str, str]]:
    """Detect PNG (89 50 4E 47) or JPEG (FF D8 FF) from magic header bytes."""
    if content.startswith(b"\x89PNG"):
        return ("image/png", "png")
    if content.startswith(b"\xff\xd8\xff"):
        return ("image/jpeg", "jpg")
    return None


@router.post(
    "/{farm_id}/leaf-analyze",
    response_model=LeafAnalysisResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_and_analyze_leaf(
    farm_id: str,
    crop: CropType = Form(...),
    file: UploadFile = File(...),
    user: AuthenticatedUser = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_db_repo),
    image_store: ImageStorageInterface = Depends(get_image_store),
) -> LeafAnalysisResponse:
    """Save leaf image via ImageStorageInterface; ML inference attaches in Phase 6."""
    farm = get_owned_farm_or_403(repo, farm_id, user.uid, is_admin=user.is_admin)
    settings = get_settings()

    content = await file.read()
    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded image is empty.",
        )
    if len(content) > settings.max_leaf_image_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=f"Image exceeds max size of {settings.max_leaf_image_bytes} bytes.",
        )

    declared_type = (file.content_type or "").split(";")[0].strip().lower()
    declared = ALLOWED_CONTENT_TYPES.get(declared_type)
    detected = detect_image_type_from_bytes(content)

    # Reject only when NEITHER magic bytes NOR declared Content-Type match JPEG/PNG.
    if detected is None and declared is None:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Only JPEG and PNG leaf images are supported.",
        )

    resolved_content_type, ext = detected if detected is not None else declared  # type: ignore[misc]

    image_id = uuid.uuid4().hex[:16]
    storage_key = image_store.save(farm["ownerUid"], farm_id, image_id, content, ext)

    # Phase 6 will run trained CNN inference here. Never fake a diagnosis.
    analysis = {
        "accepted": False,
        "predictedLabel": None,
        "confidence": 0.0,
        "modelVersion": "untrained",
        "reason": "ml_model_not_trained_yet",
    }

    repo.save_leaf_image_meta(
        farm_id,
        image_id,
        {
            "ownerUid": farm["ownerUid"],
            "farmId": farm_id,
            "crop": crop,
            "storageBackend": image_store.backend_name,
            "storageKey": storage_key,
            "contentType": resolved_content_type,
            "sizeBytes": len(content),
            "analysis": analysis,
        },
    )

    return LeafAnalysisResponse(imageId=image_id, **analysis)


@router.get("/{farm_id}/leaf-images/{image_id}")
def get_leaf_image(
    farm_id: str,
    image_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_db_repo),
    image_store: ImageStorageInterface = Depends(get_image_store),
) -> Response:
    """Stream saved leaf image only to farm owner or admin."""
    get_owned_farm_or_403(repo, farm_id, user.uid, is_admin=user.is_admin)
    meta = repo.get_leaf_image_meta(farm_id, image_id)
    if meta is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Leaf image not found.",
        )

    try:
        raw_bytes = image_store.load(meta["storageKey"])
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Leaf image file missing from storage.",
        ) from exc

    return Response(content=raw_bytes, media_type=meta.get("contentType", "image/jpeg"))
