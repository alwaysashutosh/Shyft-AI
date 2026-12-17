"""MongoDB document mapping and versioning indexes for the websites collection."""

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from pymongo.asynchronous.collection import AsyncCollection

from app.schemas.website import (
    GenerationStatus,
    NavigationConfig,
    ThemeConfig,
    WebsiteGenerationMetadata,
    WebsitePage,
    WebsiteResponse,
    WebsiteVersionSummary,
)
from app.services.design_system import resolve_design_summary_from_existing

WEBSITES_COLLECTION = "websites"


def generate_website_id() -> str:
    """Generate a URL-safe stable website identifier shared across versions."""
    return f"web_{uuid4().hex[:12]}"


def build_website_version_document(
    *,
    website_id: str,
    business_id: str,
    profile_id: str,
    profile_version: int,
    profile_version_id: str,
    website_name: str,
    website_description: str,
    version: int,
    pages: list[WebsitePage],
    theme: ThemeConfig,
    navigation: NavigationConfig,
    generation_metadata: WebsiteGenerationMetadata,
) -> dict[str, Any]:
    """Build a versioned MongoDB document for the websites collection."""
    now = datetime.now(timezone.utc)
    return {
        "_id": f"{website_id}_v{version}",
        "website_id": website_id,
        "business_id": business_id,
        "profile_id": profile_id,
        "profile_version": profile_version,
        "profile_version_id": profile_version_id,
        "website_name": website_name,
        "website_description": website_description,
        "generation_status": GenerationStatus.GENERATED.value,
        "version": version,
        "is_latest": True,
        "pages": [p.model_dump(mode="json") for p in pages],
        "theme": theme.model_dump(mode="json"),
        "navigation": navigation.model_dump(mode="json"),
        "generation_metadata": generation_metadata.model_dump(mode="json"),
        "created_at": now,
        "updated_at": now,
    }


def serialize_website_document(document: dict[str, Any]) -> WebsiteResponse:
    """Map a MongoDB websites document into a WebsiteResponse (backward compatible)."""
    pages = [WebsitePage(**p) for p in document.get("pages", [])]
    theme = ThemeConfig(**document["theme"])
    metadata = WebsiteGenerationMetadata(**document["generation_metadata"])

    if metadata.design_summary is None:
        metadata = metadata.model_copy(
            update={
                "design_summary": resolve_design_summary_from_existing(
                    theme=theme,
                    pages=pages,
                    category=metadata.category,
                )
            }
        )

    return WebsiteResponse(
        website_id=document["website_id"],
        business_id=document["business_id"],
        profile_id=document["profile_id"],
        profile_version=document["profile_version"],
        profile_version_id=document["profile_version_id"],
        website_name=document["website_name"],
        website_description=document["website_description"],
        generation_status=GenerationStatus(document["generation_status"]),
        version=document["version"],
        is_latest=document.get("is_latest", True),
        pages=pages,
        theme=theme,
        navigation=NavigationConfig(**document["navigation"]),
        generation_metadata=metadata,
        created_at=document["created_at"],
        updated_at=document["updated_at"],
    )


def serialize_website_summary(document: dict[str, Any]) -> WebsiteVersionSummary:
    """Map a MongoDB websites document into a lightweight version summary."""
    meta = document["generation_metadata"]
    version = document["version"]
    website_id = document["website_id"]
    return WebsiteVersionSummary(
        version_id=document.get("_id") or f"{website_id}_v{version}",
        website_id=website_id,
        business_id=document["business_id"],
        profile_version_id=document["profile_version_id"],
        profile_version=document["profile_version"],
        website_name=document["website_name"],
        generation_status=GenerationStatus(document["generation_status"]),
        version=version,
        is_latest=document.get("is_latest", True),
        page_count=meta["page_count"],
        section_count=meta["section_count"],
        theme_preset=meta["theme_preset"],
        save_source=meta.get("save_source", "generated"),
        change_summary=meta.get("change_summary"),
        created_at=document["created_at"],
        updated_at=document["updated_at"],
    )


async def ensure_website_indexes(collection: AsyncCollection) -> None:
    """Ensure unique (website_id, version) and fast latest-version lookups."""
    await collection.create_index([("website_id", 1), ("version", -1)], unique=True)
    await collection.create_index([("business_id", 1), ("is_latest", 1)])
    await collection.create_index([("website_id", 1), ("is_latest", 1)])
