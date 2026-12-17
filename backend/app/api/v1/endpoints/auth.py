"""Authentication, session management, account profile, and demo usage endpoints."""

from fastapi import APIRouter, Depends, Request, status

from app.core.dependencies import get_current_user, get_current_user_and_token
from app.schemas.auth import (
    AccountUpdateRequest,
    AuthSessionResponse,
    LogoutResponse,
    PlanUsageResponse,
    UserLoginRequest,
    UserRegisterRequest,
    UserResponse,
)
from app.schemas.common import ErrorResponse
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _client_key(request: Request) -> str:
    if request.client and request.client.host:
        return request.client.host
    return "unknown"


@router.post(
    "/register",
    response_model=AuthSessionResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        409: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
        429: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
    summary="Register a new business owner account",
)
async def register(
    payload: UserRegisterRequest,
    request: Request,
) -> AuthSessionResponse:
    """Create a user account with salted PBKDF2 password hashing and issue a session token."""
    return await AuthService.register_user(payload, client_key=_client_key(request))


@router.post(
    "/login",
    response_model=AuthSessionResponse,
    status_code=status.HTTP_200_OK,
    responses={
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
        429: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
    summary="Sign in with email and password",
)
async def login(
    payload: UserLoginRequest,
    request: Request,
) -> AuthSessionResponse:
    """Verify credentials and issue a signed JWT session token."""
    return await AuthService.login_user(payload, client_key=_client_key(request))


@router.post(
    "/logout",
    response_model=LogoutResponse,
    status_code=status.HTTP_200_OK,
    responses={401: {"model": ErrorResponse}},
    summary="Sign out and revoke the active session token",
)
async def logout(
    auth_result: tuple[UserResponse, dict] = Depends(get_current_user_and_token),
) -> LogoutResponse:
    """Revoke the current JWT token on the server."""
    return await AuthService.logout_token(auth_result[1])


@router.get(
    "/me",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    responses={401: {"model": ErrorResponse}},
    summary="Get the authenticated user profile",
)
async def get_me(
    current_user: UserResponse = Depends(get_current_user),
) -> UserResponse:
    """Return the signed-in user's account profile."""
    return current_user


@router.patch(
    "/me",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    responses={
        401: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
    summary="Update basic account information",
)
async def update_me(
    payload: AccountUpdateRequest,
    current_user: UserResponse = Depends(get_current_user),
) -> UserResponse:
    """Update display name and role for the signed-in owner."""
    return await AuthService.update_account(current_user.user_id, payload)


@router.get(
    "/usage",
    response_model=PlanUsageResponse,
    status_code=status.HTTP_200_OK,
    responses={
        401: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
    summary="Get starter demo plan and resource usage counters",
)
async def get_plan_usage(
    current_user: UserResponse = Depends(get_current_user),
) -> PlanUsageResponse:
    """Return live account-scoped business, website, asset, and AI credit usage counters."""
    return await AuthService.get_plan_usage(current_user)
