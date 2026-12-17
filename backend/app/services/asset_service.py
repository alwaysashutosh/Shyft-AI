"""Secure image asset validation, local storage, and MongoDB metadata service."""

import logging
from pathlib import Path
from typing import Any, Optional

from fastapi import UploadFile
from pymongo.asynchronous.collection import AsyncCollection
from pymongo.errors import PyMongoError

from app.core.config import get_settings
from app.core.exceptions import AppException
from app.database.mongodb import mongodb_manager
from app.models.asset import (
    MEDIA_ASSETS_COLLECTION,
    build_asset_document,
    generate_asset_id,
    serialize_asset_document,
)
from app.schemas.asset import AssetListResponse, AssetResponse, AssetSource
from app.services.business_service import BusinessService
from app.services.storage_backend import (
    AssetStorageBackend,
    AssetStorageNotFoundError,
    AssetStorageSecurityError,
    GCSAssetStorage,
    LocalDiskAssetStorage,
)

logger = logging.getLogger("shyft_studio.assets")

MAX_IMAGE_BYTES = 5 * 1024 * 1024  # 5 MB
UPLOADS_DIR = Path(__file__).resolve().parent.parent.parent / "uploads" / "assets"

ALLOWED_IMAGE_TYPES: dict[str, str] = {
    "image/png": "png",
    "image/jpeg": "jpg",
    "image/webp": "webp",
}


def _detect_image_format(data: bytes) -> Optional[str]:
    """Inspect magic bytes so spoofed MIME types or scripts cannot be uploaded."""
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


