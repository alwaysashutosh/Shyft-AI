"""Repository and state-transition service for asset_generation_jobs."""

from datetime import datetime, timedelta, timezone
import logging
from typing import Any, Optional

from pymongo import ReturnDocument
from pymongo.asynchronous.collection import AsyncCollection
from pymongo.errors import DuplicateKeyError, PyMongoError

from app.core.exceptions import AppException
from app.database.mongodb import mongodb_manager
from app.models.asset import sanitize_generation_metadata
from app.models.generation_job import (
    ASSET_GENERATION_JOBS_COLLECTION,
    build_generation_job_document,
    sanitize_error_message,
    serialize_generation_job_document,
)
from app.schemas.image_generation import (
    ALLOWED_JOB_TRANSITIONS,
    TERMINAL_JOB_STATUSES,
    GenerationJobCreate,
    GenerationJobListResponse,
    GenerationJobResponse,
    GenerationJobStatus,
)

logger = logging.getLogger("shyft_studio.generation_jobs")


class GenerationJobRepository:
    """Business-scoped MongoDB persistence and safe state transitions for generation jobs."""

    def __init__(self, collection: Optional[AsyncCollection] = None) -> None:
        self._collection_override = collection

    def _get_collection(self) -> AsyncCollection:
        if self._collection_override is not None:
            return self._collection_override
        if not mongodb_manager.is_configured or mongodb_manager.client is None:
            raise AppException(
                message="Database service is currently unavailable.",
                status_code=503,
                code="DATABASE_UNAVAILABLE",
            )
        return mongodb_manager.get_collection(ASSET_GENERATION_JOBS_COLLECTION)

    @staticmethod
    def validate_transition(
        current_status: GenerationJobStatus,
        target_status: GenerationJobStatus,
    ) -> None:
        """Enforce allowed job state transitions and prevent mutating terminal states."""
        allowed_targets = ALLOWED_JOB_TRANSITIONS.get(current_status, frozenset())
        if target_status not in allowed_targets:
            raise AppException(
                message=(
                    f"Invalid generation job transition from "
                    f"'{current_status.value}' to '{target_status.value}'."
                ),
                status_code=409,
                code="INVALID_JOB_STATE_TRANSITION",
            )

    async def create_job(
        self,
        payload: GenerationJobCreate,
        *,
        return_existing_on_conflict: bool = False,
    ) -> GenerationJobResponse:
        """Insert a new generation job while enforcing business-scoped idempotency."""
        collection = self._get_collection()
        document = build_generation_job_document(payload)

        try:
            await collection.insert_one(document)
        except DuplicateKeyError as exc:
            if return_existing_on_conflict:
                existing = await self.get_job_by_idempotency_key(
                    payload.business_id,
                    payload.idempotency_key,
                )
                if existing is not None:
                    return existing
            if payload.website_id and payload.image_role:
                existing_role_jobs = await self.list_website_jobs(
                    payload.website_id,
                    business_id=payload.business_id,
                )
                if any(j.image_role == payload.image_role for j in existing_role_jobs) or len(existing_role_jobs) >= 2:
                    raise AppException(
                        message="Each website can have at most two AI-generated images (hero and supporting).",
                        status_code=409,
                        code="TWO_IMAGE_LIMIT_REACHED",
                    ) from exc
            raise AppException(
                message="A generation job with this idempotency key already exists.",
                status_code=409,
                code="IDEMPOTENCY_CONFLICT",
            ) from exc
        except PyMongoError as exc:
            logger.error("Failed creating generation job: %s", exc.__class__.__name__)
            raise AppException(
                message="Unable to create generation job right now.",
                status_code=503,
                code="DATABASE_WRITE_FAILED",
            ) from exc

        logger.info(
            "Created generation job '%s' for business '%s' using model '%s'.",
            document["job_id"],
            payload.business_id,
            payload.model_id,
        )
        return serialize_generation_job_document(document)

    async def get_job_by_id(
        self,
        job_id: str,
        *,
        business_id: str,
    ) -> GenerationJobResponse:
        """Retrieve a generation job strictly scoped to business_id."""
        collection = self._get_collection()
        try:
            doc = await collection.find_one(
                {"job_id": job_id.strip(), "business_id": business_id.strip()}
            )
        except PyMongoError as exc:
            logger.error("Failed reading generation job: %s", exc.__class__.__name__)
            raise AppException(
                message="Unable to load generation job right now.",
                status_code=503,
                code="DATABASE_READ_FAILED",
            ) from exc

        if doc is None:
            raise AppException(
                message="Generation job was not found.",
                status_code=404,
                code="JOB_NOT_FOUND",
            )
        return serialize_generation_job_document(doc)

    async def get_job_by_idempotency_key(
        self,
        business_id: str,
        idempotency_key: str,
    ) -> Optional[GenerationJobResponse]:
        """Look up an existing generation job by (business_id, idempotency_key)."""
        collection = self._get_collection()
        try:
            doc = await collection.find_one(
                {
                    "business_id": business_id.strip(),
                    "idempotency_key": idempotency_key.strip(),
                }
            )
        except PyMongoError as exc:
            logger.error("Failed querying idempotent job: %s", exc.__class__.__name__)
            raise AppException(
                message="Unable to check generation job right now.",
                status_code=503,
                code="DATABASE_READ_FAILED",
            ) from exc

        return serialize_generation_job_document(doc) if doc is not None else None

    async def update_job_state(
        self,
        job_id: str,
        *,
        business_id: str,
        new_status: GenerationJobStatus,
        expected_status: Optional[GenerationJobStatus] = None,
        provider_task_id: Optional[str] = None,
        actual_credits: Optional[float] = None,
        error_code: Optional[str] = None,
        error_message: Optional[str] = None,
        result_asset_ids: Optional[list[str]] = None,
        expires_at: Optional[datetime] = None,
        metadata_updates: Optional[dict[str, Any]] = None,
    ) -> GenerationJobResponse:
        """Atomically transition job state and update safe tracking fields."""
        current = await self.get_job_by_id(job_id, business_id=business_id)
        if expected_status is not None and current.status != expected_status:
            raise AppException(
                message="Generation job state changed concurrently.",
                status_code=409,
                code="JOB_STATE_CONFLICT",
            )

        self.validate_transition(current.status, new_status)

        now = datetime.now(timezone.utc)
        set_fields: dict[str, Any] = {
            "status": new_status.value,
            "updated_at": now,
        }

        if provider_task_id is not None:
            set_fields["provider_task_id"] = provider_task_id.strip() or None
        if actual_credits is not None:
            set_fields["actual_credits"] = actual_credits
        if error_code is not None:
            set_fields["error_code"] = error_code.strip() or None
        if error_message is not None:
            set_fields["error_message"] = sanitize_error_message(error_message)
        if result_asset_ids is not None:
            set_fields["result_asset_ids"] = list(result_asset_ids)
        if expires_at is not None:
            set_fields["expires_at"] = expires_at

        if new_status in {
            GenerationJobStatus.SUBMITTED,
            GenerationJobStatus.WAITING,
            GenerationJobStatus.GENERATING,
        } and current.submitted_at is None:
            set_fields["submitted_at"] = now

        if new_status in TERMINAL_JOB_STATUSES and current.completed_at is None:
            set_fields["completed_at"] = now

        if metadata_updates:
            sanitized_updates = sanitize_generation_metadata(metadata_updates)
            if sanitized_updates:
                merged_meta = dict(current.metadata)
                merged_meta.update(sanitized_updates)
                set_fields["metadata"] = merged_meta

        collection = self._get_collection()
        try:
            updated_doc = await collection.find_one_and_update(
                {
                    "job_id": current.job_id,
                    "business_id": current.business_id,
                    "status": current.status.value,
                },
                {"$set": set_fields},
                return_document=ReturnDocument.AFTER,
            )
        except DuplicateKeyError as exc:
            raise AppException(
                message="Provider task ID is already linked to another generation job.",
                status_code=409,
                code="DUPLICATE_PROVIDER_TASK",
            ) from exc
        except PyMongoError as exc:
            logger.error("Failed updating generation job '%s': %s", job_id, exc.__class__.__name__)
            raise AppException(
                message="Unable to update generation job right now.",
                status_code=503,
                code="DATABASE_WRITE_FAILED",
            ) from exc

        if updated_doc is None:
            raise AppException(
                message="Generation job state changed concurrently.",
                status_code=409,
                code="JOB_STATE_CONFLICT",
            )

        return serialize_generation_job_document(updated_doc)

    async def acquire_ingestion_lease(
        self,
        job_id: str,
        *,
        business_id: str,
        lease_seconds: float = 60.0,
    ) -> GenerationJobResponse:
        """Atomically enter INGESTING or reclaim a stale crashed INGESTING lease."""
        current = await self.get_job_by_id(job_id, business_id=business_id)
        now = datetime.now(timezone.utc)

        if current.status == GenerationJobStatus.INGESTING:
            updated_aware = (
                current.updated_at.replace(tzinfo=timezone.utc)
                if current.updated_at.tzinfo is None
                else current.updated_at
            )
            age_seconds = (now - updated_aware).total_seconds()
            if age_seconds < lease_seconds:
                raise AppException(
                    message="Asset ingestion is already in progress for this job.",
                    status_code=409,
                    code="JOB_INGESTION_IN_PROGRESS",
                )
        else:
            self.validate_transition(current.status, GenerationJobStatus.INGESTING)

        collection = self._get_collection()
        try:
            leased_doc = await collection.find_one_and_update(
                {
                    "job_id": current.job_id,
                    "business_id": current.business_id,
                    "status": current.status.value,
                    "updated_at": current.updated_at,
                },
                {
                    "$set": {
                        "status": GenerationJobStatus.INGESTING.value,
                        "updated_at": now,
                    }
                },
                return_document=ReturnDocument.AFTER,
            )
        except PyMongoError as exc:
            logger.error("Failed acquiring ingestion lease for '%s': %s", job_id, exc.__class__.__name__)
            raise AppException(
                message="Unable to start asset ingestion right now.",
                status_code=503,
                code="DATABASE_WRITE_FAILED",
            ) from exc

        if leased_doc is None:
            raise AppException(
                message="Asset ingestion state changed concurrently.",
                status_code=409,
                code="JOB_STATE_CONFLICT",
            )

        return serialize_generation_job_document(leased_doc)

    @staticmethod
    def _ensure_utc(value: datetime) -> datetime:
        return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value

    async def acquire_provider_poll_slot(
        self,
        job_id: str,
        *,
        business_id: str,
        cooldown_seconds: float,
        ingestion_lease_seconds: float = 60.0,
    ) -> tuple[bool, GenerationJobResponse]:
        """Atomically claim a provider status poll slot if cooldown has elapsed."""
        collection = self._get_collection()
        try:
            doc = await collection.find_one(
                {"job_id": job_id.strip(), "business_id": business_id.strip()}
            )
        except PyMongoError as exc:
            logger.error("Failed reading generation job for poll check: %s", exc.__class__.__name__)
            raise AppException(
                message="Unable to load generation job right now.",
                status_code=503,
                code="DATABASE_READ_FAILED",
            ) from exc

        if doc is None:
            raise AppException(
                message="Generation job was not found.",
                status_code=404,
                code="JOB_NOT_FOUND",
            )

        serialized = serialize_generation_job_document(doc)
        if serialized.status in TERMINAL_JOB_STATUSES or not serialized.provider_task_id:
            return False, serialized

        now = datetime.now(timezone.utc)
        if serialized.status == GenerationJobStatus.INGESTING:
            age = (now - self._ensure_utc(serialized.updated_at)).total_seconds()
            if age < ingestion_lease_seconds:
                return False, serialized

        poll_not_before = doc.get("poll_not_before")
        if isinstance(poll_not_before, datetime) and now < self._ensure_utc(poll_not_before):
            return False, serialized

        last_poll = doc.get("last_provider_poll_at")
        if isinstance(last_poll, datetime) and cooldown_seconds > 0:
            elapsed = (now - self._ensure_utc(last_poll)).total_seconds()
            if elapsed < cooldown_seconds:
                return False, serialized

        try:
            updated = await collection.find_one_and_update(
                {
                    "job_id": doc["job_id"],
                    "business_id": doc["business_id"],
                    "status": doc["status"],
                    "last_provider_poll_at": last_poll,
                },
                {
                    "$set": {
                        "last_provider_poll_at": now,
                        "updated_at": now,
                    }
                },
                return_document=ReturnDocument.AFTER,
            )
        except PyMongoError as exc:
            logger.error("Failed claiming provider poll slot for '%s': %s", job_id, exc.__class__.__name__)
            raise AppException(
                message="Unable to check generation job status right now.",
                status_code=503,
                code="DATABASE_WRITE_FAILED",
            ) from exc

        if updated is None:
            latest = await self.get_job_by_id(job_id, business_id=business_id)
            return False, latest

        return True, serialize_generation_job_document(updated)

    async def extend_provider_poll_backoff(
        self,
        job_id: str,
        *,
        business_id: str,
        backoff_seconds: float,
    ) -> GenerationJobResponse:
        """Set a temporary backoff window when upstream KIE polling returns 429."""
        clamped = max(1.0, min(backoff_seconds, 60.0))
        now = datetime.now(timezone.utc)
        not_before = now + timedelta(seconds=clamped)
        collection = self._get_collection()
        try:
            updated = await collection.find_one_and_update(
                {"job_id": job_id.strip(), "business_id": business_id.strip()},
                {
                    "$set": {
                        "poll_not_before": not_before,
                        "updated_at": now,
                    }
                },
                return_document=ReturnDocument.AFTER,
            )
        except PyMongoError as exc:
            logger.warning("Failed extending poll backoff: %s", exc.__class__.__name__)
            return await self.get_job_by_id(job_id, business_id=business_id)

        if updated is None:
            raise AppException(
                message="Generation job was not found.",
                status_code=404,
                code="JOB_NOT_FOUND",
            )
        return serialize_generation_job_document(updated)

    async def enforce_business_rate_limit(
        self,
        business_id: str,
        *,
        max_requests: int,
        window_seconds: int,
    ) -> None:
        """Prevent excessive generation job creation per business within a sliding window."""
        cutoff = datetime.now(timezone.utc) - timedelta(seconds=window_seconds)
        collection = self._get_collection()
        try:
            recent_count = await collection.count_documents(
                {
                    "business_id": business_id.strip(),
                    "created_at": {"$gte": cutoff},
                }
            )
        except PyMongoError as exc:
            logger.error("Failed checking generation rate limit: %s", exc.__class__.__name__)
            raise AppException(
                message="Unable to verify generation rate limit right now.",
                status_code=503,
                code="DATABASE_READ_FAILED",
            ) from exc

        if recent_count >= max_requests:
            raise AppException(
                message="Too many image generation requests. Please wait before creating another job.",
                status_code=429,
                code="GENERATION_RATE_LIMITED",
                details={"retry_after_seconds": window_seconds},
            )

    async def list_business_jobs(
        self,
        business_id: str,
        *,
        limit: int = 20,
        offset: int = 0,
        status: Optional[GenerationJobStatus] = None,
    ) -> GenerationJobListResponse:
        """List generation jobs for a business ordered newest-first with pagination."""
        clamped_limit = max(1, min(limit, 50))
        clamped_offset = max(0, offset)
        cleaned_business_id = business_id.strip()

        query: dict[str, Any] = {"business_id": cleaned_business_id}
        if status is not None:
            query["status"] = status.value

        collection = self._get_collection()
        try:
            total = await collection.count_documents(query)
            cursor = (
                collection.find(query)
                .sort("created_at", -1)
                .skip(clamped_offset)
                .limit(clamped_limit)
            )
            docs = await cursor.to_list(length=clamped_limit)
        except PyMongoError as exc:
            logger.error("Failed listing generation jobs: %s", exc.__class__.__name__)
            raise AppException(
                message="Unable to list generation jobs right now.",
                status_code=503,
                code="DATABASE_READ_FAILED",
            ) from exc

        jobs = [serialize_generation_job_document(doc) for doc in docs]
        return GenerationJobListResponse(
            business_id=cleaned_business_id,
            jobs=jobs,
            total=total,
            limit=clamped_limit,
            offset=clamped_offset,
            has_more=(clamped_offset + len(jobs)) < total,
        )

    async def list_website_jobs(
        self,
        website_id: str,
        *,
        business_id: str,
    ) -> list[GenerationJobResponse]:
        """List generation jobs associated with a specific website ordered oldest-first."""
        cleaned_website_id = website_id.strip()
        cleaned_business_id = business_id.strip()
        query = {"website_id": cleaned_website_id, "business_id": cleaned_business_id}
        collection = self._get_collection()
        try:
            cursor = collection.find(query).sort("created_at", 1).limit(20)
            docs = await cursor.to_list(length=20)
        except PyMongoError as exc:
            logger.error("Failed listing website generation jobs: %s", exc.__class__.__name__)
            raise AppException(
                message="Unable to list website generation jobs right now.",
                status_code=503,
                code="DATABASE_READ_FAILED",
            ) from exc

        return [serialize_generation_job_document(doc) for doc in docs]

    async def count_website_jobs(
        self,
        website_id: str,
        *,
        business_id: str,
    ) -> int:
        """Count existing AI image generation jobs linked to a website."""
        collection = self._get_collection()
        try:
            return await collection.count_documents(
                {
                    "website_id": website_id.strip(),
                    "business_id": business_id.strip(),
                }
            )
        except PyMongoError as exc:
            logger.error("Failed counting website generation jobs: %s", exc.__class__.__name__)
            raise AppException(
                message="Unable to check website generation job count right now.",
                status_code=503,
                code="DATABASE_READ_FAILED",
            ) from exc
