"""User authentication, salted PBKDF2 password hashing, JWT tokens, and demo usage limits."""

import base64
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import json
import logging
import secrets
from typing import Any, Optional
from uuid import uuid4

from pymongo import ReturnDocument
from pymongo.asynchronous.collection import AsyncCollection
from pymongo.errors import DuplicateKeyError, PyMongoError

from app.core.config import Settings, get_settings
from app.core.exceptions import AppException
from app.database.mongodb import mongodb_manager
from app.models.asset import MEDIA_ASSETS_COLLECTION
from app.models.business import BUSINESSES_COLLECTION
from app.models.generation_job import ASSET_GENERATION_JOBS_COLLECTION
from app.models.publishing import WEBSITE_PUBLICATIONS_COLLECTION
from app.models.user import (
    REVOKED_TOKENS_COLLECTION,
    USERS_COLLECTION,
    build_user_document,
    serialize_user_document,
)
from app.models.website import WEBSITES_COLLECTION
from app.schemas.auth import (
    AccountUpdateRequest,
    AuthSessionResponse,
    LogoutResponse,
    PlanUsageResponse,
    UserLoginRequest,
    UserRegisterRequest,
    UserResponse,
)

logger = logging.getLogger("shyft_studio.auth")

PBKDF2_ITERATIONS = 310_000
_EPHEMERAL_SECRET = secrets.token_urlsafe(32)


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_decode(segment: str) -> bytes:
    padding = "=" * (-len(segment) % 4)
    return base64.urlsafe_b64decode(f"{segment}{padding}".encode("ascii"))


class AuthRateLimiter:
    """In-memory sliding-window rate limiter protecting auth endpoints."""

    def __init__(self) -> None:
        self._attempts: dict[str, deque[datetime]] = defaultdict(deque)

    def check(self, key: str, *, max_attempts: int, window_seconds: int) -> None:
        now = datetime.now(timezone.utc)
        cutoff = now - timedelta(seconds=window_seconds)
        bucket = self._attempts[key]
        while bucket and bucket[0] < cutoff:
            bucket.popleft()
        if len(bucket) >= max_attempts:
            raise AppException(
                message="Too many authentication attempts. Please wait a minute and try again.",
                status_code=429,
                code="AUTH_RATE_LIMITED",
                details={"retry_after_seconds": window_seconds},
            )
        bucket.append(now)


_AUTH_LIMITER = AuthRateLimiter()


