"""MongoDB document mapping and indexes for users and revoked JWT tokens."""

from datetime import datetime, timezone
from typing import Any, Optional
from uuid import uuid4

from pymongo.asynchronous.collection import AsyncCollection

from app.schemas.auth import UserRegisterRequest, UserResponse

USERS_COLLECTION = "users"
REVOKED_TOKENS_COLLECTION = "revoked_tokens"


def generate_user_id() -> str:
    """Generate a URL-safe unique user identifier."""
    return f"usr_{uuid4().hex[:12]}"


def build_user_document(
    payload: UserRegisterRequest,
    *,
    password_hash: str,
) -> dict[str, Any]:
    """Create a normalized user document without plaintext password."""
    now = datetime.now(timezone.utc)
    return {
        "user_id": generate_user_id(),
        "full_name": payload.full_name,
        "email": str(payload.email).strip().lower(),
        "company_role": payload.company_role,
        "password_hash": password_hash,
        "plan_id": "starter_demo",
        "plan_name": "Starter Demo Plan",
        "is_active": True,
        "created_at": now,
        "updated_at": now,
        "last_login_at": now,
    }


def serialize_user_document(doc: dict[str, Any]) -> UserResponse:
    """Map a users document into a safe UserResponse (strips password_hash & _id)."""
    return UserResponse(
        user_id=doc["user_id"],
        full_name=doc["full_name"],
        email=doc["email"],
        company_role=doc.get("company_role"),
        plan_id="starter_demo",
        plan_name=doc.get("plan_name") or "Starter Demo Plan",
        is_active=bool(doc.get("is_active", True)),
        created_at=doc["created_at"],
        updated_at=doc["updated_at"],
        last_login_at=doc.get("last_login_at"),
    )


async def ensure_user_indexes(
    users_col: AsyncCollection,
    revoked_col: Optional[AsyncCollection] = None,
) -> None:
    """Ensure unique indexes for user accounts and TTL index for revoked tokens."""
    await users_col.create_index("user_id", unique=True)
    await users_col.create_index("email", unique=True)
    if revoked_col is not None:
        await revoked_col.create_index("jti", unique=True)
        await revoked_col.create_index("expires_at", expireAfterSeconds=0)
