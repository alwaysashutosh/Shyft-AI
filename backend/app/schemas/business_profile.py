"""Pydantic schemas for normalized, provenance-tracked business profiles."""

from datetime import datetime
from enum import Enum
from typing import Any, Generic, Literal, Optional, TypeVar

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.business import BusinessCategory, BusinessGoal

ValueT = TypeVar("ValueT")


class FactSource(str, Enum):
    """Allowed provenance sources for extracted profile facts."""

    ONBOARDING = "onboarding"
    DISCOVERY_ANSWER = "discovery_answer"
    VERIFIED_EXTERNAL_SOURCE = "verified_external_source"
    INFERRED = "inferred"


class VerificationStatus(str, Enum):
    """Verification state for a tracked profile fact."""

    VERIFIED = "verified"
    OWNER_CONFIRMED = "owner_confirmed"
    UNVERIFIED = "unverified"
    CONFLICTED = "conflicted"


class TrackedValue(BaseModel, Generic[ValueT]):
    """Provenance wrapper attached to every structured business profile fact."""

    value: ValueT
    source: FactSource
    confidence: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    verification_status: VerificationStatus = VerificationStatus.UNVERIFIED


class MapCoordinates(BaseModel):
    """Geographic coordinates (populated only if explicitly provided/verified)."""

    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)


class OfferingItem(BaseModel):
    """Structured product or service item with provenance."""

    name: str = Field(..., min_length=1, max_length=160)
    category: Optional[str] = Field(default=None, max_length=100)
    description: Optional[str] = Field(default=None, max_length=500)
    pricing: Optional[str] = Field(default=None, max_length=120)
    source: FactSource = FactSource.DISCOVERY_ANSWER
    confidence: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    verification_status: VerificationStatus = VerificationStatus.VERIFIED


class ProfileIdentity(BaseModel):
    """Core business identity facts."""

    business_name: TrackedValue[str]
    category: TrackedValue[BusinessCategory]
    description: TrackedValue[str]
    tagline: Optional[TrackedValue[str]] = None
    year_established: Optional[TrackedValue[int]] = None


class ProfileLocation(BaseModel):
    """Business location and service area."""

    country: TrackedValue[str]
    state: Optional[TrackedValue[str]] = None
    city: TrackedValue[str]
    full_address: Optional[TrackedValue[str]] = None
    service_area: Optional[TrackedValue[str]] = None
    map_coordinates: Optional[TrackedValue[MapCoordinates]] = None


class ProfileAudience(BaseModel):
    """Target customer groups and needs."""

    target_customer_groups: Optional[TrackedValue[list[str]]] = None
    customer_demographics: Optional[TrackedValue[list[str]]] = None
    customer_needs: Optional[TrackedValue[list[str]]] = None
    customer_problems_addressed: Optional[TrackedValue[list[str]]] = None


class ProfileOfferings(BaseModel):
    """Products and services offered by the business."""

    products: list[OfferingItem] = Field(default_factory=list)
    services: list[OfferingItem] = Field(default_factory=list)
    categories: Optional[TrackedValue[list[str]]] = None


class ProfileUSP(BaseModel):
    """Differentiators and competitive advantages explicitly stated by the owner."""

    main_differentiators: Optional[TrackedValue[list[str]]] = None
    competitive_advantages: Optional[TrackedValue[list[str]]] = None
    business_strengths: Optional[TrackedValue[list[str]]] = None
    brand_positioning: Optional[TrackedValue[str]] = None


class ProfileBrandIdentity(BaseModel):
    """Tone, personality, and visual preferences."""

    brand_personality: Optional[TrackedValue[list[str]]] = None
    preferred_communication_tone: Optional[TrackedValue[str]] = None
    visual_preferences: Optional[TrackedValue[list[str]]] = None
    preferred_colors: Optional[TrackedValue[list[str]]] = None
    brand_references: Optional[TrackedValue[list[str]]] = None


class ProfileOperations(BaseModel):
    """Operational details relevant to the business category."""

    opening_hours: Optional[TrackedValue[str]] = None
    booking_process: Optional[TrackedValue[str]] = None
    reservation_process: Optional[TrackedValue[str]] = None
    delivery_options: Optional[TrackedValue[list[str]]] = None
    payment_methods: Optional[TrackedValue[list[str]]] = None
    customer_inquiry_channels: Optional[TrackedValue[list[str]]] = None


class ProfileContact(BaseModel):
    """Contact and online links."""

    phone: Optional[TrackedValue[str]] = None
    email: Optional[TrackedValue[str]] = None
    existing_website: Optional[TrackedValue[str]] = None
    social_media_links: Optional[TrackedValue[list[str]]] = None


class ProfileWebsiteObjectives(BaseModel):
    """Website conversion objectives."""

    primary_goal: TrackedValue[BusinessGoal]
    secondary_goals: Optional[TrackedValue[list[str]]] = None
    desired_customer_actions: Optional[TrackedValue[list[str]]] = None
    important_conversion_elements: Optional[TrackedValue[list[str]]] = None


