"""Pydantic schemas for API and database health check responses."""

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field


class ApiHealthResponse(BaseModel):
    """Response model for GET /api/v1/health."""

    status: Literal["healthy"] = "healthy"
    service: str
    version: str
    environment: str
    timestamp: datetime


class DatabaseHealthResponse(BaseModel):
    """Response model for GET /api/v1/health/database."""

    status: Literal["healthy", "unhealthy"]
    api_status: Literal["healthy"] = "healthy"
    database_status: Literal["connected", "disconnected", "unconfigured"]
    database_name: str
    planned_collections: list[str] = Field(default_factory=list)
    latency_ms: Optional[float] = None
    message: str
    timestamp: datetime
