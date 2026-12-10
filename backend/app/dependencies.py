"""FastAPI dependency providers."""

from functools import lru_cache

from fastapi import HTTPException, status

from app.config import get_settings
from app.core.exceptions import MissingConfigurationError
from app.db.firestore_repo import DatabaseRepository, FirestoreRepository
from app.services.leaf_inference import LeafInferenceService
from app.storage.image_store import ImageStorageInterface, LocalImageStore


def get_db_repo() -> DatabaseRepository:
    """Provide active DatabaseRepository (raises 503 if Firebase is unconfigured)."""
    try:
        return FirestoreRepository()
    except MissingConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc


def get_image_store() -> ImageStorageInterface:
    """Provide configured ImageStorageInterface backend."""
    settings = get_settings()
    if settings.image_storage_backend == "local":
        return LocalImageStore(settings.local_image_storage_dir)
    raise HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail=f"Unsupported image storage backend: {settings.image_storage_backend}",
    )


@lru_cache
def _cached_leaf_inference(model_dir_override: str) -> LeafInferenceService:
    return LeafInferenceService(
        model_dir=model_dir_override or None,
        env_override=model_dir_override,
    )


def get_leaf_inference_service() -> LeafInferenceService:
    """Provide configured LeafInferenceService (returns 'Coming soon' if files absent)."""
    return _cached_leaf_inference(get_settings().leaf_model_dir)


def get_owned_farm_or_403(
    repo: DatabaseRepository,
    farm_id: str,
    uid: str,
    is_admin: bool = False,
) -> dict:
    """Fetch a farm and enforce owner-only access (or admin override)."""
    farm = repo.get_farm(farm_id)
    if farm is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Farm not found.",
        )
    if farm.get("ownerUid") != uid and not is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to access this farm.",
        )
    return farm
