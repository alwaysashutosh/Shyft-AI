"""Discovery conversation API endpoints (authenticated and owner-scoped)."""

from fastapi import APIRouter, Depends, status

from app.core.dependencies import (
    get_current_user,
    require_owned_business,
    require_owned_conversation,
)
from app.schemas.auth import UserResponse
from app.schemas.common import ErrorResponse
from app.schemas.discovery import (
    DiscoveryAnswerRequest,
    DiscoveryProgressResponse,
    DiscoverySessionResponse,
    DiscoveryStartRequest,
)
from app.services.discovery_engine import DiscoveryEngine

router = APIRouter(prefix="/discovery", tags=["Discovery"])


def get_discovery_engine() -> DiscoveryEngine:
    """Dependency provider for DiscoveryEngine (easy to override in tests)."""
    return DiscoveryEngine()


@router.post(
    "/start",
    response_model=DiscoverySessionResponse,
    status_code=status.HTTP_200_OK,
    responses={
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
    summary="Start or resume a discovery session",
)
async def start_discovery(
    payload: DiscoveryStartRequest,
    current_user: UserResponse = Depends(get_current_user),
    engine: DiscoveryEngine = Depends(get_discovery_engine),
) -> DiscoverySessionResponse:
    """Create a new discovery conversation for an owned business or resume an existing one."""
    await require_owned_business(payload.business_id, current_user)
    return await engine.start_or_resume(payload.business_id)


@router.post(
    "/answer",
    response_model=DiscoverySessionResponse,
    status_code=status.HTTP_200_OK,
    responses={
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        409: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
    summary="Submit an answer and advance discovery",
)
async def submit_discovery_answer(
    payload: DiscoveryAnswerRequest,
    current_user: UserResponse = Depends(get_current_user),
    engine: DiscoveryEngine = Depends(get_discovery_engine),
) -> DiscoverySessionResponse:
    """Validate ownership and persist an answer, then return the next question or completion state."""
    await require_owned_conversation(payload.conversation_id, current_user)
    return await engine.submit_answer(
        conversation_id=payload.conversation_id,
        question_id=payload.question_id,
        answer=payload.answer,
    )


@router.get(
    "/{conversation_id}",
    response_model=DiscoverySessionResponse,
    status_code=status.HTTP_200_OK,
    responses={
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
    summary="Get discovery conversation details",
)
async def get_discovery_conversation(
    conversation_id: str,
    current_user: UserResponse = Depends(get_current_user),
    engine: DiscoveryEngine = Depends(get_discovery_engine),
) -> DiscoverySessionResponse:
    """Retrieve conversation history, collected info, status, and progress for the owner."""
    await require_owned_conversation(conversation_id, current_user)
    return await engine.get_conversation(conversation_id)


@router.get(
    "/{conversation_id}/progress",
    response_model=DiscoveryProgressResponse,
    status_code=status.HTTP_200_OK,
    responses={
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
    summary="Get discovery progress",
)
async def get_discovery_progress(
    conversation_id: str,
    current_user: UserResponse = Depends(get_current_user),
    engine: DiscoveryEngine = Depends(get_discovery_engine),
) -> DiscoveryProgressResponse:
    """Return completion progress and missing mandatory fields for the owner."""
    await require_owned_conversation(conversation_id, current_user)
    return await engine.get_progress(conversation_id)