class ProfileContentRequirements(BaseModel):
    """Structured content priorities for Phase 5 website generation (not copy)."""

    important_sections: list[str] = Field(default_factory=list)
    important_pages: list[str] = Field(default_factory=list)
    required_business_information: list[str] = Field(default_factory=list)
    content_priorities: list[str] = Field(default_factory=list)
    special_instructions: Optional[str] = None


class BusinessProfileData(BaseModel):
    """Complete normalized business profile across all logical sections."""

    identity: ProfileIdentity
    location: ProfileLocation
    audience: ProfileAudience
    offerings: ProfileOfferings
    unique_selling_proposition: ProfileUSP
    brand_identity: ProfileBrandIdentity
    operations: ProfileOperations
    contact: ProfileContact
    website_objectives: ProfileWebsiteObjectives
    website_content_requirements: ProfileContentRequirements
    industry_specific: dict[str, TrackedValue[Any]] = Field(default_factory=dict)


class ProfileConflict(BaseModel):
    """Represents a factual conflict detected between onboarding and discovery."""

    conflict_id: str
    field_path: str
    label: str
    onboarding_value: Any
    discovery_value: Any
    status: Literal["unresolved", "resolved"] = "unresolved"
    resolved_value: Optional[Any] = None
    resolution_choice: Optional[Literal["onboarding", "discovery", "custom"]] = None


class ProfileCompleteness(BaseModel):
    """Category-aware completeness and website-generation readiness report."""

    overall_percentage: int = Field(..., ge=0, le=100)
    is_ready_for_generation: bool
    missing_required_fields: list[str] = Field(default_factory=list)
    missing_required_labels: list[str] = Field(default_factory=list)
    missing_optional_fields: list[str] = Field(default_factory=list)
    missing_optional_labels: list[str] = Field(default_factory=list)
    conflicts: list[ProfileConflict] = Field(default_factory=list)
    category: str


class ProfileSourceMetadata(BaseModel):
    """Audit metadata describing which records produced this profile version."""

    business_id: str
    conversation_id: Optional[str] = None
    discovery_status: Optional[str] = None
    extraction_method: Literal["gemini", "deterministic_fallback", "owner_edit"]
    onboarding_updated_at: Optional[datetime] = None
    discovery_updated_at: Optional[datetime] = None


class BusinessProfileResponse(BaseModel):
    """Full versioned profile document returned by /api/v1/profiles endpoints."""

    profile_id: str
    business_id: str
    version: int
    is_latest: bool
    is_confirmed: bool
    profile: BusinessProfileData
    source_metadata: ProfileSourceMetadata
    missing_fields: list[str] = Field(default_factory=list)
    conflicts: list[ProfileConflict] = Field(default_factory=list)
    completeness: ProfileCompleteness
    is_ready_for_generation: bool
    created_at: datetime
    updated_at: datetime


class ProfileCompletenessResponse(BaseModel):
    """Response for GET /api/v1/profiles/{business_id}/completeness."""

    profile_id: str
    business_id: str
    version: int
    is_confirmed: bool
    overall_percentage: int = Field(..., ge=0, le=100)
    is_ready_for_generation: bool
    missing_required_fields: list[str] = Field(default_factory=list)
    missing_required_labels: list[str] = Field(default_factory=list)
    missing_optional_fields: list[str] = Field(default_factory=list)
    missing_optional_labels: list[str] = Field(default_factory=list)
    conflicts: list[ProfileConflict] = Field(default_factory=list)
    category: str


# ---------------------------------------------------------------------------
# Gemini flat structured extraction contract (safe for response_schema)
# ---------------------------------------------------------------------------


class GeminiExtractedOffering(BaseModel):
    """Flat offering item returned by Gemini structured extraction."""

    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(..., min_length=1, max_length=160)
    offering_type: Literal["product", "service"] = "service"
    category: Optional[str] = Field(default=None, max_length=100)
    description: Optional[str] = Field(default=None, max_length=400)
    pricing: Optional[str] = Field(default=None, max_length=120)


class GeminiIndustryFieldEntry(BaseModel):
    """Key-value industry-specific fact extracted from discovery."""

    model_config = ConfigDict(str_strip_whitespace=True)

    key: str = Field(..., min_length=1, max_length=80)
    values: list[str] = Field(default_factory=list)


class GeminiDetectedConflict(BaseModel):
    """Potential conflict spotted between onboarding and discovery statements."""

    model_config = ConfigDict(str_strip_whitespace=True)

    field_path: str = Field(..., min_length=1, max_length=80)
    discovery_value: str = Field(..., min_length=1, max_length=300)


