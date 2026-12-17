"""Reusable storage abstraction for verified media assets."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
import os
from pathlib import Path
import tempfile
from typing import Any, Optional


class AssetStorageError(Exception):
    """Base error raised by asset storage backends."""


class AssetStorageSecurityError(AssetStorageError):
    """Raised when a storage key violates path or containment rules."""


class AssetStorageNotFoundError(AssetStorageError):
    """Raised when a requested asset object does not exist in storage."""


@dataclass(frozen=True)
class StoredObject:
    """Metadata describing an object persisted by a storage backend."""

    storage_key: str
    storage_provider: str
    size_bytes: int
    content_type: Optional[str] = None


class AssetStorageBackend(ABC):
    """Abstract storage interface allowing local disk now and cloud object storage later."""

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Return stable identifier for this storage backend (e.g., 'local')."""

    @abstractmethod
    def save_bytes(
        self,
        storage_key: str,
        data: bytes,
        *,
        content_type: Optional[str] = None,
    ) -> StoredObject:
        """Persist raw bytes at storage_key and return stored object metadata."""

    @abstractmethod
    def read_bytes(self, storage_key: str) -> bytes:
        """Read and return raw bytes for an existing stored asset."""

    @abstractmethod
    def resolve_path(self, storage_key: str) -> Path:
        """Resolve a safe local filesystem path when supported by the backend."""

    @abstractmethod
    def exists(self, storage_key: str) -> bool:
        """Return True if an object exists at storage_key."""

    @abstractmethod
    def delete(self, storage_key: str) -> bool:
        """Delete an object at storage_key if present; return True if deleted."""


class LocalDiskAssetStorage(AssetStorageBackend):
    """Local filesystem storage rooted inside a fixed directory with traversal guards."""

    def __init__(self, root_dir: Path) -> None:
        self._root_dir = Path(root_dir)

    @property
    def provider_name(self) -> str:
        return "local"

    @property
    def root_dir(self) -> Path:
        return self._root_dir

    def _resolve_safe_path(self, storage_key: str) -> Path:
        """Validate storage_key and guarantee the resolved path stays strictly inside root_dir."""
        parts = _validate_relative_storage_key(storage_key)

        resolved_root = self._root_dir.resolve()
        candidate = resolved_root.joinpath(*parts).resolve()
        if candidate == resolved_root or not candidate.is_relative_to(resolved_root):
            raise AssetStorageSecurityError("Asset storage path escapes configured root directory.")

        return candidate

    def save_bytes(
        self,
        storage_key: str,
        data: bytes,
        *,
        content_type: Optional[str] = None,
    ) -> StoredObject:
        target_path = self._resolve_safe_path(storage_key)
        target_path.parent.mkdir(parents=True, exist_ok=True)

        tmp_path: Optional[Path] = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="wb",
                dir=target_path.parent,
                prefix=".tmp_",
                suffix=".part",
                delete=False,
            ) as tmp_file:
                tmp_path = Path(tmp_file.name)
                tmp_file.write(data)
                tmp_file.flush()
                os.fsync(tmp_file.fileno())
            os.replace(tmp_path, target_path)
            tmp_path = None
        finally:
            if tmp_path is not None:
                tmp_path.unlink(missing_ok=True)

        canonical_key = target_path.relative_to(self._root_dir.resolve()).as_posix()
        return StoredObject(
            storage_key=canonical_key,
            storage_provider=self.provider_name,
            size_bytes=len(data),
            content_type=content_type,
        )

    def resolve_path(self, storage_key: str) -> Path:
        target_path = self._resolve_safe_path(storage_key)
        if not target_path.is_file():
            raise AssetStorageNotFoundError("Stored asset file is missing.")
        return target_path

    def read_bytes(self, storage_key: str) -> bytes:
        target_path = self.resolve_path(storage_key)
        return target_path.read_bytes()

    def exists(self, storage_key: str) -> bool:
        target_path = self._resolve_safe_path(storage_key)
        return target_path.is_file()

    def delete(self, storage_key: str) -> bool:
        target_path = self._resolve_safe_path(storage_key)
        if not target_path.is_file():
            return False
        target_path.unlink(missing_ok=True)
        return True


