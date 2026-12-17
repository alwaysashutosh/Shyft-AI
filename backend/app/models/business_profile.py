"""MongoDB document mapping and versioning indexes for business_profiles."""

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from pymongo.asynchronous.collection import AsyncCollection

from app.schemas.business_profile import (
    BusinessProfileData,
    BusinessProfileResponse,
    ProfileCompleteness,
    ProfileConflict,
    ProfileSourceMetadata,
)

BUSINESS_PROFILES_COLLECTION = "business_profiles"


def generate_profile_id() -> str:
    """Generate a stable profile identifier shared across versions of a business."""
    return f"prof_{uuid4().hex[:12]}"


def build_profile_version_document(
    *,
    profile_id: str,
    business_id: str,
    version: int,
    is_confirmed: bool,
    profile: BusinessProfileData,
    source_metadata: ProfileSourceMetadata,
    conflicts: list[ProfileConflict],
    completeness: ProfileCompleteness,
) -> dict[str, Any]:
    """Create a versioned MongoDB document for the business_profiles collection."""
    now = datetime.now(timezone.utc)
    return {
        "_id": f"{profile_id}_v{version}",
        "profile_id": profile_id,
        "business_id": business_id,
        "version": version,
        "is_latest": True,
        "is_confirmed": is_confirmed,
        "profile": profile.model_dump(mode="json"),
        "source_metadata": source_metadata.model_dump(mode="json"),
        "missing_fields": list(completeness.missing_required_fields),
        "conflicts": [c.model_dump(mode="json") for c in conflicts],
        "completeness": completeness.model_dump(mode="json"),
        "is_ready_for_generation": completeness.is_ready_for_generation,
        "created_at": now,
        "updated_at": now,
    }


def serialize_profile_document(document: dict[str, Any]) -> BusinessProfileResponse:
    """Convert a MongoDB business_profiles document into BusinessProfileResponse."""
    return BusinessProfileResponse(
        profile_id=document["profile_id"],
        business_id=document["business_id"],
        version=document["version"],
        is_latest=document.get("is_latest", True),
        is_confirmed=document.get("is_confirmed", False),
        profile=BusinessProfileData(**document["profile"]),
        source_metadata=ProfileSourceMetadata(**document["source_metadata"]),
        missing_fields=document.get("missing_fields", []),
        conflicts=[ProfileConflict(**c) for c in document.get("conflicts", [])],
        completeness=ProfileCompleteness(**document["completeness"]),
        is_ready_for_generation=document.get("is_ready_for_generation", False),
        created_at=document["created_at"],
        updated_at=document["updated_at"],
    )


async def ensure_business_profile_indexes(collection: AsyncCollection) -> None:
    """Ensure unique (business_id, version) and fast latest-version lookup indexes."""
    await collection.create_index([("business_id", 1), ("version", -1)], unique=True)
    await collection.create_index([("business_id", 1), ("is_latest", 1)])