class AssetService:
    """Handles verified image uploads, metadata persistence, and retrieval."""

    _storage_override: Optional[AssetStorageBackend] = None
    _gcs_storage_cache: dict[tuple[str, str], GCSAssetStorage] = {}

    @classmethod
    def set_storage(cls, storage: Optional[AssetStorageBackend]) -> None:
        """Configure a custom storage backend (primarily for tests or future providers)."""
        cls._storage_override = storage

    @classmethod
    def get_storage(cls) -> AssetStorageBackend:
        """Return the active asset storage backend (GCS when configured, else local disk)."""
        if cls._storage_override is not None:
            return cls._storage_override

        settings = get_settings()
        if settings.is_gcs_configured:
            cache_key = (settings.GCS_BUCKET_NAME, settings.GCS_ASSET_PREFIX)
            cached = cls._gcs_storage_cache.get(cache_key)
            if cached is None:
                cached = GCSAssetStorage(
                    settings.GCS_BUCKET_NAME,
                    prefix=settings.GCS_ASSET_PREFIX,
                )
                cls._gcs_storage_cache[cache_key] = cached
            return cached

        return LocalDiskAssetStorage(UPLOADS_DIR)

    @staticmethod
    def _get_collection() -> AsyncCollection:
        if not mongodb_manager.is_configured or mongodb_manager.client is None:
            raise AppException(
                message="Database service is currently unavailable.",
                status_code=503,
                code="DATABASE_UNAVAILABLE",
            )
        return mongodb_manager.get_collection(MEDIA_ASSETS_COLLECTION)

    @classmethod
    async def upload_image(
        cls,
        *,
        file: UploadFile,
        business_id: str,
        website_id: Optional[str] = None,
    ) -> AssetResponse:
        await BusinessService.get_business_by_id(business_id)

        declared_type = (file.content_type or "").lower()
        if declared_type not in ALLOWED_IMAGE_TYPES:
            raise AppException(
                message="Unsupported image type. Please upload a PNG, JPG, or WEBP file.",
                status_code=422,
                code="UNSUPPORTED_FILE_TYPE",
            )

        raw_bytes = await file.read(MAX_IMAGE_BYTES + 1)
        if not raw_bytes:
            raise AppException(
                message="Uploaded image file is empty.",
                status_code=422,
                code="EMPTY_FILE",
            )
        if len(raw_bytes) > MAX_IMAGE_BYTES:
            raise AppException(
                message="Image file is too large. Maximum allowed size is 5 MB.",
                status_code=413,
                code="FILE_TOO_LARGE",
            )

        detected_type = _detect_image_format(raw_bytes)
        if detected_type not in ALLOWED_IMAGE_TYPES:
            raise AppException(
                message="The uploaded file does not appear to be a valid PNG, JPG, or WEBP image.",
                status_code=422,
                code="INVALID_IMAGE_CONTENT",
            )

        ext = ALLOWED_IMAGE_TYPES[detected_type]
        safe_original_name = Path(file.filename or f"image.{ext}").name[:120]

        return await cls._persist_validated_image_bytes(
            raw_bytes=raw_bytes,
            detected_type=detected_type,
            business_id=business_id,
            website_id=website_id,
            filename=safe_original_name,
            source="upload",
        )

    @classmethod
    async def _persist_validated_image_bytes(
        cls,
        *,
        raw_bytes: bytes,
        detected_type: str,
        business_id: str,
        website_id: Optional[str],
        filename: str,
        source: AssetSource,
        generation_job_id: Optional[str] = None,
        generation_metadata: Optional[dict[str, Any]] = None,
    ) -> AssetResponse:
        """Store validated image bytes atomically and persist MongoDB asset metadata."""
        ext = ALLOWED_IMAGE_TYPES[detected_type]
        asset_id = generate_asset_id()
        storage_filename = f"{asset_id}.{ext}"

        storage = cls.get_storage()
        stored = storage.save_bytes(
            storage_filename,
            raw_bytes,
            content_type=detected_type,
        )
        asset_url = f"/api/v1/assets/{asset_id}"

        document = build_asset_document(
            asset_id=asset_id,
            business_id=business_id,
            website_id=website_id,
            filename=filename,
            storage_filename=storage_filename,
            content_type=detected_type,
            size_bytes=stored.size_bytes,
            url=asset_url,
            source=source,
            storage_provider=stored.storage_provider,  # type: ignore[arg-type]
            storage_key=stored.storage_key,
            generation_job_id=generation_job_id,
            generation_metadata=generation_metadata,
        )

        collection = cls._get_collection()
        try:
            await collection.insert_one(document)
        except PyMongoError as exc:
            try:
                storage.delete(stored.storage_key)
            except AssetStorageSecurityError:
                pass
            logger.error("Failed persisting asset metadata: %s", exc.__class__.__name__)
            raise AppException(
                message="Unable to save image asset right now.",
                status_code=503,
                code="DATABASE_WRITE_FAILED",
            ) from exc
        except Exception:
            try:
                storage.delete(stored.storage_key)
            except AssetStorageSecurityError:
                pass
            raise

        logger.info("Stored %s image asset '%s' for business '%s'.", source, asset_id, business_id)
        return serialize_asset_document(document)

    @classmethod
    async def ingest_generated_image(
        cls,
        *,
        raw_bytes: bytes,
        business_id: str,
        website_id: Optional[str],
        generation_job_id: str,
        model_id: str,
        aspect_ratio: Optional[str] = None,
        prompt_summary: Optional[str] = None,
        max_bytes: Optional[int] = None,
    ) -> AssetResponse:
        """Validate and persist a KIE-generated image into business-scoped storage."""
        if not raw_bytes:
            raise AppException(
                message="Downloaded image content is empty.",
                status_code=422,
                code="EMPTY_FILE",
            )
        effective_limit = max_bytes or MAX_IMAGE_BYTES
        if len(raw_bytes) > effective_limit:
            raise AppException(
                message="Downloaded image exceeds allowed size limit.",
                status_code=413,
                code="FILE_TOO_LARGE",
            )

        detected_type = _detect_image_format(raw_bytes)
        if detected_type not in ALLOWED_IMAGE_TYPES:
            raise AppException(
                message="Downloaded file is not a valid PNG, JPG, or WEBP image.",
                status_code=422,
                code="INVALID_IMAGE_CONTENT",
            )

        ext = ALLOWED_IMAGE_TYPES[detected_type]
        safe_filename = f"generated-{generation_job_id}.{ext}"[:120]
        metadata: dict[str, Any] = {
            "model_id": model_id,
            "aspect_ratio": aspect_ratio,
            "prompt_summary": (prompt_summary or "")[:180] or None,
        }
        return await cls._persist_validated_image_bytes(
            raw_bytes=raw_bytes,
            detected_type=detected_type,
            business_id=business_id,
            website_id=website_id,
            filename=safe_filename,
            source="kie_ai",
            generation_job_id=generation_job_id,
            generation_metadata=metadata,
        )

    @classmethod
    async def _rollback_ingested_asset(
        cls,
        asset_id: str,
        *,
        business_id: str,
        storage_key: Optional[str] = None,
    ) -> None:
        """Best-effort internal cleanup when multi-asset job ingestion fails mid-flight."""
        collection = cls._get_collection()
        try:
            await collection.delete_one(
                {"asset_id": asset_id, "business_id": business_id, "source": "kie_ai"}
            )
        except PyMongoError:
            logger.warning("Failed removing rolled-back metadata for asset '%s'.", asset_id)

        if storage_key:
            try:
                cls.get_storage().delete(storage_key)
            except AssetStorageSecurityError:
                pass

    @classmethod
    async def get_business_asset(cls, asset_id: str, *, business_id: str) -> AssetResponse:
        """Retrieve a single asset strictly scoped to business_id."""
        collection = cls._get_collection()
        try:
            doc = await collection.find_one(
                {"asset_id": asset_id.strip(), "business_id": business_id.strip()}
            )
        except PyMongoError as exc:
            raise AppException(
                message="Unable to load image asset right now.",
                status_code=503,
                code="DATABASE_READ_FAILED",
            ) from exc

        if doc is None:
            raise AppException(
                message="Reference image asset was not found for this business.",
                status_code=404,
                code="ASSET_NOT_FOUND",
            )
        return serialize_asset_document(doc)

    @classmethod
    async def list_assets_by_ids(
        cls,
        asset_ids: list[str],
        *,
        business_id: str,
    ) -> list[AssetResponse]:
        """Load existing assets matching asset_ids and business_id."""
        if not asset_ids:
            return []
        collection = cls._get_collection()
        try:
            cursor = collection.find(
                {"asset_id": {"$in": list(asset_ids)}, "business_id": business_id.strip()}
            )
            docs = await cursor.to_list(length=len(asset_ids))
        except PyMongoError as exc:
            raise AppException(
                message="Unable to load image assets right now.",
                status_code=503,
                code="DATABASE_READ_FAILED",
            ) from exc
        by_id = {d["asset_id"]: serialize_asset_document(d) for d in docs}
        return [by_id[aid] for aid in asset_ids if aid in by_id]

    @classmethod
    async def list_assets_for_job(
        cls,
        generation_job_id: str,
        *,
        business_id: str,
    ) -> list[AssetResponse]:
        """Find previously persisted kie_ai assets for a job whose stored files still exist."""
        collection = cls._get_collection()
        try:
            cursor = collection.find(
                {
                    "business_id": business_id.strip(),
                    "generation_job_id": generation_job_id.strip(),
                    "source": "kie_ai",
                }
            )
            docs = await cursor.to_list(length=20)
        except PyMongoError as exc:
            raise AppException(
                message="Unable to reconcile job image assets right now.",
                status_code=503,
                code="DATABASE_READ_FAILED",
            ) from exc

        docs.sort(key=lambda d: d.get("created_at") or 0)
        storage = cls.get_storage()
        verified: list[AssetResponse] = []
        for doc in docs:
            storage_key = doc.get("storage_key") or doc.get("storage_filename")
            try:
                if storage_key and storage.exists(storage_key):
                    verified.append(serialize_asset_document(doc))
            except AssetStorageSecurityError:
                continue
        return verified

    @classmethod
    async def get_asset_file(cls, asset_id: str) -> tuple[Path, str, str]:
        collection = cls._get_collection()
        try:
            doc = await collection.find_one({"asset_id": asset_id.strip()})
        except PyMongoError as exc:
            raise AppException(
                message="Unable to load image asset right now.",
                status_code=503,
                code="DATABASE_READ_FAILED",
            ) from exc

        if doc is None:
            raise AppException(
                message="Image asset was not found.",
                status_code=404,
                code="ASSET_NOT_FOUND",
            )

        storage_key = doc.get("storage_key") or doc.get("storage_filename")
        storage = cls.get_storage()
        try:
            file_path = storage.resolve_path(storage_key)
        except (AssetStorageNotFoundError, AssetStorageSecurityError) as exc:
            raise AppException(
                message="Image file is unavailable.",
                status_code=404,
                code="ASSET_FILE_MISSING",
            ) from exc

        return file_path, doc["content_type"], doc["filename"]

    @classmethod
    async def get_asset_content(
        cls,
        asset_id: str,
    ) -> tuple[Optional[Path], Optional[bytes], str, str]:
        """Resolve either a local Path or raw bytes from object storage for GET delivery."""
        collection = cls._get_collection()
        try:
            doc = await collection.find_one({"asset_id": asset_id.strip()})
        except PyMongoError as exc:
            raise AppException(
                message="Unable to load image asset right now.",
                status_code=503,
                code="DATABASE_READ_FAILED",
            ) from exc

        if doc is None:
            raise AppException(
                message="Image asset was not found.",
                status_code=404,
                code="ASSET_NOT_FOUND",
            )

        storage_key = doc.get("storage_key") or doc.get("storage_filename")
        storage = cls.get_storage()
        try:
            if storage.provider_name == "local":
                file_path = storage.resolve_path(storage_key)
                return file_path, None, doc["content_type"], doc["filename"]
            raw_bytes = storage.read_bytes(storage_key)
            return None, raw_bytes, doc["content_type"], doc["filename"]
        except (AssetStorageNotFoundError, AssetStorageSecurityError) as exc:
            raise AppException(
                message="Image file is unavailable.",
                status_code=404,
                code="ASSET_FILE_MISSING",
            ) from exc

    @classmethod
    async def list_business_assets(cls, business_id: str) -> AssetListResponse:
        await BusinessService.get_business_by_id(business_id)
        collection = cls._get_collection()
        try:
            cursor = collection.find({"business_id": business_id}).sort("created_at", -1)
            docs = await cursor.to_list(length=50)
        except PyMongoError as exc:
            raise AppException(
                message="Unable to list uploaded assets right now.",
                status_code=503,
                code="DATABASE_READ_FAILED",
            ) from exc

        return AssetListResponse(
            business_id=business_id,
            assets=[serialize_asset_document(d) for d in docs],
        )
