"""API v1 router aggregating all versioned endpoints."""

from fastapi import APIRouter

from app.api.v1.endpoints.asset_generation import router as asset_generation_router
from app.api.v1.endpoints.assets import router as assets_router
from app.api.v1.endpoints.auth import router as auth_router
from app.api.v1.endpoints.businesses import router as businesses_router
from app.api.v1.endpoints.discovery import router as discovery_router
from app.api.v1.endpoints.health import router as health_router
from app.api.v1.endpoints.profiles import router as profiles_router
from app.api.v1.endpoints.public_sites import router as public_sites_router
from app.api.v1.endpoints.websites import router as websites_router

api_v1_router = APIRouter()
api_v1_router.include_router(health_router)
api_v1_router.include_router(auth_router)
api_v1_router.include_router(businesses_router)
api_v1_router.include_router(discovery_router)
api_v1_router.include_router(profiles_router)
api_v1_router.include_router(websites_router)
api_v1_router.include_router(asset_generation_router)
api_v1_router.include_router(assets_router)
api_v1_router.include_router(public_sites_router)
