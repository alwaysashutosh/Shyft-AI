"""Business profile extraction, retrieval, update, and completeness endpoints (owner-scoped)."""

from typing import Optional

from fastapi import APIRouter, Depends, Query, status

from app.core.dependencies import get_current_user, require_owned_business
from app.schemas.auth import UserResponse
from app.schemas.business_profile import (
    BusinessProfileResponse,
    ProfileCompletenessResponse,
    ProfileUpdateRequest,
)
from app.schemas.common import ErrorResponse
from app.services.profile_extractor import ProfileExtractorService

router = APIRouter(prefix="/profiles", tags=["Business Profiles"])


def get_profile_extractor_service() -> ProfileExtractorService:
    """Dependency provider for ProfileExtractorService (overrideable in tests)."""
    return ProfileExtractorService()


@router.post(
    "/extract/{business_id}",
    response_model=BusinessProfileResponse,
    status_code=status.HTTP_200_OK,
    responses={
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        409: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
    summary="Extract or refresh a structured business profile",
)
async def extract_business_profile(
    business_id: str,
    current_user: UserResponse = Depends(get_current_user),
    service: ProfileExtractorService = Depends(get_profile_extractor_service),
) -> BusinessProfileResponse:
    """Extract, normalize, validate, and version a business profile owned by current_user."""
    await require_owned_business(business_id, current_user)
    return await service.extract_or_refresh(business_id)


@router.get(
    "/{business_id}",
    response_model=BusinessProfileResponse,
    status_code=status.HTTP_200_OK,
    responses={
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
    summary="Get the latest extracted business profile",
)
async def get_business_profile(
    business_id: str,
    version: Optional[int] = Query(default=None, ge=1),
    current_user: UserResponse = Depends(get_current_user),
    service: ProfileExtractorService = Depends(get_profile_extractor_service),
) -> BusinessProfileResponse:
    """Retrieve the latest (or specific) versioned business profile for the owner."""
    await require_owned_business(business_id, current_user)
    return await service.get_profile(business_id, version=version)


@router.patch(
    "/{business_id}",
    response_model=BusinessProfileResponse,
    status_code=status.HTTP_200_OK,
    responses={
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        409: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
    summary="Update business profile fields and resolve conflicts",
)
async def update_business_profile(
    business_id: str,
    payload: ProfileUpdateRequest,
    current_user: UserResponse = Depends(get_current_user),
    service: ProfileExtractorService = Depends(get_profile_extractor_service),
) -> BusinessProfileResponse:
    """Save owner edits, resolve flagged conflicts, or confirm profile readiness as a new version."""
    await require_owned_business(business_id, current_user)
    return await service.update_profile(business_id, payload)


@router.get(
    "/{business_id}/completeness",
    response_model=ProfileCompletenessResponse,
    status_code=status.HTTP_200_OK,
    responses={
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
    summary="Get profile completeness and generation readiness",
)
async def get_business_profile_completeness(
    business_id: str,
    current_user: UserResponse = Depends(get_current_user),
    service: ProfileExtractorService = Depends(get_profile_extractor_service),
) -> ProfileCompletenessResponse:
    """Return completeness percentage, missing fields, conflicts, and readiness state."""
    await require_owned_business(business_id, current_user)
    return await service.get_completeness(business_id)