class GeminiProfileExtraction(BaseModel):
    """Structured JSON schema requested from Gemini for profile extraction."""

    model_config = ConfigDict(str_strip_whitespace=True)

    tagline: Optional[str] = Field(default=None, max_length=160)
    year_established: Optional[int] = Field(default=None, ge=1800, le=2100)
    state: Optional[str] = Field(default=None, max_length=100)
    service_area: Optional[str] = Field(default=None, max_length=200)

    target_customer_groups: list[str] = Field(default_factory=list)
    customer_demographics: list[str] = Field(default_factory=list)
    customer_needs: list[str] = Field(default_factory=list)
    customer_problems_addressed: list[str] = Field(default_factory=list)

    offerings: list[GeminiExtractedOffering] = Field(default_factory=list)
    offering_categories: list[str] = Field(default_factory=list)

    main_differentiators: list[str] = Field(default_factory=list)
    competitive_advantages: list[str] = Field(default_factory=list)
    business_strengths: list[str] = Field(default_factory=list)
    brand_positioning: Optional[str] = Field(default=None, max_length=300)

    brand_personality: list[str] = Field(default_factory=list)
    preferred_communication_tone: Optional[str] = Field(default=None, max_length=120)
    visual_preferences: list[str] = Field(default_factory=list)
    preferred_colors: list[str] = Field(default_factory=list)
    brand_references: list[str] = Field(default_factory=list)

    opening_hours: Optional[str] = Field(default=None, max_length=200)
    booking_process: Optional[str] = Field(default=None, max_length=200)
    reservation_process: Optional[str] = Field(default=None, max_length=200)
    delivery_options: list[str] = Field(default_factory=list)
    payment_methods: list[str] = Field(default_factory=list)
    customer_inquiry_channels: list[str] = Field(default_factory=list)

    social_media_links: list[str] = Field(default_factory=list)

    secondary_goals: list[str] = Field(default_factory=list)
    desired_customer_actions: list[str] = Field(default_factory=list)
    important_conversion_elements: list[str] = Field(default_factory=list)

    important_sections: list[str] = Field(default_factory=list)
    important_pages: list[str] = Field(default_factory=list)
    required_business_information: list[str] = Field(default_factory=list)
    content_priorities: list[str] = Field(default_factory=list)
    special_instructions: Optional[str] = Field(default=None, max_length=400)

    industry_specific_fields: list[GeminiIndustryFieldEntry] = Field(default_factory=list)
    detected_conflicts: list[GeminiDetectedConflict] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Owner PATCH update & conflict resolution schemas
# ---------------------------------------------------------------------------


class ConflictResolutionInput(BaseModel):
    """Owner decision resolving a flagged conflict."""

    model_config = ConfigDict(str_strip_whitespace=True)

    conflict_id: str = Field(..., min_length=1, max_length=80)
    resolution_choice: Literal["onboarding", "discovery", "custom"]
    custom_value: Optional[Any] = None


class ProfileUpdateRequest(BaseModel):
    """PATCH /api/v1/profiles/{business_id} payload for owner edits & conflict resolution."""

    model_config = ConfigDict(str_strip_whitespace=True)

    # Identity edits
    business_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    description: Optional[str] = Field(default=None, min_length=15, max_length=600)
    tagline: Optional[str] = Field(default=None, max_length=160)
    year_established: Optional[int] = Field(default=None, ge=1800, le=2100)

    # Location edits
    country: Optional[str] = Field(default=None, min_length=2, max_length=100)
    state: Optional[str] = Field(default=None, max_length=100)
    city: Optional[str] = Field(default=None, min_length=2, max_length=100)
    full_address: Optional[str] = Field(default=None, max_length=250)
    service_area: Optional[str] = Field(default=None, max_length=200)

    # Audience edits
    target_customer_groups: Optional[list[str]] = None
    customer_needs: Optional[list[str]] = None
    customer_problems_addressed: Optional[list[str]] = None

    # Offerings edits
    products: Optional[list[str]] = None
    services: Optional[list[str]] = None
    offering_categories: Optional[list[str]] = None

    # USP edits
    main_differentiators: Optional[list[str]] = None
    business_strengths: Optional[list[str]] = None
    brand_positioning: Optional[str] = Field(default=None, max_length=300)

    # Brand edits
    brand_personality: Optional[list[str]] = None
    preferred_communication_tone: Optional[str] = Field(default=None, max_length=120)
    visual_preferences: Optional[list[str]] = None
    preferred_colors: Optional[list[str]] = None

    # Operations edits
    opening_hours: Optional[str] = Field(default=None, max_length=200)
    booking_process: Optional[str] = Field(default=None, max_length=200)
    reservation_process: Optional[str] = Field(default=None, max_length=200)
    delivery_options: Optional[list[str]] = None
    payment_methods: Optional[list[str]] = None
    customer_inquiry_channels: Optional[list[str]] = None

    # Contact edits
    phone: Optional[str] = Field(default=None, max_length=30)
    email: Optional[str] = Field(default=None, max_length=254)
    existing_website: Optional[str] = Field(default=None, max_length=300)
    social_media_links: Optional[list[str]] = None

    # Industry-specific edits (key -> string or list[str])
    industry_specific: Optional[dict[str, Any]] = None

    # Conflict resolution & explicit confirmation
    conflict_resolutions: list[ConflictResolutionInput] = Field(default_factory=list)
    confirm_profile: Optional[bool] = None
