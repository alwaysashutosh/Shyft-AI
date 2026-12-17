"""Pydantic schemas for asynchronous KIE AI image generation jobs and model registry."""

from datetime import datetime
from enum import Enum
from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.asset import AssetResponse
from app.schemas.website import WebsiteResponse

ImageRole = Literal["hero", "supporting"]


class ImagePurpose(str, Enum):
    """Supported visual asset roles within a customer website."""

    HERO = "hero"
    PRODUCT = "product"
    SERVICE = "service"
    ABOUT = "about"
    GALLERY = "gallery"
    BACKGROUND = "background"
    PROMO = "promo"


class GenerationJobStatus(str, Enum):
    """Controlled lifecycle states for asset generation jobs."""

    DRAFT_ESTIMATED = "draft_estimated"
    QUEUED = "queued"
    SUBMITTED = "submitted"
    WAITING = "waiting"
    GENERATING = "generating"
    INGESTING = "ingesting"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    EXPIRED = "expired"


TERMINAL_JOB_STATUSES: frozenset[GenerationJobStatus] = frozenset(
    {
        GenerationJobStatus.SUCCEEDED,
        GenerationJobStatus.FAILED,
        GenerationJobStatus.EXPIRED,
    }
)

ALLOWED_JOB_TRANSITIONS: dict[GenerationJobStatus, frozenset[GenerationJobStatus]] = {
    GenerationJobStatus.DRAFT_ESTIMATED: frozenset(
        {
            GenerationJobStatus.DRAFT_ESTIMATED,
            GenerationJobStatus.QUEUED,
            GenerationJobStatus.FAILED,
            GenerationJobStatus.EXPIRED,
        }
    ),
    GenerationJobStatus.QUEUED: frozenset(
        {
            GenerationJobStatus.QUEUED,
            GenerationJobStatus.SUBMITTED,
            GenerationJobStatus.WAITING,
            GenerationJobStatus.GENERATING,
            GenerationJobStatus.FAILED,
            GenerationJobStatus.EXPIRED,
        }
    ),
    GenerationJobStatus.SUBMITTED: frozenset(
        {
            GenerationJobStatus.SUBMITTED,
            GenerationJobStatus.WAITING,
            GenerationJobStatus.GENERATING,
            GenerationJobStatus.INGESTING,
            GenerationJobStatus.SUCCEEDED,
            GenerationJobStatus.FAILED,
            GenerationJobStatus.EXPIRED,
        }
    ),
    GenerationJobStatus.WAITING: frozenset(
        {
            GenerationJobStatus.WAITING,
            GenerationJobStatus.GENERATING,
            GenerationJobStatus.INGESTING,
            GenerationJobStatus.SUCCEEDED,
            GenerationJobStatus.FAILED,
            GenerationJobStatus.EXPIRED,
        }
    ),
    GenerationJobStatus.GENERATING: frozenset(
        {
            GenerationJobStatus.GENERATING,
            GenerationJobStatus.INGESTING,
            GenerationJobStatus.SUCCEEDED,
            GenerationJobStatus.FAILED,
            GenerationJobStatus.EXPIRED,
        }
    ),
    GenerationJobStatus.INGESTING: frozenset(
        {
            GenerationJobStatus.INGESTING,
            GenerationJobStatus.SUCCEEDED,
            GenerationJobStatus.FAILED,
            GenerationJobStatus.EXPIRED,
        }
    ),
    GenerationJobStatus.SUCCEEDED: frozenset(),
    GenerationJobStatus.FAILED: frozenset(),
    GenerationJobStatus.EXPIRED: frozenset(),
}


