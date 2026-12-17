"""Public read-only endpoints for serving published website snapshots."""

from fastapi import APIRouter, status

from app.schemas.common import ErrorResponse
from app.schemas.publishing import PublicSiteResponse
from app.services.publishing_service import PublishingService

router = APIRouter(prefix="/public", tags=["Public Sites"])


@router.get(
    "/sites/{slug}",
    response_model=PublicSiteResponse,
    status_code=status.HTTP_200_OK,
    responses={
        404: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
    summary="Retrieve an actively published website snapshot by public slug",
)
async def get_public_site(slug: str) -> PublicSiteResponse:
    """Serve only explicitly published website snapshots; never expose private drafts."""
    return await PublishingService.get_public_site_by_slug(slug)