class AuthService:
    """Handles password hashing, HS256 JWT sessions, revocation, account updates, and usage limits."""

    @staticmethod
    def _get_signing_key(settings: Optional[Settings] = None) -> bytes:
        cfg = settings or get_settings()
        configured = cfg.AUTH_SECRET_KEY.get_secret_value().strip()
        secret = configured or _EPHEMERAL_SECRET
        return secret.encode("utf-8")

    @staticmethod
    def hash_password(password: str) -> str:
        """Hash password using salted PBKDF2-HMAC-SHA256."""
        salt = secrets.token_bytes(16)
        digest = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt,
            PBKDF2_ITERATIONS,
        )
        return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${_b64url_encode(salt)}${_b64url_encode(digest)}"

    @staticmethod
    def verify_password(password: str, encoded_hash: str) -> bool:
        """Verify plaintext password against stored PBKDF2 hash in constant time."""
        try:
            scheme, iter_str, salt_b64, digest_b64 = encoded_hash.split("$", 3)
            if scheme != "pbkdf2_sha256":
                return False
            iterations = int(iter_str)
            salt = _b64url_decode(salt_b64)
            expected = _b64url_decode(digest_b64)
        except Exception:
            return False

        actual = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt,
            iterations,
        )
        return hmac.compare_digest(actual, expected)

    @classmethod
    def create_access_token(
        cls,
        user_id: str,
        *,
        settings: Optional[Settings] = None,
    ) -> tuple[str, datetime, str]:
        """Issue a signed HS256 JWT with jti and expiration."""
        cfg = settings or get_settings()
        now = datetime.now(timezone.utc)
        expires_at = now + timedelta(hours=cfg.AUTH_TOKEN_EXPIRE_HOURS)
        jti = uuid4().hex

        header = {"alg": "HS256", "typ": "JWT"}
        payload = {
            "sub": user_id,
            "jti": jti,
            "iat": int(now.timestamp()),
            "exp": int(expires_at.timestamp()),
        }
        signing_input = (
            f"{_b64url_encode(json.dumps(header, separators=(',', ':')).encode('utf-8'))}."
            f"{_b64url_encode(json.dumps(payload, separators=(',', ':')).encode('utf-8'))}"
        )
        signature = hmac.new(
            cls._get_signing_key(cfg),
            signing_input.encode("ascii"),
            hashlib.sha256,
        ).digest()
        return f"{signing_input}.{_b64url_encode(signature)}", expires_at, jti

    @classmethod
    def decode_access_token(
        cls,
        token: str,
        *,
        settings: Optional[Settings] = None,
    ) -> dict[str, Any]:
        """Decode and cryptographically validate an HS256 JWT."""
        cfg = settings or get_settings()
        parts = (token or "").strip().split(".")
        if len(parts) != 3:
            raise AppException(
                message="Your session token is invalid. Please sign in again.",
                status_code=401,
                code="INVALID_TOKEN",
            )
        header_b64, payload_b64, sig_b64 = parts
        signing_input = f"{header_b64}.{payload_b64}"
        expected_sig = hmac.new(
            cls._get_signing_key(cfg),
            signing_input.encode("ascii"),
            hashlib.sha256,
        ).digest()
        try:
            provided_sig = _b64url_decode(sig_b64)
            if not hmac.compare_digest(provided_sig, expected_sig):
                raise ValueError("Signature mismatch")
            header = json.loads(_b64url_decode(header_b64).decode("utf-8"))
            payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
        except Exception as exc:
            raise AppException(
                message="Your session token is invalid. Please sign in again.",
                status_code=401,
                code="INVALID_TOKEN",
            ) from exc

        if header.get("alg") != "HS256" or not payload.get("sub") or not payload.get("jti"):
            raise AppException(
                message="Your session token is invalid. Please sign in again.",
                status_code=401,
                code="INVALID_TOKEN",
            )

        now_ts = int(datetime.now(timezone.utc).timestamp())
        exp = payload.get("exp")
        if not isinstance(exp, int) or exp < now_ts:
            raise AppException(
                message="Your session has expired. Please sign in again.",
                status_code=401,
                code="TOKEN_EXPIRED",
            )
        return payload

    @staticmethod
    def _get_collections() -> tuple[AsyncCollection, AsyncCollection]:
        if not mongodb_manager.is_configured or mongodb_manager.client is None:
            raise AppException(
                message="Database service is currently unavailable. Please try again shortly.",
                status_code=503,
                code="DATABASE_UNAVAILABLE",
            )
        return (
            mongodb_manager.get_collection(USERS_COLLECTION),
            mongodb_manager.get_collection(REVOKED_TOKENS_COLLECTION),
        )

    @classmethod
    async def register_user(
        cls,
        payload: UserRegisterRequest,
        *,
        client_key: str = "anonymous",
    ) -> AuthSessionResponse:
        """Register a new user account and issue a session token."""
        settings = get_settings()
        _AUTH_LIMITER.check(
            f"register:{client_key}",
            max_attempts=settings.AUTH_RATE_LIMIT_MAX_ATTEMPTS,
            window_seconds=settings.AUTH_RATE_LIMIT_WINDOW_SECONDS,
        )
        users_col, _ = cls._get_collections()
        password_hash = cls.hash_password(payload.password)
        doc = build_user_document(payload, password_hash=password_hash)

        try:
            await users_col.insert_one(doc)
        except DuplicateKeyError as exc:
            raise AppException(
                message="An account with this email address already exists.",
                status_code=409,
                code="EMAIL_ALREADY_REGISTERED",
            ) from exc
        except PyMongoError as exc:
            logger.error("Failed registering user: %s", exc.__class__.__name__)
            raise AppException(
                message="Unable to create your account right now.",
                status_code=503,
                code="DATABASE_WRITE_FAILED",
            ) from exc

        user = serialize_user_document(doc)
        token, expires_at, _ = cls.create_access_token(user.user_id, settings=settings)
        logger.info("Registered user '%s'.", user.user_id)
        return AuthSessionResponse(access_token=token, expires_at=expires_at, user=user)

    @classmethod
    async def login_user(
        cls,
        payload: UserLoginRequest,
        *,
        client_key: str = "anonymous",
    ) -> AuthSessionResponse:
        """Authenticate email + password and return a fresh session token."""
        settings = get_settings()
        email = str(payload.email).strip().lower()
        _AUTH_LIMITER.check(
            f"login:{client_key}:{email}",
            max_attempts=settings.AUTH_RATE_LIMIT_MAX_ATTEMPTS,
            window_seconds=settings.AUTH_RATE_LIMIT_WINDOW_SECONDS,
        )

        users_col, _ = cls._get_collections()
        try:
            doc = await users_col.find_one({"email": email})
        except PyMongoError as exc:
            logger.error("Failed reading user during login: %s", exc.__class__.__name__)
            raise AppException(
                message="Unable to verify sign-in right now.",
                status_code=503,
                code="DATABASE_READ_FAILED",
            ) from exc

        if doc is None or not cls.verify_password(payload.password, str(doc.get("password_hash") or "")):
            raise AppException(
                message="Invalid email address or password.",
                status_code=401,
                code="INVALID_CREDENTIALS",
            )

        if not bool(doc.get("is_active", True)):
            raise AppException(
                message="This account is currently inactive.",
                status_code=403,
                code="ACCOUNT_INACTIVE",
            )

        now = datetime.now(timezone.utc)
        try:
            updated = await users_col.find_one_and_update(
                {"user_id": doc["user_id"]},
                {"$set": {"last_login_at": now, "updated_at": now}},
                return_document=ReturnDocument.AFTER,
            )
        except PyMongoError:
            updated = doc

        user = serialize_user_document(updated or doc)
        token, expires_at, _ = cls.create_access_token(user.user_id, settings=settings)
        logger.info("Authenticated user '%s'.", user.user_id)
        return AuthSessionResponse(access_token=token, expires_at=expires_at, user=user)

    @classmethod
    async def authenticate_token(cls, token: str) -> tuple[UserResponse, dict[str, Any]]:
        """Validate JWT signature, expiration, revocation status, and active user record."""
        payload = cls.decode_access_token(token)
        users_col, revoked_col = cls._get_collections()
        user_id = str(payload["sub"])
        jti = str(payload["jti"])

        try:
            revoked = await revoked_col.find_one({"jti": jti}, {"_id": 1})
            if revoked is not None:
                raise AppException(
                    message="Your session has ended. Please sign in again.",
                    status_code=401,
                    code="TOKEN_REVOKED",
                )
            doc = await users_col.find_one({"user_id": user_id})
        except AppException:
            raise
        except PyMongoError as exc:
            logger.error("Failed validating auth session: %s", exc.__class__.__name__)
            raise AppException(
                message="Unable to validate session right now.",
                status_code=503,
                code="DATABASE_READ_FAILED",
            ) from exc

        if doc is None or not bool(doc.get("is_active", True)):
            raise AppException(
                message="Authenticated user account was not found.",
                status_code=401,
                code="USER_NOT_FOUND",
            )

        return serialize_user_document(doc), payload

    @classmethod
    async def logout_token(cls, token_payload: dict[str, Any]) -> LogoutResponse:
        """Revoke the active JWT jti until its natural expiry."""
        _, revoked_col = cls._get_collections()
        jti = str(token_payload["jti"])
        exp_ts = int(token_payload["exp"])
        expires_at = datetime.fromtimestamp(exp_ts, tz=timezone.utc)
        try:
            await revoked_col.update_one(
                {"jti": jti},
                {"$setOnInsert": {"jti": jti, "expires_at": expires_at}},
                upsert=True,
            )
        except PyMongoError as exc:
            logger.warning("Failed persisting revoked token: %s", exc.__class__.__name__)
        return LogoutResponse(success=True, message="Signed out cleanly.")

    @classmethod
    async def update_account(
        cls,
        user_id: str,
        payload: AccountUpdateRequest,
    ) -> UserResponse:
        """Update non-privileged account fields (full_name, company_role)."""
        users_col, _ = cls._get_collections()
        now = datetime.now(timezone.utc)
        try:
            updated = await users_col.find_one_and_update(
                {"user_id": user_id},
                {
                    "$set": {
                        "full_name": payload.full_name,
                        "company_role": payload.company_role,
                        "updated_at": now,
                    }
                },
                return_document=ReturnDocument.AFTER,
            )
        except PyMongoError as exc:
            logger.error("Failed updating user '%s': %s", user_id, exc.__class__.__name__)
            raise AppException(
                message="Unable to update your account details right now.",
                status_code=503,
                code="DATABASE_WRITE_FAILED",
            ) from exc

        if updated is None:
            raise AppException(
                message="User account was not found.",
                status_code=404,
                code="USER_NOT_FOUND",
            )
        return serialize_user_document(updated)

    @classmethod
    async def get_owned_business_ids(cls, user_id: str) -> list[str]:
        """Return all business_ids strictly owned by user_id."""
        if not mongodb_manager.is_configured or mongodb_manager.client is None:
            return []
        businesses_col = mongodb_manager.get_collection(BUSINESSES_COLLECTION)
        cursor = businesses_col.find({"owner_user_id": user_id}, {"business_id": 1, "_id": 0})
        docs = await cursor.to_list(length=500)
        return [d["business_id"] for d in docs if d.get("business_id")]

    @classmethod
    async def enforce_business_limit(cls, user: UserResponse) -> None:
        """Enforce starter demo business quota server-side."""
        settings = get_settings()
        businesses_col = mongodb_manager.get_collection(BUSINESSES_COLLECTION)
        count = await businesses_col.count_documents({"owner_user_id": user.user_id})
        if count >= settings.DEMO_PLAN_MAX_BUSINESSES:
            raise AppException(
                message=(
                    f"Starter Demo Plan allows up to {settings.DEMO_PLAN_MAX_BUSINESSES} businesses per account."
                ),
                status_code=403,
                code="PLAN_BUSINESS_LIMIT_REACHED",
            )

    @classmethod
    async def enforce_website_limit(cls, user: UserResponse) -> None:
        """Enforce starter demo website quota across all businesses owned by user."""
        settings = get_settings()
        biz_ids = await cls.get_owned_business_ids(user.user_id)
        if not biz_ids:
            return
        websites_col = mongodb_manager.get_collection(WEBSITES_COLLECTION)
        count = await websites_col.count_documents(
            {"business_id": {"$in": biz_ids}, "is_latest": True}
        )
        if count >= settings.DEMO_PLAN_MAX_WEBSITES:
            raise AppException(
                message=(
                    f"Starter Demo Plan allows up to {settings.DEMO_PLAN_MAX_WEBSITES} websites per account."
                ),
                status_code=403,
                code="PLAN_WEBSITE_LIMIT_REACHED",
            )

    @classmethod
    async def enforce_ai_credit_budget(
        cls,
        user_id: str,
        *,
        upcoming_credits: float,
    ) -> None:
        """Ensure server-side demo credit budget cannot be exceeded by user."""
        settings = get_settings()
        if settings.DEMO_PLAN_MAX_AI_CREDIT_BUDGET <= 0:
            return
        biz_ids = await cls.get_owned_business_ids(user_id)
        if not biz_ids:
            return
        jobs_col = mongodb_manager.get_collection(ASSET_GENERATION_JOBS_COLLECTION)
        cursor = jobs_col.find(
            {
                "business_id": {"$in": biz_ids},
                "status": {"$ne": "failed"},
            },
            {"estimated_credits": 1, "_id": 0},
        )
        docs = await cursor.to_list(length=500)
        used = sum(float(d.get("estimated_credits") or 0.0) for d in docs)
        if (used + max(0.0, upcoming_credits)) > settings.DEMO_PLAN_MAX_AI_CREDIT_BUDGET:
            raise AppException(
                message="Your Starter Demo AI credit budget has been reached.",
                status_code=403,
                code="DEMO_CREDIT_BUDGET_EXCEEDED",
            )

    @classmethod
    async def get_plan_usage(cls, user: UserResponse) -> PlanUsageResponse:
        """Compute live assessment plan and usage counters for the authenticated owner."""
        settings = get_settings()
        if not mongodb_manager.is_configured or mongodb_manager.client is None:
            raise AppException(
                message="Database service is currently unavailable.",
                status_code=503,
                code="DATABASE_UNAVAILABLE",
            )

        biz_ids = await cls.get_owned_business_ids(user.user_id)
        if not biz_ids:
            return PlanUsageResponse(
                max_businesses=settings.DEMO_PLAN_MAX_BUSINESSES,
                max_websites=settings.DEMO_PLAN_MAX_WEBSITES,
                ai_credits_budget=settings.DEMO_PLAN_MAX_AI_CREDIT_BUDGET,
                kie_generation_enabled=settings.is_kie_generation_enabled,
                usage_notice=(
                    "Assessment Starter Demo Plan: usage limits are tracked cleanly on the backend "
                    "with no live payment billing."
                ),
            )

        websites_col = mongodb_manager.get_collection(WEBSITES_COLLECTION)
        pubs_col = mongodb_manager.get_collection(WEBSITE_PUBLICATIONS_COLLECTION)
        assets_col = mongodb_manager.get_collection(MEDIA_ASSETS_COLLECTION)
        jobs_col = mongodb_manager.get_collection(ASSET_GENERATION_JOBS_COLLECTION)

        websites_count = await websites_col.count_documents(
            {"business_id": {"$in": biz_ids}, "is_latest": True}
        )
        published_count = await pubs_col.count_documents(
            {"business_id": {"$in": biz_ids}, "publication_status": "published"}
        )
        uploaded_count = await assets_col.count_documents(
            {"business_id": {"$in": biz_ids}, "source": "upload"}
        )
        ai_assets_count = await assets_col.count_documents(
            {"business_id": {"$in": biz_ids}, "source": "kie_ai"}
        )
        jobs_cursor = jobs_col.find(
            {"business_id": {"$in": biz_ids}, "status": {"$ne": "failed"}},
            {"estimated_credits": 1, "_id": 0},
        )
        job_docs = await jobs_cursor.to_list(length=500)
        estimated_credits = round(
            sum(float(d.get("estimated_credits") or 0.0) for d in job_docs),
            2,
        )

        return PlanUsageResponse(
            businesses_count=len(biz_ids),
            max_businesses=settings.DEMO_PLAN_MAX_BUSINESSES,
            websites_count=websites_count,
            max_websites=settings.DEMO_PLAN_MAX_WEBSITES,
            published_websites_count=published_count,
            uploaded_assets_count=uploaded_count,
            ai_images_generated_count=ai_assets_count,
            max_ai_images_per_website=2,
            estimated_ai_credits_used=estimated_credits,
            ai_credits_budget=settings.DEMO_PLAN_MAX_AI_CREDIT_BUDGET,
            kie_generation_enabled=settings.is_kie_generation_enabled,
            usage_notice=(
                "Assessment Starter Demo Plan: usage limits are enforced server-side "
                "with no live payment billing."
            ),
        )
