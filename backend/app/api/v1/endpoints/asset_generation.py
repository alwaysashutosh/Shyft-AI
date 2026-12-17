"""REST API endpoints for KIE AI image generation catalog, prompts, estimates, jobs, and history."""

from typing import Optional

from fastapi import APIRouter, Depends, Query, status

from app.core.dependencies import (
    get_current_user,
    require_owned_business,
    require_owned_website,
)
from app.schemas.auth import UserResponse
from app.schemas.common import ErrorResponse
from app.schemas.image_generation import (
    ApplyWebsiteImagesRequest,
    ApplyWebsiteImagesResponse,
    AssetPromptResult,
    CostEstimateRequest,
    CostEstimateResponse,
    GenerationJobHistoryResponse,
    GenerationJobResponse,
    GenerationJobStatus,
    GenerationProcessResult,
    ImageGenerationRequest,
    KieModelCatalogResponse,
    PrepareWebsiteImagesRequest,
    PromptSuggestionInput,
    SubmitWebsiteImagesRequest,
    WebsiteImagesPlanResponse,
    WebsiteImagesStatusResponse,
)
from app.services.auth_service import AuthService
from app.services.business_service import BusinessService
from app.services.image_generation_service import ImageGenerationService
from app.services.website_image_orchestrator import WebsiteImageOrchestrator

router = APIRouter(prefix="/assets/generation", tags=["Media Asset Generation"])


def get_image_generation_service() -> ImageGenerationService:
    """Dependency provider for ImageGenerationService (overrideable in tests)."""
    return ImageGenerationService()


def get_website_image_orchestrator() -> WebsiteImageOrchestrator:
    """Dependency provider for WebsiteImageOrchestrator (overrideable in tests)."""
    return WebsiteImageOrchestrator()


@router.get(
    "/models",
    response_model=KieModelCatalogResponse,
    status_code=status.HTTP_200_OK,
    responses={401: {"model": ErrorResponse}},
    summary="List curated AI image generation models",
)
async def list_generation_models(
    _current_user: UserResponse = Depends(get_current_user),
    service: ImageGenerationService = Depends(get_image_generation_service),
) -> KieModelCatalogResponse:
    """Return curated model capabilities, pricing availability, and feature status."""
    return service.list_models()


@router.post(
    "/prompt-suggestion",
    response_model=AssetPromptResult,
    status_code=status.HTTP_200_OK,
    responses={
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
    summary="Generate a business-grounded image prompt suggestion",
)
async def suggest_generation_prompt(
    payload: PromptSuggestionInput,
    current_user: UserResponse = Depends(get_current_user),
    service: ImageGenerationService = Depends(get_image_generation_service),
) -> AssetPromptResult:
    """Build a safe, illustrative visual prompt from owner-verified business context."""
    await require_owned_business(
        payload.business_id,
        current_user,
        business_service=service._business_service,
    )
    return await service.suggest_prompt(payload)


@router.post(
    "/estimate",
    response_model=CostEstimateResponse,
    status_code=status.HTTP_200_OK,
    responses={
        401: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
    },
    summary="Estimate indicative credits for a curated generation model",
)
async def estimate_generation_cost(
    payload: CostEstimateRequest,
    _current_user: UserResponse = Depends(get_current_user),
    service: ImageGenerationService = Depends(get_image_generation_service),
) -> CostEstimateResponse:
    """Return curated indicative credit and monetary estimates without calling KIE."""
    return service.estimate_cost(payload)


@router.post(
    "/jobs",
    response_model=GenerationJobResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        401: {"model": ErrorResponse},
        402: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        409: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
        429: {"model": ErrorResponse},
        501: {"model": ErrorResponse},
        502: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
        504: {"model": ErrorResponse},
    },
    summary="Create and submit an explicitly approved AI image generation job",
)
async def create_generation_job(
    payload: ImageGenerationRequest,
    current_user: UserResponse = Depends(get_current_user),
    service: ImageGenerationService = Depends(get_image_generation_service),
) -> GenerationJobResponse:
    """Validate ownership, explicit approval, model, and pricing before submitting a KIE job."""
    await require_owned_business(
        payload.business_id,
        current_user,
        business_service=service._business_service,
    )
    return await service.create_and_submit_job(payload)


@router.get(
    "/jobs/{job_id}",
    response_model=GenerationProcessResult,
    status_code=status.HTTP_200_OK,
    responses={
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        409: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
        502: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
        504: {"model": ErrorResponse},
    },
    summary="Check business-scoped generation job status with cooldown protection",
)
async def get_generation_job_status(
    job_id: str,
    business_id: str = Query(..., min_length=3, max_length=64),
    current_user: UserResponse = Depends(get_current_user),
    service: ImageGenerationService = Depends(get_image_generation_service),
) -> GenerationProcessResult:
    """Retrieve latest persisted status or poll KIE safely when cooldown has elapsed."""
    await require_owned_business(
        business_id,
        current_user,
        business_service=service._business_service,
    )
    return await service.get_job_status(job_id, business_id=business_id)


