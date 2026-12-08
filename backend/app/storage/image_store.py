"""Abstract interface and local-disk implementation for leaf image storage.

Leaf images are uploaded to and served from FastAPI (with Firebase owner/admin
access checks) instead of Firebase Storage so the project stays on the Firebase
free Spark plan while remaining easy to migrate to S3 or GCS later.
"""

from abc import ABC, abstractmethod
from pathlib import Path


class ImageStorageInterface(ABC):
    """Storage backend contract for saving, reading, and deleting leaf images."""

    @property
    @abstractmethod
    def backend_name(self) -> str:
        """Identifier of the storage backend (e.g., 'local', 's3')."""

    @abstractmethod
    def save(
        self,
        uid: str,
        farm_id: str,
        image_id: str,
        content: bytes,
        extension: str,
    ) -> str:
        """Persist image bytes and return an opaque storage key."""

    @abstractmethod
    def load(self, storage_key: str) -> bytes:
        """Load raw image bytes for the given storage key."""

    @abstractmethod
    def delete(self, storage_key: str) -> None:
        """Remove an image if it exists."""


class LocalImageStore(ImageStorageInterface):
    """Stores leaf images on the backend's local filesystem."""

    def __init__(self, base_dir: str | Path) -> None:
        self._base_dir = Path(base_dir).resolve()
        self._base_dir.mkdir(parents=True, exist_ok=True)

    @property
    def backend_name(self) -> str:
        return "local"

    def _safe_resolve(self, storage_key: str) -> Path:
        """Prevent path traversal outside base_dir."""
        candidate = (self._base_dir / storage_key).resolve()
        if self._base_dir not in candidate.parents:
            raise ValueError("Invalid storage key path.")
        return candidate

    def save(
        self,
        uid: str,
        farm_id: str,
        image_id: str,
        content: bytes,
        extension: str,
    ) -> str:
        clean_ext = extension.lower().lstrip(".")
        if clean_ext not in {"jpg", "jpeg", "png"}:
            raise ValueError(f"Unsupported image extension: {extension}")

        storage_key = f"{uid}/{farm_id}/{image_id}.{clean_ext}"
        target_path = self._safe_resolve(storage_key)
        target_path.parent.mkdir(parents=True, exist_ok=True)
        target_path.write_bytes(content)
        return storage_key

    def load(self, storage_key: str) -> bytes:
        target_path = self._safe_resolve(storage_key)
        if not target_path.is_file():
            raise FileNotFoundError(f"Image not found for key: {storage_key}")
        return target_path.read_bytes()

    def delete(self, storage_key: str) -> None:
        target_path = self._safe_resolve(storage_key)
        if target_path.is_file():
            target_path.unlink()
