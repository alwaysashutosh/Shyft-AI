"""Website specification generation, editing, and publishing API endpoints (owner-scoped)."""

from typing import Optional

from fastapi import APIRouter, Body, Depends, Query, status

from app.core.dependencies import (
    get_current_user,
    require_owned_business,
    require_owned_website,
)
from app.schemas.auth import UserResponse
from app.schemas.common import ErrorResponse
from app.schemas.publishing import (
    DashboardWebsitesResponse,
    PublishWebsiteRequest,
    PublishWebsiteResponse,
    ScopedWebsiteActionRequest,
    SlugUpdateRequest,
    SlugUpdateResponse,
    WebsitePublishStatusResponse,
)
from app.schemas.website import (
    WebsiteEditorResponse,
    WebsiteGenerateRequest,
    WebsiteListResponse,
    WebsiteRegenerateRequest,
    WebsiteResponse,
    WebsiteUpdateRequest,
    WebsiteVersionsResponse,
)
from app.services.auth_service import AuthService
from app.services.publishing_service import PublishingService
from app.services.website_editor_service import WebsiteEditorService
from app.services.website_generator import WebsiteGeneratorService

router = APIRouter(prefix="/websites", tags=["Websites"])


def get_website_generator_service() -> WebsiteGeneratorService:
    """Dependency provider for WebsiteGeneratorService (overrideable in tests)."""
    return WebsiteGeneratorService()


