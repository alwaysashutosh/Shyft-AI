"""MongoDB document mapping and indexes for uploaded and ingested media assets."""

from datetime import datetime, timezone
from typing import Any, Literal, Optional
from uuid import uuid4

from pymongo.asynchronous.collection import AsyncCollection

from app.schemas.asset import AssetResponse, AssetSource

MEDIA_ASSETS_COLLECTION = "media_assets"

_DISALLOWED_METADATA_FRAGMENTS: tuple[str, ...] = (
    "url",
    "key",
    "secret",
    "token",
    "auth",
    "password",
    "raw_response",
    "headers",
)


def sanitize_generation_metadata(
    metadata: Optional[dict[str, Any]],
) -> Optional[dict[str, Any]]:
    """Strip ephemeral URLs, secrets, or sensitive provider fields from metadata."""
    if not isinstance(metadata, dict) or not metadata:
        return None
    cleaned: dict[str, Any] = {}
    for key, value in metadata.items():
        if not isinstance(key, str):
            continue
        lowered = key.lower()
        if any(fragment in lowered for fragment in _DISALLOWED_METADATA_FRAGMENTS):
            continue
        if isinstance(value, (str, int, float, bool)) or value is None:
            cleaned[key] = value
    return cleaned or None


def generate_asset_id() -> str:
    """Generate a URL-safe unique asset identifier."""
    return f"ast_{uuid4().hex[:12]}"


def build_asset_document(
    *,
    asset_id: str,
    business_id: str,
    website_id: Optional[str],
    filename: str,
    storage_filename: str,
    content_type: str,
    size_bytes: int,
    url: str,
    source: AssetSource = "upload",
    storage_provider: Literal["local", "gcs"] = "local",
    storage_key: Optional[str] = None,
    generation_job_id: Optional[str] = None,
    generation_metadata: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    """Build a MongoDB document storing verified media metadata."""
    resolved_key = storage_key or storage_filename
    return {
        "_id": asset_id,
        "asset_id": asset_id,
        "business_id": business_id,
        "website_id": website_id,
        "filename": filename,
        "storage_filename": storage_filename,
        "content_type": content_type,
        "size_bytes": size_bytes,
        "url": url,
        "source": source,
        "storage_provider": storage_provider,
        "storage_key": resolved_key,
        "generation_job_id": generation_job_id,
        "generation_metadata": sanitize_generation_metadata(generation_metadata),
        "created_at": datetime.now(timezone.utc),
    }


def serialize_asset_document(doc: dict[str, Any]) -> AssetResponse:
    """Map legacy or extended MongoDB asset documents to public AssetResponse."""
    raw_source = doc.get("source")
    source: AssetSource = raw_source if raw_source in {"upload", "kie_ai"} else "upload"
    storage_provider = str(doc.get("storage_provider") or "local")
    storage_key = doc.get("storage_key") or doc.get("storage_filename")

    return AssetResponse(
        asset_id=doc["asset_id"],
        business_id=doc["business_id"],
        website_id=doc.get("website_id"),
        filename=doc["filename"],
        content_type=doc["content_type"],
        size_bytes=doc["size_bytes"],
        url=doc["url"],
        created_at=doc["created_at"],
        source=source,
        storage_provider=storage_provider,
        storage_key=storage_key,
        generation_job_id=doc.get("generation_job_id"),
        generation_metadata=sanitize_generation_metadata(doc.get("generation_metadata")),
    )


async def ensure_asset_indexes(collection: AsyncCollection) -> None:
    """Ensure fast lookups by asset_id, business_id, and generation_job_id."""
    await collection.create_index("asset_id", unique=True)
    await collection.create_index([("business_id", 1), ("created_at", -1)])
    await collection.create_index(
        [("business_id", 1), ("generation_job_id", 1)],
        partialFilterExpression={"generation_job_id": {"$type": "string"}},
    )
