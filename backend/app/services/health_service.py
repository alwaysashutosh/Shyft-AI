"""Health-check service for API availability and MongoDB connectivity."""

import logging
import time
from datetime import datetime, timezone

from pymongo.errors import PyMongoError

from app.core.config import Settings
from app.database.mongodb import PLANNED_COLLECTIONS, mongodb_manager
from app.schemas.health import ApiHealthResponse, DatabaseHealthResponse

logger = logging.getLogger("shyft_studio.health")


class HealthService:
    """Service layer for API and database health checks."""

    @staticmethod
    def get_api_health(settings: Settings) -> ApiHealthResponse:
        """Return API availability status independent of database state."""
        return ApiHealthResponse(
            status="healthy",
            service=settings.APP_NAME,
            version=settings.APP_VERSION,
            environment=settings.ENVIRONMENT,
            timestamp=datetime.now(timezone.utc),
        )

    @staticmethod
    async def get_database_health(settings: Settings) -> tuple[DatabaseHealthResponse, int]:
        """Verify MongoDB connectivity and return response payload with HTTP status code."""
        now = datetime.now(timezone.utc)
        planned = list(PLANNED_COLLECTIONS)

        if not mongodb_manager.is_configured:
            return (
                DatabaseHealthResponse(
                    status="unhealthy",
                    api_status="healthy",
                    database_status="unconfigured",
                    database_name=settings.DATABASE_NAME,
                    planned_collections=planned,
                    latency_ms=None,
                    message="MONGODB_URI is not configured.",
                    timestamp=now,
                ),
                503,
            )

        start_time = time.perf_counter()
        try:
            reachable = await mongodb_manager.ping()
            latency_ms = round((time.perf_counter() - start_time) * 1000, 2)

            if not reachable:
                return (
                    DatabaseHealthResponse(
                        status="unhealthy",
                        api_status="healthy",
                        database_status="disconnected",
                        database_name=settings.DATABASE_NAME,
                        planned_collections=planned,
                        latency_ms=None,
                        message="MongoDB client is not initialized.",
                        timestamp=now,
                    ),
                    503,
                )

            return (
                DatabaseHealthResponse(
                    status="healthy",
                    api_status="healthy",
                    database_status="connected",
                    database_name=settings.DATABASE_NAME,
                    planned_collections=planned,
                    latency_ms=latency_ms,
                    message="MongoDB connection is healthy.",
                    timestamp=now,
                ),
                200,
            )
        except PyMongoError as exc:
            logger.warning("Database health check failed: %s", exc.__class__.__name__)
            return (
                DatabaseHealthResponse(
                    status="unhealthy",
                    api_status="healthy",
                    database_status="disconnected",
                    database_name=settings.DATABASE_NAME,
                    planned_collections=planned,
                    latency_ms=None,
                    message=f"MongoDB connection failed ({exc.__class__.__name__}).",
                    timestamp=now,
                ),
                503,
            )