class GenerationJobCreate(BaseModel):
    """Validated input for creating an asset generation job record."""

    model_config = ConfigDict(str_strip_whitespace=True)

    business_id: str = Field(..., min_length=3, max_length=64)
    website_id: Optional[str] = Field(default=None, max_length=64)
    image_role: Optional[ImageRole] = None
    idempotency_key: str = Field(..., min_length=4, max_length=128)
    provider: Literal["kie_ai"] = "kie_ai"
    model_id: str = Field(..., min_length=2, max_length=120)
    prompt: str = Field(..., min_length=3, max_length=2000)
    negative_prompt: Optional[str] = Field(default=None, max_length=1000)
    aspect_ratio: str = Field(default="16:9", min_length=2, max_length=16)
    status: GenerationJobStatus = GenerationJobStatus.DRAFT_ESTIMATED
    estimated_credits: Optional[float] = Field(default=None, ge=0.0)
    expires_at: Optional[datetime] = None
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("business_id", "idempotency_key", "model_id", "prompt")
    @classmethod
    def require_non_blank(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be blank.")
        return cleaned


class GenerationJobResponse(BaseModel):
    """Safe API-facing representation of an asset generation job."""

    job_id: str
    business_id: str
    website_id: Optional[str] = None
    image_role: Optional[ImageRole] = None
    idempotency_key: str
    provider: Literal["kie_ai"] = "kie_ai"
    model_id: str
    prompt: str
    negative_prompt: Optional[str] = None
    aspect_ratio: str
    status: GenerationJobStatus
    provider_task_id: Optional[str] = None
    estimated_credits: Optional[float] = None
    actual_credits: Optional[float] = None
    error_code: Optional[str] = None
    error_message: Optional[str] = None
    result_asset_ids: list[str] = Field(default_factory=list)
    asset_urls: list[str] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime
    submitted_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    last_provider_poll_at: Optional[datetime] = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class GenerationJobListResponse(BaseModel):
    """Paginated list of asset generation jobs scoped to a business."""

    business_id: str
    jobs: list[GenerationJobResponse] = Field(default_factory=list)
    total: int
    limit: int
    offset: int
    has_more: bool


class WebsiteImageSpec(BaseModel):
    """Specification and indicative estimate for one of the two website images."""

    image_role: ImageRole
    purpose: ImagePurpose
    target_section_id: Optional[str] = None
    target_section_type: Optional[str] = None
    target_slot: str
    aspect_ratio: str
    quality: str
    prompt: str
    negative_prompt: Optional[str] = None
    illustrative_disclaimer: str
    source_engine: Literal["gemini", "deterministic"]
    estimated_credits: Optional[float] = None
    estimated_usd: Optional[float] = None


class PrepareWebsiteImagesRequest(BaseModel):
    """Request to prepare exactly two grounded image prompts and cost estimates."""

    model_config = ConfigDict(str_strip_whitespace=True)

    business_id: str = Field(..., min_length=3, max_length=64)
    preferred_model_id: Optional[str] = Field(default=None, max_length=120)


class WebsiteImagesPlanResponse(BaseModel):
    """Non-billing preparation bundle showing prompts, estimates, and approval readiness."""

    website_id: str
    business_id: str
    generation_enabled: bool
    generation_available: bool
    unavailable_reason: Optional[str] = None
    model_id: Optional[str] = None
    model_display_name: Optional[str] = None
    pricing_confidence: Literal["indicative_verified", "unknown"] = "unknown"
    pricing_disclaimer: str
    total_estimated_credits: Optional[float] = None
    total_estimated_usd: Optional[float] = None
    max_website_images: int = 2
    specs: list[WebsiteImageSpec] = Field(default_factory=list)
    existing_jobs: list[GenerationJobResponse] = Field(default_factory=list)


class SubmitWebsiteImagesRequest(BaseModel):
    """Explicitly approved submission of the website's two AI image jobs."""

    model_config = ConfigDict(str_strip_whitespace=True)

    business_id: str = Field(..., min_length=3, max_length=64)
    preferred_model_id: Optional[str] = Field(default=None, max_length=120)
    hero_prompt: Optional[str] = Field(default=None, max_length=1500)
    supporting_prompt: Optional[str] = Field(default=None, max_length=1500)
    explicit_approval: bool = False


class WebsiteImagesStatusResponse(BaseModel):
    """Aggregated non-technical status for a website's hero & supporting image jobs."""

    website_id: str
    business_id: str
    generation_enabled: bool
    overall_status: Literal[
        "not_started",
        "generating",
        "partial_ready",
        "ready",
        "partial_failed",
        "failed",
        "unavailable",
    ]
    max_website_images: int = 2
    hero_job: Optional[GenerationJobResponse] = None
    supporting_job: Optional[GenerationJobResponse] = None
    hero_assets: list[AssetResponse] = Field(default_factory=list)
    supporting_assets: list[AssetResponse] = Field(default_factory=list)
    polling_deferred: bool = False
    poll_cooldown_seconds: float = 5.0
    status_message: str


class ApplyWebsiteImagesRequest(BaseModel):
    """Explicit draft attachment payload preserving optimistic concurrency."""

    model_config = ConfigDict(str_strip_whitespace=True)

    business_id: str = Field(..., min_length=3, max_length=64)
    expected_version: Optional[int] = Field(default=None, ge=1)


class ApplyWebsiteImagesResponse(BaseModel):
    """Outcome of attaching ready generated images into the website draft."""

    website: WebsiteResponse
    applied_count: int
    hero_outcome: Literal[
        "applied", "already_applied", "skipped_existing_image", "no_target_section", "not_ready"
    ]
    supporting_outcome: Literal[
        "applied", "already_applied", "skipped_existing_image", "retained_in_library", "not_ready"
    ]
    message: str


class KieModelMetadata(BaseModel):
    """Safe internal/API representation of a curated KIE model."""

    model_id: str
    display_name: str
    enabled: bool
    supported_modes: list[str]
    supported_aspect_ratios: list[str] = Field(default_factory=list)
    aspect_ratios_verified: bool
    min_input_images: Optional[int] = None
    max_input_images: Optional[int] = None
    supported_qualities: list[str] = Field(default_factory=list)
    supported_output_formats: list[str] = Field(default_factory=list)
    pricing_available: bool
    pricing_confidence: Literal["indicative_verified", "unknown"]
    estimated_credits_by_quality: dict[str, float] = Field(default_factory=dict)
    extra_input_image_credits: Optional[float] = None
    constraints: dict[str, Any] = Field(default_factory=dict)


class KieCreditEstimate(BaseModel):
    """Indicative credit estimate clearly distinguished from live verified billing."""

    model_id: str
    quality: Optional[str] = None
    input_image_count: int = 0
    estimated_credits: float
    estimated_usd: float
    pricing_confidence: Literal["indicative_verified"]
    is_estimate: Literal[True] = True
    pricing_disclaimer: str = (
        "Indicative credit estimate from documented KIE pricing tables; "
        "not a live verified account charge."
    )


class PromptSuggestionInput(BaseModel):
    """Structured input for generating a business-grounded image prompt."""

    model_config = ConfigDict(str_strip_whitespace=True)

    business_id: str = Field(..., min_length=3, max_length=64)
    website_id: Optional[str] = Field(default=None, max_length=64)
    purpose: ImagePurpose = ImagePurpose.HERO
    section_id: Optional[str] = Field(default=None, max_length=64)
    section_type: Optional[str] = Field(default=None, max_length=40)
    aspect_ratio: Optional[str] = Field(default=None, max_length=16)
    design_direction: Optional[str] = Field(default=None, max_length=64)
    custom_instructions: Optional[str] = Field(default=None, max_length=400)
    negative_prompt: Optional[str] = Field(default=None, max_length=400)
    has_reference_images: bool = False


class GeminiAssetPromptOutput(BaseModel):
    """Structured Gemini output for image prompt enhancement."""

    prompt: str = Field(..., min_length=10, max_length=1600)
    negative_prompt: Optional[str] = Field(default=None, max_length=400)
    rationale: str = Field(..., min_length=5, max_length=300)


class AssetPromptResult(BaseModel):
    """Safe, validated prompt payload returned by AssetPromptService."""

    prompt: str
    negative_prompt: Optional[str] = None
    recommended_aspect_ratio: str
    purpose: ImagePurpose
    illustrative_disclaimer: str
    source_engine: Literal["gemini", "deterministic"]
    context_summary: dict[str, Any] = Field(default_factory=dict)


class ImageGenerationRequest(BaseModel):
    """Validated internal request to create and submit an AI image generation job."""

    model_config = ConfigDict(str_strip_whitespace=True)

    business_id: str = Field(..., min_length=3, max_length=64)
    website_id: Optional[str] = Field(default=None, max_length=64)
    image_role: Optional[ImageRole] = None
    idempotency_key: str = Field(..., min_length=4, max_length=128)
    model_id: str = Field(..., min_length=2, max_length=120)
    purpose: ImagePurpose = ImagePurpose.HERO
    section_id: Optional[str] = Field(default=None, max_length=64)
    section_type: Optional[str] = Field(default=None, max_length=40)
    prompt: Optional[str] = Field(default=None, max_length=2000)
    custom_instructions: Optional[str] = Field(default=None, max_length=400)
    negative_prompt: Optional[str] = Field(default=None, max_length=400)
    aspect_ratio: Optional[str] = Field(default=None, max_length=16)
    quality: Optional[str] = Field(default=None, max_length=32)
    output_format: Optional[str] = Field(default=None, max_length=16)
    reference_asset_ids: list[str] = Field(default_factory=list, max_length=4)
    explicit_approval: bool = False


class GenerationProcessResult(BaseModel):
    """Result of polling and safely ingesting a generation job."""

    job: GenerationJobResponse
    ingested_assets: list[AssetResponse] = Field(default_factory=list)
    newly_ingested: bool = False
    provider_polled: bool = False
    polling_deferred: bool = False
    poll_cooldown_seconds: float = 0.0


class KieModelCatalogResponse(BaseModel):
    """Safe list of curated KIE image generation models and feature status."""

    generation_enabled: bool
    models: list[KieModelMetadata] = Field(default_factory=list)


class CostEstimateRequest(BaseModel):
    """Validated request for indicative credit/cost estimation."""

    model_config = ConfigDict(str_strip_whitespace=True)

    model_id: str = Field(..., min_length=2, max_length=120)
    mode: Optional[Literal["text_to_image", "image_to_image"]] = None
    aspect_ratio: Optional[str] = Field(default=None, max_length=16)
    quality: Optional[str] = Field(default=None, max_length=32)
    output_format: Optional[str] = Field(default=None, max_length=16)
    input_image_count: int = Field(default=0, ge=0, le=10)


class CostEstimateResponse(BaseModel):
    """Indicative credit & USD cost estimate clearly marked as non-billing."""

    model_id: str
    available: bool = True
    unavailable_reason: Optional[str] = None
    supported_options: dict[str, Any] = Field(default_factory=dict)
    estimated_credits: Optional[float] = None
    estimated_usd: Optional[float] = None
    pricing_confidence: Literal["indicative_verified", "unknown"]
    is_estimate: Literal[True] = True
    pricing_disclaimer: str = (
        "Indicative estimate based on documented KIE pricing tables; "
        "not a live balance check or guaranteed billing charge."
    )


class GenerationJobHistoryResponse(BaseModel):
    """Page-based history response of generation jobs for a business."""

    business_id: str
    jobs: list[GenerationJobResponse] = Field(default_factory=list)
    total: int
    page: int
    page_size: int
    has_more: bool
