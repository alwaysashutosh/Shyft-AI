"""Health check API endpoints."""

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse

from app.core.config import Settings, get_settings
from app.schemas.health import ApiHealthResponse, DatabaseHealthResponse
from app.services.health_service import HealthService

router = APIRouter(prefix="/health", tags=["Health"])


@router.get(
    "",
    response_model=ApiHealthResponse,
    summary="Check API availability",
)
async def check_api_health(
    settings: Settings = Depends(get_settings),
) -> ApiHealthResponse:
    """Return API liveness status independent of MongoDB connectivity."""
    return HealthService.get_api_health(settings)


@router.get(
    "/database",
    response_model=DatabaseHealthResponse,
    responses={503: {"model": DatabaseHealthResponse}},
    summary="Check MongoDB connectivity",
)
async def check_database_health(
    settings: Settings = Depends(get_settings),
) -> JSONResponse:
    """Verify MongoDB connection health and return 200 if connected or 503 otherwise."""
    payload, status_code = await HealthService.get_database_health(settings)
    return JSONResponse(status_code=status_code, content=payload.model_dump(mode="json"))