@router.post(
    "/generate",
    response_model=WebsiteResponse,
    status_code=status.HTTP_200_OK,
    responses={
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        409: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
    summary="Generate a structured website draft from an approved business profile",
)
async def generate_website(
    payload: WebsiteGenerateRequest,
    current_user: UserResponse = Depends(get_current_user),
    service: WebsiteGeneratorService = Depends(get_website_generator_service),
) -> WebsiteResponse:
    """Validate ownership & quota, then generate a versioned website specification."""
    await require_owned_business(payload.business_id, current_user)
    await AuthService.enforce_website_limit(current_user)
    return await service.generate_website(
        business_id=payload.business_id,
        preferences=payload.preferences,
    )


@router.get(
    "/dashboard",
    response_model=DashboardWebsitesResponse,
    status_code=status.HTTP_200_OK,
    responses={
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
    summary="List websites and publication overview for the business dashboard",
)
async def list_dashboard_websites(
    business_id: Optional[str] = Query(default=None),
    include_archived: bool = Query(default=True),
    current_user: UserResponse = Depends(get_current_user),
) -> DashboardWebsitesResponse:
    """Return enriched website cards strictly isolated to the authenticated owner."""
    return await PublishingService.list_dashboard_websites(
        business_id=business_id,
        owner_user_id=current_user.user_id,
        include_archived=include_archived,
    )


@router.get(
    "/business/{business_id}",
    response_model=WebsiteListResponse,
    status_code=status.HTTP_200_OK,
    responses={
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
    summary="List website drafts and versions for a business",
)
async def list_business_websites(
    business_id: str,
    current_user: UserResponse = Depends(get_current_user),
    service: WebsiteGeneratorService = Depends(get_website_generator_service),
) -> WebsiteListResponse:
    """Return latest website draft and version summaries for an owned business."""
    await require_owned_business(business_id, current_user)
    return await service.list_business_websites(business_id)


@router.get(
    "/{website_id}/editor",
    response_model=WebsiteEditorResponse,
    status_code=status.HTTP_200_OK,
    responses={
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
    summary="Load website specification, version history, and registry options for the editor",
)
async def get_website_editor_bundle(
    website_id: str,
    current_user: UserResponse = Depends(get_current_user),
) -> WebsiteEditorResponse:
    """Return latest website specification along with version history for the owner."""
    await require_owned_website(website_id, current_user)
    return await WebsiteEditorService.get_editor_bundle(website_id)


@router.get(
    "/{website_id}/versions",
    response_model=WebsiteVersionsResponse,
    status_code=status.HTTP_200_OK,
    responses={
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
    summary="List saved versions for a website",
)
async def list_website_versions(
    website_id: str,
    current_user: UserResponse = Depends(get_current_user),
) -> WebsiteVersionsResponse:
    """Return version history for an owned website draft."""
    await require_owned_website(website_id, current_user)
    return await WebsiteEditorService.list_versions(website_id)


@router.post(
    "/{website_id}/versions/{version_id}/restore",
    response_model=WebsiteResponse,
    status_code=status.HTTP_200_OK,
    responses={
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        409: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
    summary="Restore an earlier website version as a new current version",
)
async def restore_website_version(
    website_id: str,
    version_id: str,
    current_user: UserResponse = Depends(get_current_user),
) -> WebsiteResponse:
    """Restore an earlier version non-destructively after checking ownership."""
    await require_owned_website(website_id, current_user)
    return await WebsiteEditorService.restore_version(
        website_id=website_id,
        version_id=version_id,
    )


@router.patch(
    "/{website_id}",
    response_model=WebsiteResponse,
    status_code=status.HTTP_200_OK,
    responses={
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        409: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
    summary="Save visual editor updates as a new draft version",
)
async def update_website(
    website_id: str,
    payload: WebsiteUpdateRequest,
    current_user: UserResponse = Depends(get_current_user),
) -> WebsiteResponse:
    """Validate ownership and persist updated draft with concurrency control."""
    await require_owned_website(website_id, current_user)
    return await WebsiteEditorService.update_website(
        website_id=website_id,
        payload=payload,
    )


@router.get(
    "/{website_id}/publish-status",
    response_model=WebsitePublishStatusResponse,
    status_code=status.HTTP_200_OK,
    responses={
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
    summary="Retrieve publication status, public slug, and snapshot history",
)
async def get_website_publish_status(
    website_id: str,
    current_user: UserResponse = Depends(get_current_user),
) -> WebsitePublishStatusResponse:
    """Return publication lifecycle status for an owned website."""
    await require_owned_website(website_id, current_user)
    return await PublishingService.get_publish_status(website_id)


@router.post(
    "/{website_id}/publish",
    response_model=PublishWebsiteResponse,
    status_code=status.HTTP_200_OK,
    responses={
        400: {"model": ErrorResponse},
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        409: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
    summary="Publish an approved website version as an immutable public snapshot",
)
async def publish_website(
    website_id: str,
    payload: Optional[PublishWebsiteRequest] = Body(default=None),
    current_user: UserResponse = Depends(get_current_user),
) -> PublishWebsiteResponse:
    """Verify ownership, validate draft version, and publish an immutable snapshot."""
    await require_owned_website(website_id, current_user)
    return await PublishingService.publish_website(
        website_id=website_id,
        payload=payload or PublishWebsiteRequest(),
    )


@router.post(
    "/{website_id}/unpublish",
    response_model=WebsitePublishStatusResponse,
    status_code=status.HTTP_200_OK,
    responses={
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        409: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
    summary="Unpublish a live website while preserving drafts and history",
)
async def unpublish_website(
    website_id: str,
    payload: Optional[ScopedWebsiteActionRequest] = Body(default=None),
    current_user: UserResponse = Depends(get_current_user),
) -> WebsitePublishStatusResponse:
    """Verify ownership and remove public accessibility while preserving drafts."""
    await require_owned_website(website_id, current_user)
    return await PublishingService.unpublish_website(
        website_id=website_id,
        requested_business_id=payload.business_id if payload else None,
    )


@router.post(
    "/{website_id}/archive",
    response_model=WebsitePublishStatusResponse,
    status_code=status.HTTP_200_OK,
    responses={
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
    summary="Archive a website and disable any public link",
)
async def archive_website(
    website_id: str,
    payload: Optional[ScopedWebsiteActionRequest] = Body(default=None),
    current_user: UserResponse = Depends(get_current_user),
) -> WebsitePublishStatusResponse:
    """Verify ownership and archive a website non-destructively."""
    await require_owned_website(website_id, current_user)
    return await PublishingService.archive_website(
        website_id=website_id,
        requested_business_id=payload.business_id if payload else None,
    )


@router.post(
    "/{website_id}/unarchive",
    response_model=WebsitePublishStatusResponse,
    status_code=status.HTTP_200_OK,
    responses={
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        409: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
    summary="Restore an archived website back to draft or unpublished status",
)
async def unarchive_website(
    website_id: str,
    payload: Optional[ScopedWebsiteActionRequest] = Body(default=None),
    current_user: UserResponse = Depends(get_current_user),
) -> WebsitePublishStatusResponse:
    """Verify ownership and restore an archived website safely."""
    await require_owned_website(website_id, current_user)
    return await PublishingService.unarchive_website(
        website_id=website_id,
        requested_business_id=payload.business_id if payload else None,
    )


@router.post(
    "/{website_id}/slug",
    response_model=SlugUpdateResponse,
    status_code=status.HTTP_200_OK,
    responses={
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        409: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
    summary="Check slug availability or update the website's public slug",
)
async def update_website_slug(
    website_id: str,
    payload: SlugUpdateRequest,
    current_user: UserResponse = Depends(get_current_user),
) -> SlugUpdateResponse:
    """Verify ownership, format, and uniqueness, then check or update custom slug."""
    await require_owned_website(website_id, current_user)
    return await PublishingService.update_slug(
        website_id=website_id,
        payload=payload,
    )


@router.get(
    "/{website_id}",
    response_model=WebsiteResponse,
    status_code=status.HTTP_200_OK,
    responses={
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
    summary="Get a structured website specification",
)
async def get_website(
    website_id: str,
    version: Optional[int] = Query(default=None, ge=1),
    current_user: UserResponse = Depends(get_current_user),
    service: WebsiteGeneratorService = Depends(get_website_generator_service),
) -> WebsiteResponse:
    """Retrieve the latest (or specific) version of a website owned by current_user."""
    await require_owned_website(website_id, current_user, version=version)
    return await service.get_website(website_id, version=version)


@router.post(
    "/{website_id}/regenerate",
    response_model=WebsiteResponse,
    status_code=status.HTTP_200_OK,
    responses={
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        409: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
    summary="Regenerate a website draft while preserving previous versions",
)
async def regenerate_website(
    website_id: str,
    payload: Optional[WebsiteRegenerateRequest] = None,
    current_user: UserResponse = Depends(get_current_user),
    service: WebsiteGeneratorService = Depends(get_website_generator_service),
) -> WebsiteResponse:
    """Verify ownership and regenerate copy/layout without triggering paid AI images."""
    await require_owned_website(website_id, current_user)
    return await service.regenerate_website(
        website_id=website_id,
        preferences=payload.preferences if payload else None,
    )
