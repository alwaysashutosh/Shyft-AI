"""MongoDB document mapping and indexes for website_publications and published_sites."""

from datetime import datetime, timezone
from typing import Any, Optional
from uuid import uuid4

from pymongo.asynchronous.collection import AsyncCollection

from app.schemas.publishing import (
    PublicationSnapshotSummary,
    PublicationStatus,
    PublicSiteResponse,
    PublicSiteSeoMetadata,
)
from app.schemas.website import NavigationConfig, ThemeConfig, WebsitePage, WebsiteResponse

WEBSITE_PUBLICATIONS_COLLECTION = "website_publications"
PUBLISHED_SITES_COLLECTION = "published_sites"


def generate_snapshot_id() -> str:
    """Generate a unique immutable identifier for a published snapshot."""
    return f"pub_{uuid4().hex[:12]}"


def build_publication_record(
    *,
    website_id: str,
    business_id: str,
    slug: Optional[str],
    publication_status: PublicationStatus,
    current_snapshot_id: Optional[str] = None,
    published_version: Optional[int] = None,
    published_at: Optional[datetime] = None,
    unpublished_at: Optional[datetime] = None,
    archived_at: Optional[datetime] = None,
) -> dict[str, Any]:
    """Build or initialize a website_publications state document."""
    now = datetime.now(timezone.utc)
    doc: dict[str, Any] = {
        "website_id": website_id,
        "business_id": business_id,
        "publication_status": publication_status.value,
        "current_snapshot_id": current_snapshot_id,
        "published_version": published_version,
        "published_at": published_at,
        "unpublished_at": unpublished_at,
        "archived_at": archived_at,
        "created_at": now,
        "updated_at": now,
    }
    if slug is not None:
        doc["slug"] = slug
    return doc


def build_published_snapshot_document(
    *,
    snapshot_id: str,
    website: WebsiteResponse,
    slug: str,
    publication_number: int,
    published_at: datetime,
) -> dict[str, Any]:
    """Capture a deep-copied immutable specification snapshot for public serving."""
    home_page = website.pages[0] if website.pages else None
    seo_meta = PublicSiteSeoMetadata(
        website_name=website.website_name,
        website_description=website.website_description,
        page_title=home_page.title if home_page else website.website_name,
        seo_title=home_page.seo_title if home_page else website.website_name,
        seo_description=(
            home_page.seo_description
            if home_page
            else website.website_description[:240]
        ),
    )
    return {
        "_id": snapshot_id,
        "snapshot_id": snapshot_id,
        "website_id": website.website_id,
        "business_id": website.business_id,
        "slug": slug,
        "published_version": website.version,
        "publication_number": publication_number,
        "is_current": True,
        "published_at": published_at,
        "seo_metadata": seo_meta.model_dump(mode="json"),
        "website_snapshot": {
            "website_name": website.website_name,
            "website_description": website.website_description,
            "pages": [p.model_dump(mode="json") for p in website.pages],
            "theme": website.theme.model_dump(mode="json"),
            "navigation": website.navigation.model_dump(mode="json"),
        },
    }


def serialize_snapshot_summary(document: dict[str, Any]) -> PublicationSnapshotSummary:
    """Map a published_sites document to a lightweight publication history item."""
    return PublicationSnapshotSummary(
        snapshot_id=document["snapshot_id"],
        website_id=document["website_id"],
        publication_number=document["publication_number"],
        published_version=document["published_version"],
        slug=document["slug"],
        is_current=document.get("is_current", False),
        published_at=document["published_at"],
    )


def serialize_public_site_response(
    *,
    snapshot_doc: dict[str, Any],
    active_slug: str,
) -> PublicSiteResponse:
    """Convert an immutable published_sites snapshot into a public-only response."""
    snap = snapshot_doc["website_snapshot"]
    return PublicSiteResponse(
        slug=active_slug,
        website_name=snap["website_name"],
        website_description=snap["website_description"],
        published_version=snapshot_doc["published_version"],
        published_at=snapshot_doc["published_at"],
        pages=[WebsitePage(**p) for p in snap.get("pages", [])],
        theme=ThemeConfig(**snap["theme"]),
        navigation=NavigationConfig(**snap["navigation"]),
        seo=PublicSiteSeoMetadata(**snapshot_doc["seo_metadata"]),
    )


async def ensure_publishing_indexes(
    publications_collection: AsyncCollection,
    snapshots_collection: AsyncCollection,
) -> None:
    """Create unique indexes for website publications, slugs, and immutable snapshots."""
    await publications_collection.create_index("website_id", unique=True)
    await publications_collection.create_index(
        "slug",
        unique=True,
        partialFilterExpression={"slug": {"$type": "string"}},
    )
    await publications_collection.create_index(
        [("business_id", 1), ("publication_status", 1)]
    )

    await snapshots_collection.create_index("snapshot_id", unique=True)
    await snapshots_collection.create_index(
        [("website_id", 1), ("publication_number", -1)],
        unique=True,
    )
    await snapshots_collection.create_index([("website_id", 1), ("is_current", 1)])