@router.get(
    "/jobs",
    response_model=GenerationJobHistoryResponse,
    status_code=status.HTTP_200_OK,
    responses={
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
    summary="List paginated image generation job history for a business",
)
async def list_generation_jobs(
    business_id: str = Query(..., min_length=3, max_length=64),
    page: int = Query(default=1, ge=1, le=1000),
    page_size: int = Query(default=20, ge=1, le=50),
    status_filter: Optional[GenerationJobStatus] = Query(default=None, alias="status"),
    current_user: UserResponse = Depends(get_current_user),
    service: ImageGenerationService = Depends(get_image_generation_service),
) -> GenerationJobHistoryResponse:
    """Return newest-first paginated generation job history strictly scoped to owned business."""
    await require_owned_business(
        business_id,
        current_user,
        business_service=service._business_service,
    )
    return await service.get_job_history(
        business_id=business_id,
        page=page,
        page_size=page_size,
        status=status_filter,
    )


@router.post(
    "/website/{website_id}/prepare",
    response_model=WebsiteImagesPlanResponse,
    status_code=status.HTTP_200_OK,
    responses={
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
    summary="Prepare two grounded AI image prompts and estimates for a generated website",
)
async def prepare_website_images(
    website_id: str,
    payload: PrepareWebsiteImagesRequest,
    current_user: UserResponse = Depends(get_current_user),
    orchestrator: WebsiteImageOrchestrator = Depends(get_website_image_orchestrator),
) -> WebsiteImagesPlanResponse:
    """Return non-billing hero & supporting image plans for an owned business/website."""
    await require_owned_business(
        payload.business_id,
        current_user,
        business_service=orchestrator._business_service,
    )
    await require_owned_website(
        website_id,
        current_user,
        website_service=orchestrator._website_service,
        business_service=orchestrator._business_service,
    )
    return await orchestrator.prepare_website_images(website_id, payload)


@router.post(
    "/website/{website_id}/submit",
    response_model=WebsiteImagesStatusResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        401: {"model": ErrorResponse},
        402: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        409: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
        429: {"model": ErrorResponse},
        502: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
        504: {"model": ErrorResponse},
    },
    summary="Submit explicitly approved hero and supporting image generation for a website",
)
async def submit_website_images(
    website_id: str,
    payload: SubmitWebsiteImagesRequest,
    current_user: UserResponse = Depends(get_current_user),
    orchestrator: WebsiteImageOrchestrator = Depends(get_website_image_orchestrator),
) -> WebsiteImagesStatusResponse:
    """Enforce ownership, owner approval, demo credit budget, and strict two-image limit."""
    await require_owned_business(
        payload.business_id,
        current_user,
        business_service=orchestrator._business_service,
    )
    await require_owned_website(
        website_id,
        current_user,
        website_service=orchestrator._website_service,
        business_service=orchestrator._business_service,
    )
    if orchestrator._business_service is BusinessService:
        await AuthService.enforce_ai_credit_budget(current_user.user_id, upcoming_credits=0.0)
    return await orchestrator.submit_website_images(website_id, payload)


@router.get(
    "/website/{website_id}/status",
    response_model=WebsiteImagesStatusResponse,
    status_code=status.HTTP_200_OK,
    responses={
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        409: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
    summary="Get aggregated status for a website's hero and supporting images",
)
async def get_website_images_status(
    website_id: str,
    business_id: str = Query(..., min_length=3, max_length=64),
    current_user: UserResponse = Depends(get_current_user),
    orchestrator: WebsiteImageOrchestrator = Depends(get_website_image_orchestrator),
) -> WebsiteImagesStatusResponse:
    """Poll active hero/supporting generation jobs safely respecting ownership and cooldowns."""
    await require_owned_business(
        business_id,
        current_user,
        business_service=orchestrator._business_service,
    )
    await require_owned_website(
        website_id,
        current_user,
        website_service=orchestrator._website_service,
        business_service=orchestrator._business_service,
    )
    return await orchestrator.get_website_images_status(website_id, business_id=business_id)


@router.post(
    "/website/{website_id}/apply",
    response_model=ApplyWebsiteImagesResponse,
    status_code=status.HTTP_200_OK,
    responses={
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        409: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
    summary="Attach ready AI images into empty hero and supporting slots on the website draft",
)
async def apply_website_images(
    website_id: str,
    payload: ApplyWebsiteImagesRequest,
    current_user: UserResponse = Depends(get_current_user),
    orchestrator: WebsiteImageOrchestrator = Depends(get_website_image_orchestrator),
) -> ApplyWebsiteImagesResponse:
    """Attach generated assets cleanly into draft sections without overwriting manual photos."""
    await require_owned_business(
        payload.business_id,
        current_user,
        business_service=orchestrator._business_service,
    )
    await require_owned_website(
        website_id,
        current_user,
        website_service=orchestrator._website_service,
        business_service=orchestrator._business_service,
    )
    return await orchestrator.apply_website_images(website_id, payload)