def _validate_relative_storage_key(storage_key: str) -> list[str]:
    """Validate and split a relative storage key without allowing path traversal."""
    if not storage_key or not isinstance(storage_key, str) or "\x00" in storage_key:
        raise AssetStorageSecurityError("Invalid asset storage key.")

    normalized = storage_key.strip().replace("\\", "/")
    if not normalized or normalized.startswith("/") or ":" in normalized:
        raise AssetStorageSecurityError("Asset storage key must be a relative path.")

    parts = [part for part in normalized.split("/") if part]
    if not parts or any(part in {".", ".."} for part in parts):
        raise AssetStorageSecurityError("Asset storage key contains disallowed path segments.")
    return parts


class GCSAssetStorage(AssetStorageBackend):
    """Google Cloud Storage backend using a private bucket and key traversal validation."""

    def __init__(
        self,
        bucket_name: str,
        *,
        prefix: str = "assets",
        client: Optional[Any] = None,
    ) -> None:
        cleaned_bucket = (bucket_name or "").strip()
        if not cleaned_bucket:
            raise ValueError("GCS_BUCKET_NAME is required for GCSAssetStorage.")

        cleaned_prefix = (prefix or "").strip().strip("/").replace("\\", "/")
        if cleaned_prefix:
            prefix_parts = _validate_relative_storage_key(cleaned_prefix)
            self._prefix = "/".join(prefix_parts)
        else:
            self._prefix = ""

        self._bucket_name = cleaned_bucket
        if client is None:
            from google.cloud import storage  # Lazy import so local dev stays lightweight

            client = storage.Client()
        self._client = client
        self._bucket = self._client.bucket(self._bucket_name)

    @property
    def provider_name(self) -> str:
        return "gcs"

    def _resolve_object_names(self, storage_key: str) -> tuple[str, str]:
        """Return (canonical_storage_key, full_gcs_object_name) safely."""
        parts = _validate_relative_storage_key(storage_key)
        canonical_key = "/".join(parts)
        if self._prefix and not (parts[0] == self._prefix and len(parts) > 1):
            object_name = f"{self._prefix}/{canonical_key}"
        else:
            object_name = canonical_key
        return canonical_key, object_name

    def save_bytes(
        self,
        storage_key: str,
        data: bytes,
        *,
        content_type: Optional[str] = None,
    ) -> StoredObject:
        canonical_key, object_name = self._resolve_object_names(storage_key)
        blob = self._bucket.blob(object_name)
        blob.upload_from_string(
            data,
            content_type=content_type or "application/octet-stream",
        )
        return StoredObject(
            storage_key=canonical_key,
            storage_provider=self.provider_name,
            size_bytes=len(data),
            content_type=content_type,
        )

    def resolve_path(self, storage_key: str) -> Path:
        raise AssetStorageNotFoundError("GCS assets are not stored on local filesystem.")

    def read_bytes(self, storage_key: str) -> bytes:
        _, object_name = self._resolve_object_names(storage_key)
        blob = self._bucket.blob(object_name)
        try:
            from google.api_core.exceptions import NotFound
        except ImportError:
            NotFound = None  # type: ignore[assignment,misc]

        try:
            if not blob.exists():
                raise AssetStorageNotFoundError("Stored asset file is missing.")
            return blob.download_as_bytes()
        except Exception as exc:
            if isinstance(exc, AssetStorageNotFoundError):
                raise
            if NotFound is not None and isinstance(exc, NotFound):
                raise AssetStorageNotFoundError("Stored asset file is missing.") from exc
            raise

    def exists(self, storage_key: str) -> bool:
        _, object_name = self._resolve_object_names(storage_key)
        return bool(self._bucket.blob(object_name).exists())

    def delete(self, storage_key: str) -> bool:
        _, object_name = self._resolve_object_names(storage_key)
        blob = self._bucket.blob(object_name)
        if not blob.exists():
            return False
        blob.delete()
        return True
