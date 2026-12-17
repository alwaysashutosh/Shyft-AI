"""Pydantic schemas for website publishing, snapshots, slugs, public delivery, and dashboard."""

from datetime import datetime
from enum import Enum
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.website import NavigationConfig, ThemeConfig, ThemePalette, ThemePreset, WebsitePage


class PublicationStatus(str, Enum):
    """Distinct publication states for a generated website."""

    DRAFT = "draft"
    PUBLISHED = "published"
    UNPUBLISHED = "unpublished"
    ARCHIVED = "archived"


class PublishWebsiteRequest(BaseModel):
    """POST /api/v1/websites/{website_id}/publish payload."""

    model_config = ConfigDict(str_strip_whitespace=True)

    version: Optional[int] = Field(default=None, ge=1)
    slug: Optional[str] = Field(default=None, min_length=2, max_length=72)
    confirm_publish: bool = True
    business_id: Optional[str] = Field(default=None, min_length=3, max_length=64)


class ScopedWebsiteActionRequest(BaseModel):
    """Optional scope verification payload for unpublish/archive actions."""

    model_config = ConfigDict(str_strip_whitespace=True)

    business_id: Optional[str] = Field(default=None, min_length=3, max_length=64)


class SlugUpdateRequest(BaseModel):
    """POST /api/v1/websites/{website_id}/slug payload."""

    model_config = ConfigDict(str_strip_whitespace=True)

    slug: str = Field(..., min_length=1, max_length=80)
    check_only: bool = False
    business_id: Optional[str] = Field(default=None, min_length=3, max_length=64)


class PublicationSnapshotSummary(BaseModel):
    """Lightweight metadata entry for immutable publication history."""

    snapshot_id: str
    website_id: str
    publication_number: int
    published_version: int
    slug: str
    is_current: bool
    published_at: datetime


class WebsitePublishStatusResponse(BaseModel):
    """GET /api/v1/websites/{website_id}/publish-status response."""

    website_id: str
    business_id: str
    website_name: str
    publication_status: PublicationStatus
    slug: Optional[str] = None
    suggested_slug: str
    public_path: Optional[str] = None
    latest_draft_version: int
    published_version: Optional[int] = None
    has_unpublished_changes: bool = False
    published_at: Optional[datetime] = None
    unpublished_at: Optional[datetime] = None
    archived_at: Optional[datetime] = None
    publication_history: list[PublicationSnapshotSummary] = Field(default_factory=list)


class PublishWebsiteResponse(BaseModel):
    """POST /api/v1/websites/{website_id}/publish response."""

    website_id: str
    snapshot_id: str
    publication_status: PublicationStatus
    slug: str
    public_path: str
    published_version: int
    publication_number: int
    published_at: datetime
    website_name: str


class SlugUpdateResponse(BaseModel):
    """POST /api/v1/websites/{website_id}/slug response."""

    website_id: str
    slug: str
    available: bool
    saved: bool
    public_path: str
    message: str


class PublicSiteSeoMetadata(BaseModel):
    """Validated public-facing SEO & Open Graph metadata."""

    website_name: str
    website_description: str
    page_title: str
    seo_title: str
    seo_description: str
    og_type: Literal["website"] = "website"


class PublicSiteResponse(BaseModel):
    """Public snapshot payload returned by GET /api/v1/public/sites/{slug}.

    Intentionally excludes internal business_id, profile_id, discovery traces,
    and unpublished draft metadata.
    """

    slug: str
    website_name: str
    website_description: str
    published_version: int
    published_at: datetime
    pages: list[WebsitePage]
    theme: ThemeConfig
    navigation: NavigationConfig
    seo: PublicSiteSeoMetadata


class DashboardWebsiteCard(BaseModel):
    """Enriched website card item for the business owner dashboard."""

    website_id: str
    business_id: str
    business_name: str
    business_category: str
    website_name: str
    website_description: str
    publication_status: PublicationStatus
    slug: Optional[str] = None
    suggested_slug: str
    public_path: Optional[str] = None
    latest_version: int
    published_version: Optional[int] = None
    has_unpublished_changes: bool = False
    page_count: int
    section_count: int
    theme_preset: ThemePreset
    theme_palette: ThemePalette
    thumbnail_url: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    published_at: Optional[datetime] = None
    unpublished_at: Optional[datetime] = None
    archived_at: Optional[datetime] = None


class DashboardOverview(BaseModel):
    """Aggregate summary counts across websites on the dashboard."""

    total_websites: int = 0
    published_websites: int = 0
    draft_websites: int = 0
    unpublished_websites: int = 0
    archived_websites: int = 0


class DashboardBusinessOption(BaseModel):
    """Minimal business summary for dashboard filtering and onboarding continuity."""

    business_id: str
    business_name: str
    category: str


class DashboardWebsitesResponse(BaseModel):
    """Response for GET /api/v1/websites/dashboard and GET /api/v1/businesses/{business_id}/websites."""

    overview: DashboardOverview
    websites: list[DashboardWebsiteCard] = Field(default_factory=list)
    businesses: list[DashboardBusinessOption] = Field(default_factory=list)
    auth_notice: str
