"""Shared real-JWT registration and cleanup helpers for integration tests."""

from datetime import datetime, timezone
from uuid import uuid4

import certifi
from fastapi.testclient import TestClient
from pymongo import MongoClient

from app.core.config import get_settings
from app.models.user import REVOKED_TOKENS_COLLECTION, USERS_COLLECTION
from app.schemas.auth import UserResponse


def sample_test_user(user_id: str = "usr_test_owner") -> UserResponse:
    """In-memory UserResponse for offline/mocked unit test harnesses."""
    now = datetime.now(timezone.utc)
    return UserResponse(
        user_id=user_id,
        full_name="Test Owner",
        email="owner@shyft-test.local",
        company_role="Owner",
        created_at=now,
        updated_at=now,
        last_login_at=now,
    )


def register_and_authenticate_client(
    client: TestClient,
    created_user_ids: list[str],
    *,
    full_name: str = "Test Business Owner",
    email: str | None = None,
    password: str = "ShyftPass123",
) -> dict:
    """Register a real user via /api/v1/auth/register and attach Bearer header to client."""
    resolved_email = email or f"shyft-test-{uuid4().hex[:10]}@example.in"
    res = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": full_name,
            "email": resolved_email,
            "password": password,
            "company_role": "Business Owner",
        },
    )
    if res.status_code != 201:
        raise AssertionError(f"Failed registering test user ({res.status_code}): {res.text}")
    body = res.json()
    created_user_ids.append(body["user"]["user_id"])
    client.headers.update({"Authorization": f"Bearer {body['access_token']}"})
    return body


def cleanup_test_users_sync(user_ids: list[str]) -> None:
    """Delete test users from MongoDB Atlas after integration tests finish."""
    if not user_ids:
        return
    settings = get_settings()
    if not settings.is_mongodb_configured:
        return
    client = MongoClient(
        settings.MONGODB_URI,
        tlsCAFile=certifi.where(),
        serverSelectionTimeoutMS=5000,
    )
    try:
        db = client[settings.DATABASE_NAME]
        db[USERS_COLLECTION].delete_many({"user_id": {"$in": user_ids}})
    finally:
        client.close()


async def cleanup_test_users_async(db_manager, user_ids: list[str]) -> None:
    """Async cleanup helper using an already connected mongodb_manager."""
    if not user_ids:
        return
    await db_manager.get_collection(USERS_COLLECTION).delete_many({"user_id": {"$in": user_ids}})
    await db_manager.get_collection(REVOKED_TOKENS_COLLECTION).delete_many(
        {"jti": {"$in": []}}
    )
