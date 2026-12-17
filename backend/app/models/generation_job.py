"""MongoDB document mapping and indexes for asset_generation_jobs."""

from datetime import datetime, timezone
import re
from typing import Any, Optional
from uuid import uuid4

from pymongo.asynchronous.collection import AsyncCollection

from app.models.asset import sanitize_generation_metadata
from app.schemas.image_generation import (
    GenerationJobCreate,
    GenerationJobResponse,
    GenerationJobStatus,
)

ASSET_GENERATION_JOBS_COLLECTION = "asset_generation_jobs"

_BEARER_PATTERN = re.compile(r"Bearer\s+[A-Za-z0-9._\-]+", re.IGNORECASE)


def generate_job_id() -> str:
    """Generate a URL-safe unique asset generation job identifier."""
    return f"job_{uuid4().hex[:12]}"


def sanitize_error_message(message: Optional[str]) -> Optional[str]:
    """Redact potential credential substrings and clamp error message length."""
    if not isinstance(message, str):
        return None
    cleaned = _BEARER_PATTERN.sub("Bearer [REDACTED]", message).strip()
    if not cleaned:
        return None
    return cleaned[:300]


def build_generation_job_document(
    payload: GenerationJobCreate,
    *,
    job_id: Optional[str] = None,
) -> dict[str, Any]:
    """Build a new asset_generation_jobs MongoDB document using UTC timestamps."""
    resolved_job_id = job_id or generate_job_id()
    now = datetime.now(timezone.utc)
    return {
        "_id": resolved_job_id,
        "job_id": resolved_job_id,
        "business_id": payload.business_id,
        "website_id": payload.website_id,
        "image_role": payload.image_role,
        "idempotency_key": payload.idempotency_key,
        "provider": payload.provider,
        "model_id": payload.model_id,
        "prompt": payload.prompt,
        "negative_prompt": payload.negative_prompt,
        "aspect_ratio": payload.aspect_ratio,
        "status": payload.status.value,
        "provider_task_id": None,
        "estimated_credits": payload.estimated_credits,
        "actual_credits": None,
        "error_code": None,
        "error_message": None,
        "result_asset_ids": [],
        "created_at": now,
        "updated_at": now,
        "submitted_at": None,
        "completed_at": None,
        "expires_at": payload.expires_at,
        "last_provider_poll_at": None,
        "metadata": sanitize_generation_metadata(payload.metadata) or {},
    }


def serialize_generation_job_document(doc: dict[str, Any]) -> GenerationJobResponse:
    """Map an asset_generation_jobs document into a safe GenerationJobResponse."""
    asset_ids = list(doc.get("result_asset_ids") or [])
    return GenerationJobResponse(
        job_id=doc["job_id"],
        business_id=doc["business_id"],
        website_id=doc.get("website_id"),
        image_role=doc.get("image_role"),
        idempotency_key=doc["idempotency_key"],
        provider=doc.get("provider", "kie_ai"),
        model_id=doc["model_id"],
        prompt=doc["prompt"],
        negative_prompt=doc.get("negative_prompt"),
        aspect_ratio=doc["aspect_ratio"],
        status=GenerationJobStatus(doc["status"]),
        provider_task_id=doc.get("provider_task_id"),
        estimated_credits=doc.get("estimated_credits"),
        actual_credits=doc.get("actual_credits"),
        error_code=doc.get("error_code"),
        error_message=sanitize_error_message(doc.get("error_message")),
        result_asset_ids=asset_ids,
        asset_urls=[f"/api/v1/assets/{aid}" for aid in asset_ids],
        created_at=doc["created_at"],
        updated_at=doc["updated_at"],
        submitted_at=doc.get("submitted_at"),
        completed_at=doc.get("completed_at"),
        expires_at=doc.get("expires_at"),
        last_provider_poll_at=doc.get("last_provider_poll_at"),
        metadata=sanitize_generation_metadata(doc.get("metadata")) or {},
    )


async def ensure_generation_job_indexes(collection: AsyncCollection) -> None:
    """Create indexes for job lookup, business-scoped idempotency, history, and provider tasks."""
    await collection.create_index("job_id", unique=True)
    await collection.create_index([("business_id", 1), ("idempotency_key", 1)], unique=True)
    await collection.create_index([("business_id", 1), ("created_at", -1)])
    await collection.create_index(
        "provider_task_id",
        unique=True,
        partialFilterExpression={"provider_task_id": {"$type": "string"}},
    )
    await collection.create_index(
        [("website_id", 1), ("image_role", 1)],
        unique=True,
        partialFilterExpression={
            "website_id": {"$type": "string"},
            "image_role": {"$type": "string"},
        },
    )
