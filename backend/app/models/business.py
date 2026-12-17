"""MongoDB document mapping and index setup for the businesses collection."""

from datetime import datetime, timezone
from typing import Any, Optional
from uuid import uuid4

from pymongo.asynchronous.collection import AsyncCollection

from app.schemas.business import BusinessCreate, OnboardingStatus

BUSINESSES_COLLECTION = "businesses"


def generate_business_id() -> str:
    """Generate a URL-safe unique business identifier."""
    return f"biz_{uuid4().hex[:12]}"


def build_business_document(
    payload: BusinessCreate,
    *,
    owner_user_id: Optional[str] = None,
) -> dict[str, Any]:
    """Convert a validated BusinessCreate schema into a MongoDB document."""
    now = datetime.now(timezone.utc)
    return {
        "business_id": generate_business_id(),
        "owner_user_id": owner_user_id,
        "business_name": payload.business_name,
        "category": payload.category.value,
        "description": payload.description,
        "location": payload.location.model_dump(),
        "primary_goal": payload.primary_goal.value,
        "contact": payload.contact.model_dump(),
        "onboarding_status": OnboardingStatus.COMPLETED.value,
        "created_at": now,
        "updated_at": now,
    }


def serialize_business_document(document: dict[str, Any]) -> dict[str, Any]:
    """Strip internal MongoDB fields before returning to API callers."""
    return {
        "business_id": document["business_id"],
        "owner_user_id": document.get("owner_user_id"),
        "business_name": document["business_name"],
        "category": document["category"],
        "description": document["description"],
        "location": document["location"],
        "primary_goal": document["primary_goal"],
        "contact": document["contact"],
        "onboarding_status": document["onboarding_status"],
        "created_at": document["created_at"],
        "updated_at": document["updated_at"],
    }


async def ensure_business_indexes(collection: AsyncCollection) -> None:
    """Ensure unique index exists on business_id and owner lookup index."""
    await collection.create_index("business_id", unique=True)
    await collection.create_index([("owner_user_id", 1), ("created_at", -1)])
