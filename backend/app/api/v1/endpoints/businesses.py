"""Business onboarding API endpoints (authenticated and owner-scoped)."""

from fastapi import APIRouter, Depends, status

from app.core.dependencies import get_current_user, require_owned_business
from app.schemas.auth import UserResponse
from app.schemas.business import BusinessCreate, BusinessResponse
from app.schemas.common import ErrorResponse
from app.schemas.publishing import DashboardWebsitesResponse
from app.services.auth_service import AuthService
from app.services.business_service import BusinessService
from app.services.publishing_service import PublishingService

router = APIRouter(prefix="/businesses", tags=["Businesses"])


@router.post(
    "",
    response_model=BusinessResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
    summary="Create a new business profile",
)
async def create_business(
    payload: BusinessCreate,
    current_user: UserResponse = Depends(get_current_user),
) -> BusinessResponse:
    """Validate and persist onboarding details owned by the authenticated user."""
    await AuthService.enforce_business_limit(current_user)
    return await BusinessService.create_business(payload, owner_user_id=current_user.user_id)


@router.get(
    "",
    response_model=list[BusinessResponse],
    status_code=status.HTTP_200_OK,
    responses={
        401: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
    summary="List businesses owned by the signed-in user",
)
async def list_my_businesses(
    current_user: UserResponse = Depends(get_current_user),
) -> list[BusinessResponse]:
    """Return businesses strictly scoped to the authenticated user."""
    return await BusinessService.list_businesses_for_owner(current_user.user_id)


@router.get(
    "/{business_id}/websites",
    response_model=DashboardWebsitesResponse,
    status_code=status.HTTP_200_OK,
    responses={
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
    summary="List all websites owned by a business along with publication status",
)
async def list_business_dashboard_websites(
    business_id: str,
    current_user: UserResponse = Depends(get_current_user),
) -> DashboardWebsitesResponse:
    """Return all websites and publication status metrics scoped to the authenticated owner."""
    await require_owned_business(business_id, current_user)
    return await PublishingService.list_dashboard_websites(
        business_id=business_id,
        owner_user_id=current_user.user_id,
    )


@router.get(
    "/{business_id}",
    response_model=BusinessResponse,
    status_code=status.HTTP_200_OK,
    responses={
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
    summary="Retrieve a business profile by ID",
)
async def get_business(
    business_id: str,
    current_user: UserResponse = Depends(get_current_user),
) -> BusinessResponse:
    """Return an onboarded business record owned by the signed-in user."""
    return await require_owned_business(business_id, current_user)
