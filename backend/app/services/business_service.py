"""Service layer for business onboarding persistence and retrieval."""

import logging

from typing import Optional

from pymongo.asynchronous.collection import AsyncCollection
from pymongo.errors import DuplicateKeyError, PyMongoError

from app.core.exceptions import AppException
from app.database.mongodb import mongodb_manager
from app.models.business import (
    BUSINESSES_COLLECTION,
    build_business_document,
    serialize_business_document,
)
from app.schemas.business import BusinessCreate, BusinessResponse

logger = logging.getLogger("shyft_studio.businesses")


class BusinessService:
    """Handles business creation and retrieval backed by MongoDB."""

    @staticmethod
    def _get_collection() -> AsyncCollection:
        if not mongodb_manager.is_configured or mongodb_manager.client is None:
            raise AppException(
                message="Database service is currently unavailable. Please try again shortly.",
                status_code=503,
                code="DATABASE_UNAVAILABLE",
            )
        return mongodb_manager.get_collection(BUSINESSES_COLLECTION)

    @classmethod
    async def create_business(
        cls,
        payload: BusinessCreate,
        *,
        owner_user_id: Optional[str] = None,
    ) -> BusinessResponse:
        """Persist a new onboarded business record in MongoDB."""
        collection = cls._get_collection()
        document = build_business_document(payload, owner_user_id=owner_user_id)

        try:
            await collection.insert_one(document)
        except DuplicateKeyError as exc:
            logger.warning("Duplicate business_id collision occurred: %s", exc.__class__.__name__)
            raise AppException(
                message="Could not save business record due to a conflict. Please try again.",
                status_code=409,
                code="BUSINESS_CONFLICT",
            ) from exc
        except PyMongoError as exc:
            logger.error("Failed to create business record: %s", exc.__class__.__name__)
            raise AppException(
                message="Unable to save business details right now. Please try again.",
                status_code=503,
                code="DATABASE_WRITE_FAILED",
            ) from exc

        logger.info("Created business record '%s'.", document["business_id"])
        return BusinessResponse(**serialize_business_document(document))

    @classmethod
    async def list_businesses_for_owner(cls, owner_user_id: str) -> list[BusinessResponse]:
        """List all businesses strictly owned by the authenticated user."""
        collection = cls._get_collection()
        try:
            docs = (
                await collection.find({"owner_user_id": owner_user_id}, {"_id": 0})
                .sort("created_at", -1)
                .to_list(length=100)
            )
        except PyMongoError as exc:
            logger.error("Failed listing businesses for owner '%s': %s", owner_user_id, exc.__class__.__name__)
            raise AppException(
                message="Unable to list your businesses right now.",
                status_code=503,
                code="DATABASE_READ_FAILED",
            ) from exc

        return [BusinessResponse(**serialize_business_document(doc)) for doc in docs]

    @classmethod
    async def get_business_by_id(cls, business_id: str) -> BusinessResponse:
        """Fetch an onboarded business record by its public business_id."""
        cleaned_id = business_id.strip()
        if not cleaned_id:
            raise AppException(
                message="A valid business ID is required.",
                status_code=400,
                code="INVALID_BUSINESS_ID",
            )

        collection = cls._get_collection()
        try:
            document = await collection.find_one({"business_id": cleaned_id}, {"_id": 0})
        except PyMongoError as exc:
            logger.error("Failed to fetch business '%s': %s", cleaned_id, exc.__class__.__name__)
            raise AppException(
                message="Unable to retrieve business details right now. Please try again.",
                status_code=503,
                code="DATABASE_READ_FAILED",
            ) from exc

        if document is None:
            raise AppException(
                message="Business record was not found.",
                status_code=404,
                code="BUSINESS_NOT_FOUND",
            )

        return BusinessResponse(**serialize_business_document(document))
