"""FastAPI authentication and resource-ownership authorization dependencies."""

from typing import Any, Optional

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.exceptions import AppException
from app.database.mongodb import mongodb_manager
from app.models.conversation import CONVERSATIONS_COLLECTION
from app.schemas.auth import UserResponse
from app.schemas.business import BusinessResponse
from app.schemas.website import WebsiteResponse
from app.services.auth_service import AuthService
from app.services.business_service import BusinessService
from app.services.website_persistence import WebsitePersistenceService

_BEARER_SCHEME = HTTPBearer(auto_error=False)


async def get_current_user_and_token(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_BEARER_SCHEME),
) -> tuple[UserResponse, dict]:
    """Require a valid, non-revoked Bearer JWT and return (UserResponse, claims)."""
    if credentials is None or credentials.scheme.lower() != "bearer" or not credentials.credentials:
        raise AppException(
            message="Please sign in to access your workspace.",
            status_code=401,
            code="AUTHENTICATION_REQUIRED",
        )
    return await AuthService.authenticate_token(credentials.credentials)


async def get_current_user(
    auth_result: tuple[UserResponse, dict] = Depends(get_current_user_and_token),
) -> UserResponse:
    """Return the authenticated UserResponse."""
    return auth_result[0]


async def require_owned_business(
    business_id: str,
    user: UserResponse,
    *,
    business_service: Any = BusinessService,
) -> BusinessResponse:
    """Verify the business exists and is strictly owned by the authenticated user."""
    business = await business_service.get_business_by_id(business_id)
    if not business.owner_user_id or business.owner_user_id != user.user_id:
        raise AppException(
            message="You do not have permission to access this business.",
            status_code=403,
            code="RESOURCE_OWNERSHIP_MISMATCH",
        )
    return business


async def require_owned_website(
    website_id: str,
    user: UserResponse,
    *,
    version: Optional[int] = None,
    website_service: Any = WebsitePersistenceService,
    business_service: Any = BusinessService,
) -> tuple[WebsiteResponse, BusinessResponse]:
    """Verify website exists and its parent business belongs to the authenticated user."""
    website = await website_service.get_website_by_id(website_id, version=version)
    business = await require_owned_business(
        website.business_id,
        user,
        business_service=business_service,
    )
    return website, business


async def require_owned_conversation(
    conversation_id: str,
    user: UserResponse,
) -> str:
    """Verify discovery conversation belongs to a business owned by the authenticated user."""
    if not mongodb_manager.is_configured or mongodb_manager.client is None:
        raise AppException(
            message="Database service is currently unavailable.",
            status_code=503,
            code="DATABASE_UNAVAILABLE",
        )
    col = mongodb_manager.get_collection(CONVERSATIONS_COLLECTION)
    doc = await col.find_one({"_id": conversation_id.strip()}, {"business_id": 1})
    if doc is None:
        raise AppException(
            message="Discovery conversation was not found.",
            status_code=404,
            code="CONVERSATION_NOT_FOUND",
        )
    await require_owned_business(doc["business_id"], user)
    return doc["business_id"]
