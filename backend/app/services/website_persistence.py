"""MongoDB persistence service for versioned website draft specifications."""

import logging
from typing import Optional

from pymongo.asynchronous.collection import AsyncCollection
from pymongo.errors import PyMongoError

from app.core.exceptions import AppException
from app.database.mongodb import mongodb_manager
from app.models.website import (
    WEBSITES_COLLECTION,
    build_website_version_document,
    generate_website_id,
    serialize_website_document,
    serialize_website_summary,
)
from app.schemas.website import (
    NavigationConfig,
    ThemeConfig,
    WebsiteGenerationMetadata,
    WebsiteListResponse,
    WebsitePage,
    WebsiteResponse,
    WebsiteVersionSummary,
)

logger = logging.getLogger("shyft_studio.website_persistence")


class WebsitePersistenceService:
    """Reads and writes versioned website drafts in the websites collection."""

    @staticmethod
    def _get_collection() -> AsyncCollection:
        if not mongodb_manager.is_configured or mongodb_manager.client is None:
            raise AppException(
                message="Database service is currently unavailable.",
                status_code=503,
                code="DATABASE_UNAVAILABLE",
            )
        return mongodb_manager.get_collection(WEBSITES_COLLECTION)

    @classmethod
    async def get_latest_for_business(
        cls,
        business_id: str,
    ) -> Optional[WebsiteResponse]:
        collection = cls._get_collection()
        try:
            doc = await collection.find_one(
                {"business_id": business_id, "is_latest": True},
                sort=[("version", -1)],
            )
        except PyMongoError as exc:
            logger.error(
                "Database error loading latest website for '%s': %s",
                business_id,
                exc.__class__.__name__,
            )
            raise AppException(
                message="Unable to load website drafts right now.",
                status_code=503,
                code="DATABASE_READ_FAILED",
            ) from exc

        return serialize_website_document(doc) if doc else None

    @classmethod
    async def get_website_by_id(
        cls,
        website_id: str,
        *,
        version: Optional[int] = None,
    ) -> WebsiteResponse:
        collection = cls._get_collection()
        query: dict = {"website_id": website_id.strip()}
        if version is not None:
            query["version"] = version
        else:
            query["is_latest"] = True

        try:
            doc = await collection.find_one(query, sort=[("version", -1)])
        except PyMongoError as exc:
            logger.error(
                "Database error loading website '%s': %s",
                website_id,
                exc.__class__.__name__,
            )
            raise AppException(
                message="Unable to load website specification right now.",
                status_code=503,
                code="DATABASE_READ_FAILED",
            ) from exc

        if doc is None:
            raise AppException(
                message="Website draft was not found.",
                status_code=404,
                code="WEBSITE_NOT_FOUND",
            )
        return serialize_website_document(doc)

    @classmethod
    async def list_websites_for_business(cls, business_id: str) -> WebsiteListResponse:
        collection = cls._get_collection()
        try:
            cursor = collection.find({"business_id": business_id}).sort("version", -1)
            docs = await cursor.to_list(length=50)
        except PyMongoError as exc:
            logger.error(
                "Database error listing websites for '%s': %s",
                business_id,
                exc.__class__.__name__,
            )
            raise AppException(
                message="Unable to load website drafts right now.",
                status_code=503,
                code="DATABASE_READ_FAILED",
            ) from exc

        if not docs:
            return WebsiteListResponse(business_id=business_id, latest_website=None, versions=[])

        latest_doc = next((d for d in docs if d.get("is_latest")), docs[0])
        return WebsiteListResponse(
            business_id=business_id,
            latest_website=serialize_website_document(latest_doc),
            versions=[serialize_website_summary(d) for d in docs],
        )

    @classmethod
    async def save_website_version(
        cls,
        *,
        business_id: str,
        profile_id: str,
        profile_version: int,
        profile_version_id: str,
        website_name: str,
        website_description: str,
        pages: list[WebsitePage],
        theme: ThemeConfig,
        navigation: NavigationConfig,
        generation_metadata: WebsiteGenerationMetadata,
        target_website_id: Optional[str] = None,
    ) -> WebsiteResponse:
        """Persist a new immutable website draft version without destroying prior versions."""
        collection = cls._get_collection()

        try:
            existing_latest = await collection.find_one(
                {"website_id": target_website_id}
                if target_website_id
                else {"business_id": business_id},
                sort=[("version", -1)],
            )
            if existing_latest is not None:
                website_id = existing_latest["website_id"]
                next_version = existing_latest["version"] + 1
            else:
                website_id = target_website_id or generate_website_id()
                next_version = 1

            document = build_website_version_document(
                website_id=website_id,
                business_id=business_id,
                profile_id=profile_id,
                profile_version=profile_version,
                profile_version_id=profile_version_id,
                website_name=website_name,
                website_description=website_description,
                version=next_version,
                pages=pages,
                theme=theme,
                navigation=navigation,
                generation_metadata=generation_metadata,
            )

            await collection.update_many(
                {"website_id": website_id, "is_latest": True},
                {"$set": {"is_latest": False}},
            )
            await collection.insert_one(document)
        except PyMongoError as exc:
            logger.error(
                "Failed saving website draft for business '%s': %s",
                business_id,
                exc.__class__.__name__,
            )
            raise AppException(
                message="Unable to save generated website draft right now. Please try again.",
                status_code=503,
                code="DATABASE_WRITE_FAILED",
            ) from exc

        logger.info(
            "Saved website '%s' v%d for business '%s' (profile '%s').",
            website_id,
            next_version,
            business_id,
            profile_version_id,
        )
        return serialize_website_document(document)

    @classmethod
    async def list_versions_for_website(
        cls,
        website_id: str,
    ) -> list[WebsiteVersionSummary]:
        collection = cls._get_collection()
        try:
            cursor = collection.find({"website_id": website_id.strip()}).sort("version", -1)
            docs = await cursor.to_list(length=50)
        except PyMongoError as exc:
            logger.error(
                "Database error listing versions for '%s': %s",
                website_id,
                exc.__class__.__name__,
            )
            raise AppException(
                message="Unable to load website version history right now.",
                status_code=503,
                code="DATABASE_READ_FAILED",
            ) from exc

        if not docs:
            raise AppException(
                message="Website draft was not found.",
                status_code=404,
                code="WEBSITE_NOT_FOUND",
            )
        return [serialize_website_summary(d) for d in docs]

    @classmethod
    async def get_website_by_version_identifier(
        cls,
        website_id: str,
        version_identifier: str,
    ) -> WebsiteResponse:
        """Resolve either a numeric version ('2') or version_id ('web_xxx_v2')."""
        cleaned_web = website_id.strip()
        cleaned_ver = version_identifier.strip()
        collection = cls._get_collection()

        query: dict = {"website_id": cleaned_web}
        if cleaned_ver.isdigit():
            query["version"] = int(cleaned_ver)
        else:
            query["_id"] = cleaned_ver

        try:
            doc = await collection.find_one(query)
        except PyMongoError as exc:
            raise AppException(
                message="Unable to load requested website version.",
                status_code=503,
                code="DATABASE_READ_FAILED",
            ) from exc

        if doc is None:
            raise AppException(
                message="Requested website version was not found.",
                status_code=404,
                code="WEBSITE_VERSION_NOT_FOUND",
            )
        return serialize_website_document(doc)

    @classmethod
    async def save_edited_version(
        cls,
        *,
        website_id: str,
        expected_version: int,
        website_name: str,
        website_description: str,
        pages: list[WebsitePage],
        theme: ThemeConfig,
        navigation: NavigationConfig,
        generation_metadata: WebsiteGenerationMetadata,
        profile_id: str,
        profile_version: int,
        profile_version_id: str,
        business_id: str,
    ) -> WebsiteResponse:
        """Atomically save a new edited version using optimistic version checking."""
        collection = cls._get_collection()

        try:
            # Optimistic concurrency guard: only flip is_latest if expected_version is still current
            flip_res = await collection.update_one(
                {
                    "website_id": website_id,
                    "version": expected_version,
                    "is_latest": True,
                },
                {"$set": {"is_latest": False}},
            )
            if flip_res.matched_count == 0:
                latest_doc = await collection.find_one(
                    {"website_id": website_id},
                    sort=[("version", -1)],
                )
                if latest_doc is None:
                    raise AppException(
                        message="Website draft was not found.",
                        status_code=404,
                        code="WEBSITE_NOT_FOUND",
                    )
                raise AppException(
                    message=(
                        f"A newer version (v{latest_doc['version']}) was already saved. "
                        "Please review or reload before saving."
                    ),
                    status_code=409,
                    code="VERSION_CONFLICT",
                    details={"latest_version": latest_doc["version"]},
                )

            next_version = expected_version + 1
            document = build_website_version_document(
                website_id=website_id,
                business_id=business_id,
                profile_id=profile_id,
                profile_version=profile_version,
                profile_version_id=profile_version_id,
                website_name=website_name,
                website_description=website_description,
                version=next_version,
                pages=pages,
                theme=theme,
                navigation=navigation,
                generation_metadata=generation_metadata,
            )
            await collection.insert_one(document)
        except AppException:
            raise
        except PyMongoError as exc:
            logger.error(
                "Failed saving edited version for '%s': %s",
                website_id,
                exc.__class__.__name__,
            )
            raise AppException(
                message="Unable to save your website changes right now. Please try again.",
                status_code=503,
                code="DATABASE_WRITE_FAILED",
            ) from exc

        logger.info("Saved edited website '%s' v%d.", website_id, next_version)
        return serialize_website_document(document)
