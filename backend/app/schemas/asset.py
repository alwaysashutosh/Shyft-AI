"""Pydantic schemas for verified media asset uploads and metadata."""

from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel

AssetSource = Literal["upload", "kie_ai"]


class AssetResponse(BaseModel):
    """Metadata returned for an uploaded or ingested image asset."""

    asset_id: str
    business_id: str
    website_id: Optional[str] = None
    filename: str
    content_type: str
    size_bytes: int
    url: str
    created_at: datetime
    source: AssetSource = "upload"
    storage_provider: str = "local"
    storage_key: Optional[str] = None
    generation_job_id: Optional[str] = None
    generation_metadata: Optional[dict[str, Any]] = None


class AssetListResponse(BaseModel):
    """List of uploaded image assets belonging to a business."""

    business_id: str
    assets: list[AssetResponse] = []
