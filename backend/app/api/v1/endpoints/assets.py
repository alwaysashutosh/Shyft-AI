"""Image asset upload and retrieval API endpoints (authenticated uploads, public image delivery)."""

from typing import Optional

from fastapi import APIRouter, Depends, File, Form, Query, Response, UploadFile, status
from fastapi.responses import FileResponse

from app.core.dependencies import get_current_user, require_owned_business
from app.schemas.asset import AssetListResponse, AssetResponse
from app.schemas.auth import UserResponse
from app.schemas.common import ErrorResponse
from app.services.asset_service import AssetService

router = APIRouter(prefix="/assets", tags=["Media Assets"])


@router.post(
    "/upload",
    response_model=AssetResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        413: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
    summary="Upload a validated image asset",
)
async def upload_image_asset(
    file: UploadFile = File(...),
    business_id: str = Form(...),
    website_id: Optional[str] = Form(default=None),
    current_user: UserResponse = Depends(get_current_user),
) -> AssetResponse:
    """Validate ownership and store a PNG, JPG, or WEBP image asset for use in the visual editor."""
    await require_owned_business(business_id, current_user)
    return await AssetService.upload_image(
        file=file,
        business_id=business_id,
        website_id=website_id,
    )


@router.get(
    "/business/{business_id}",
    response_model=AssetListResponse,
    status_code=status.HTTP_200_OK,
    responses={
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
    summary="List uploaded and generated image assets for a business",
)
async def list_business_assets(
    business_id: str,
    current_user: UserResponse = Depends(get_current_user),
) -> AssetListResponse:
    """Return verified image assets strictly owned by current_user's business."""
    await require_owned_business(business_id, current_user)
    return await AssetService.list_business_assets(business_id)


@router.get(
    "/{asset_id}/metadata",
    response_model=AssetResponse,
    status_code=status.HTTP_200_OK,
    responses={
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
    summary="Get metadata for a single business-owned image asset",
)
async def get_asset_metadata(
    asset_id: str,
    business_id: str = Query(..., min_length=3, max_length=64),
    current_user: UserResponse = Depends(get_current_user),
) -> AssetResponse:
    """Return safe asset and generation metadata without exposing disk paths or temporary URLs."""
    await require_owned_business(business_id, current_user)
    return await AssetService.get_business_asset(asset_id, business_id=business_id)


@router.get(
    "/{asset_id}",
    responses={
        404: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
    summary="Serve a verified image asset",
)
async def get_image_asset(asset_id: str) -> Response:
    """Serve validated image bytes by asset_id so published sites and previews load cleanly."""
    file_path, raw_bytes, content_type, _filename = await AssetService.get_asset_content(asset_id)
    headers = {"Cache-Control": "public, max-age=86400"}
    if file_path is not None:
        return FileResponse(
            path=file_path,
            media_type=content_type,
            headers=headers,
        )
    return Response(
        content=raw_bytes or b"",
        media_type=content_type,
        headers=headers,
    )
