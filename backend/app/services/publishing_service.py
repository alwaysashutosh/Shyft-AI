"""Service layer for website publishing, immutable snapshots, slug management, and dashboard."""

import logging
import re
from datetime import datetime, timezone
from typing import Any, Optional

from pymongo.asynchronous.collection import AsyncCollection
from pymongo.errors import DuplicateKeyError, PyMongoError

from app.core.exceptions import AppException
from app.database.mongodb import mongodb_manager
from app.models.business import BUSINESSES_COLLECTION
from app.models.publishing import (
    PUBLISHED_SITES_COLLECTION,
    WEBSITE_PUBLICATIONS_COLLECTION,
    build_publication_record,
    build_published_snapshot_document,
    generate_snapshot_id,
    serialize_public_site_response,
    serialize_snapshot_summary,
)
from app.models.website import WEBSITES_COLLECTION, serialize_website_document
from app.schemas.publishing import (
    DashboardBusinessOption,
    DashboardOverview,
    DashboardWebsiteCard,
    DashboardWebsitesResponse,
    PublicationStatus,
    PublicSiteResponse,
    PublishWebsiteRequest,
    PublishWebsiteResponse,
    SlugUpdateRequest,
    SlugUpdateResponse,
    WebsitePublishStatusResponse,
)
from app.schemas.website import WebsiteResponse
from app.services.business_service import BusinessService
from app.services.website_editor_service import WebsiteEditorService
from app.services.website_persistence import WebsitePersistenceService

logger = logging.getLogger("shyft_studio.publishing")

MIN_SLUG_LENGTH = 3
MAX_SLUG_LENGTH = 60

RESERVED_SLUGS: frozenset[str] = frozenset(
    {
        "api",
        "admin",
        "dashboard",
        "onboarding",
        "discovery",
        "editor",
        "website-editor",
        "website-preview",
        "site-preview",
        "site",
        "login",
        "signup",
        "health",
        "static",
        "assets",
        "business-profile",
        "website-generation",
        "website-draft",
    }
)

AUTH_SECURITY_NOTICE = (
    "Authenticated workspace: businesses, websites, and assets are isolated to the signed-in owner account."
)


def normalize_slug(raw_value: str) -> str:
    """Convert an arbitrary business/website name or slug into a URL-safe slug."""
    cleaned = raw_value.strip().lower()
    cleaned = re.sub(r"[\s_.]+", "-", cleaned)
    cleaned = re.sub(r"[^a-z0-9-]", "", cleaned)
    cleaned = re.sub(r"-{2,}", "-", cleaned).strip("-")
    if len(cleaned) > MAX_SLUG_LENGTH:
        cleaned = cleaned[:MAX_SLUG_LENGTH].rstrip("-")
    return cleaned


def _extract_thumbnail_url(pages: list[dict[str, Any]]) -> Optional[str]:
    """Find the first verified image URL across website pages for dashboard preview cards."""
    for page in pages:
        for sec in page.get("sections", []):
            if sec.get("visibility") is False:
                continue
            content = sec.get("content") or {}
            for key in ("image_url", "background_image_url"):
                val = content.get(key)
                if isinstance(val, str) and val.strip():
                    return val.strip()
            for img in content.get("images", []) or []:
                if isinstance(img, dict) and isinstance(img.get("url"), str) and img["url"].strip():
                    return img["url"].strip()
            for item in content.get("items", []) or []:
                if isinstance(item, dict) and isinstance(item.get("image_url"), str) and item["image_url"].strip():
                    return item["image_url"].strip()
    return None


class PublishingService:
    """Coordinates website publishing, snapshots, slugs, dashboard queries, and public delivery."""

    @staticmethod
    def _get_collections() -> tuple[AsyncCollection, AsyncCollection, AsyncCollection, AsyncCollection]:
        if not mongodb_manager.is_configured or mongodb_manager.client is None:
            raise AppException(
                message="Database service is currently unavailable. Please try again shortly.",
                status_code=503,
                code="DATABASE_UNAVAILABLE",
            )
        return (
            mongodb_manager.get_collection(WEBSITE_PUBLICATIONS_COLLECTION),
            mongodb_manager.get_collection(PUBLISHED_SITES_COLLECTION),
            mongodb_manager.get_collection(WEBSITES_COLLECTION),
            mongodb_manager.get_collection(BUSINESSES_COLLECTION),
        )

    @staticmethod
    def _verify_business_scope(website_business_id: str, requested_business_id: Optional[str]) -> None:
        """Enforce exact business-id match when a business scope is supplied."""
        if requested_business_id and requested_business_id.strip() != website_business_id:
            raise AppException(
                message="You do not have permission to manage a website belonging to another business.",
                status_code=403,
                code="WEBSITE_OWNERSHIP_MISMATCH",
            )

    @classmethod
    async def _resolve_unique_default_slug(
        cls,
        publications_col: AsyncCollection,
        *,
        base_name: str,
        website_id: str,
    ) -> str:
        """Build an available default slug from business/website name without duplicates."""
        base = normalize_slug(base_name)
        if len(base) < MIN_SLUG_LENGTH:
            base = f"site-{website_id[-6:]}"
        if base in RESERVED_SLUGS:
            base = normalize_slug(f"{base}-site")

        for idx in range(1, 25):
            candidate = base if idx == 1 else f"{base[: MAX_SLUG_LENGTH - 4]}-{idx}".strip("-")
            if candidate in RESERVED_SLUGS:
                continue
            conflict = await publications_col.find_one(
                {"slug": candidate, "website_id": {"$ne": website_id}},
                {"_id": 1},
            )
            if conflict is None:
                return candidate

        return normalize_slug(f"{base[:45]}-{website_id[-6:]}")

    @classmethod
    async def _validate_custom_slug(
        cls,
        publications_col: AsyncCollection,
        *,
        raw_slug: str,
        website_id: str,
    ) -> tuple[str, bool, str]:
        """Validate custom slug format, reserved list, and uniqueness."""
        cleaned = normalize_slug(raw_slug)
        if len(cleaned) < MIN_SLUG_LENGTH:
            raise AppException(
                message="Website address must be at least 3 letters or numbers.",
                status_code=422,
                code="INVALID_SLUG",
            )
        if cleaned in RESERVED_SLUGS:
            raise AppException(
                message=f"The address '{cleaned}' is reserved by Shyft Studio. Please pick another.",
                status_code=422,
                code="RESERVED_SLUG",
            )

        conflict = await publications_col.find_one(
            {"slug": cleaned, "website_id": {"$ne": website_id}},
            {"_id": 1},
        )
        if conflict is not None:
            return cleaned, False, f"'/site/{cleaned}' is already in use by another website."
        return cleaned, True, f"'/site/{cleaned}' is available."

    @classmethod
    async def _load_history(
        cls,
        snapshots_col: AsyncCollection,
        website_id: str,
    ) -> list:
        cursor = snapshots_col.find({"website_id": website_id}).sort("publication_number", -1)
        docs = await cursor.to_list(length=50)
        return [serialize_snapshot_summary(d) for d in docs]

    @classmethod
    async def get_publish_status(cls, website_id: str) -> WebsitePublishStatusResponse:
        """Return publication lifecycle status, active slug, suggested slug, and history."""
        publications_col, snapshots_col, _, _ = cls._get_collections()
        latest = await WebsitePersistenceService.get_website_by_id(website_id)

        try:
            pub_doc = await publications_col.find_one({"website_id": latest.website_id})
            history = await cls._load_history(snapshots_col, latest.website_id)
        except PyMongoError as exc:
            logger.error("Failed reading publish status for '%s': %s", website_id, exc.__class__.__name__)
            raise AppException(
                message="Unable to load website publishing status right now.",
                status_code=503,
                code="DATABASE_READ_FAILED",
            ) from exc

        status_enum = (
            PublicationStatus(pub_doc["publication_status"])
            if pub_doc and pub_doc.get("publication_status")
            else PublicationStatus.DRAFT
        )
        slug = pub_doc.get("slug") if pub_doc else None
        suggested_slug = slug or await cls._resolve_unique_default_slug(
            publications_col,
            base_name=latest.website_name,
            website_id=latest.website_id,
        )
        published_version = pub_doc.get("published_version") if pub_doc else None
        has_unpublished_changes = bool(
            published_version is not None and latest.version > published_version
        )
        public_path = (
            f"/site/{slug}"
            if slug and status_enum == PublicationStatus.PUBLISHED
            else None
        )

        return WebsitePublishStatusResponse(
            website_id=latest.website_id,
            business_id=latest.business_id,
            website_name=latest.website_name,
            publication_status=status_enum,
            slug=slug,
            suggested_slug=suggested_slug,
            public_path=public_path,
            latest_draft_version=latest.version,
            published_version=published_version,
            has_unpublished_changes=has_unpublished_changes,
            published_at=pub_doc.get("published_at") if pub_doc else None,
            unpublished_at=pub_doc.get("unpublished_at") if pub_doc else None,
            archived_at=pub_doc.get("archived_at") if pub_doc else None,
            publication_history=history,
        )

    @classmethod
    async def update_slug(
        cls,
        *,
        website_id: str,
        payload: SlugUpdateRequest,
    ) -> SlugUpdateResponse:
        """Check availability or assign a unique custom slug for a website."""
        publications_col, _, _, _ = cls._get_collections()
        latest = await WebsitePersistenceService.get_website_by_id(website_id)
        cls._verify_business_scope(latest.business_id, payload.business_id)
        await BusinessService.get_business_by_id(latest.business_id)

        cleaned_slug, available, message = await cls._validate_custom_slug(
            publications_col,
            raw_slug=payload.slug,
            website_id=latest.website_id,
        )

        if payload.check_only:
            return SlugUpdateResponse(
                website_id=latest.website_id,
                slug=cleaned_slug,
                available=available,
                saved=False,
                public_path=f"/site/{cleaned_slug}",
                message=message,
            )

        if not available:
            raise AppException(
                message=message,
                status_code=409,
                code="SLUG_TAKEN",
                details={"slug": cleaned_slug},
            )

        now = datetime.now(timezone.utc)
        try:
            existing_pub = await publications_col.find_one({"website_id": latest.website_id})
            if existing_pub is None:
                doc = build_publication_record(
                    website_id=latest.website_id,
                    business_id=latest.business_id,
                    slug=cleaned_slug,
                    publication_status=PublicationStatus.DRAFT,
                )
                await publications_col.insert_one(doc)
            else:
                await publications_col.update_one(
                    {"website_id": latest.website_id},
                    {"$set": {"slug": cleaned_slug, "updated_at": now}},
                )
        except DuplicateKeyError as exc:
            raise AppException(
                message=f"'/site/{cleaned_slug}' was just claimed by another site. Please choose a different slug.",
                status_code=409,
                code="SLUG_TAKEN",
                details={"slug": cleaned_slug},
            ) from exc
        except PyMongoError as exc:
            logger.error("Failed updating slug for '%s': %s", website_id, exc.__class__.__name__)
            raise AppException(
                message="Unable to update the website address right now.",
                status_code=503,
                code="DATABASE_WRITE_FAILED",
            ) from exc

        logger.info("Updated slug for website '%s' to '%s'.", latest.website_id, cleaned_slug)
        return SlugUpdateResponse(
            website_id=latest.website_id,
            slug=cleaned_slug,
            available=True,
            saved=True,
            public_path=f"/site/{cleaned_slug}",
            message=f"Website address updated to '/site/{cleaned_slug}'.",
        )

    @classmethod
    async def publish_website(
        cls,
        *,
        website_id: str,
        payload: PublishWebsiteRequest,
    ) -> PublishWebsiteResponse:
        """Validate a website draft version and publish an immutable snapshot publicly."""
        if not payload.confirm_publish:
            raise AppException(
                message="Explicit confirmation is required before publishing your website.",
                status_code=400,
                code="PUBLISH_CONFIRMATION_REQUIRED",
            )

        publications_col, snapshots_col, _, _ = cls._get_collections()
        target: WebsiteResponse = await WebsitePersistenceService.get_website_by_id(
            website_id,
            version=payload.version,
        )
        cls._verify_business_scope(target.business_id, payload.business_id)
        await BusinessService.get_business_by_id(target.business_id)

        try:
            existing_pub = await publications_col.find_one({"website_id": target.website_id})
        except PyMongoError as exc:
            raise AppException(
                message="Unable to check existing publication record.",
                status_code=503,
                code="DATABASE_READ_FAILED",
            ) from exc

        if (
            existing_pub is not None
            and existing_pub.get("publication_status") == PublicationStatus.ARCHIVED.value
        ):
            raise AppException(
                message="Archived websites cannot be published directly. Restore the site first.",
                status_code=409,
                code="WEBSITE_ARCHIVED",
            )

        # Validate specification & sanitize content before creating public snapshot
        cleaned_pages = WebsiteEditorService._validate_and_clean_pages(target.pages)
        valid_slugs = {p.slug for p in cleaned_pages}
        fallback_slug = cleaned_pages[0].slug
        nav = target.navigation.model_copy(deep=True)
        nav.items = [item for item in nav.items if item.slug in valid_slugs]
        nav.footer_links = [item for item in nav.footer_links if item.slug in valid_slugs]
        if nav.cta_destination not in valid_slugs:
            nav.cta_destination = fallback_slug
        validated_target = target.model_copy(update={"pages": cleaned_pages, "navigation": nav})

        # Resolve public slug (explicit -> previously saved -> unique generated default)
        if payload.slug is not None:
            resolved_slug, available, msg = await cls._validate_custom_slug(
                publications_col,
                raw_slug=payload.slug,
                website_id=target.website_id,
            )
            if not available:
                raise AppException(
                    message=msg,
                    status_code=409,
                    code="SLUG_TAKEN",
                    details={"slug": resolved_slug},
                )
        elif existing_pub and existing_pub.get("slug"):
            resolved_slug = existing_pub["slug"]
        else:
            resolved_slug = await cls._resolve_unique_default_slug(
                publications_col,
                base_name=validated_target.website_name,
                website_id=target.website_id,
            )

        now = datetime.now(timezone.utc)
        snapshot_id = generate_snapshot_id()

        try:
            latest_snap = await snapshots_col.find_one(
                {"website_id": target.website_id},
                sort=[("publication_number", -1)],
            )
            next_pub_number = (latest_snap["publication_number"] + 1) if latest_snap else 1

            snapshot_doc = build_published_snapshot_document(
                snapshot_id=snapshot_id,
                website=validated_target,
                slug=resolved_slug,
                publication_number=next_pub_number,
                published_at=now,
            )

            await snapshots_col.update_many(
                {"website_id": target.website_id, "is_current": True},
                {"$set": {"is_current": False}},
            )
            await snapshots_col.insert_one(snapshot_doc)

            if existing_pub is None:
                pub_record = build_publication_record(
                    website_id=target.website_id,
                    business_id=target.business_id,
                    slug=resolved_slug,
                    publication_status=PublicationStatus.PUBLISHED,
                    current_snapshot_id=snapshot_id,
                    published_version=validated_target.version,
                    published_at=now,
                )
                await publications_col.insert_one(pub_record)
            else:
                await publications_col.update_one(
                    {"website_id": target.website_id},
                    {
                        "$set": {
                            "slug": resolved_slug,
                            "publication_status": PublicationStatus.PUBLISHED.value,
                            "current_snapshot_id": snapshot_id,
                            "published_version": validated_target.version,
                            "published_at": now,
                            "unpublished_at": None,
                            "archived_at": None,
                            "updated_at": now,
                        }
                    },
                )
        except DuplicateKeyError as exc:
            # Roll back snapshot insert if publication slug update collided concurrently
            await snapshots_col.delete_one({"snapshot_id": snapshot_id})
            raise AppException(
                message=f"Address '/site/{resolved_slug}' is already taken. Please select another slug.",
                status_code=409,
                code="SLUG_TAKEN",
                details={"slug": resolved_slug},
            ) from exc
        except PyMongoError as exc:
            logger.error("Failed publishing website '%s': %s", website_id, exc.__class__.__name__)
            raise AppException(
                message="Unable to publish your website right now. Please try again.",
                status_code=503,
                code="DATABASE_WRITE_FAILED",
            ) from exc

        logger.info(
            "Published website '%s' v%d (#%d) at '/site/%s'.",
            target.website_id,
            validated_target.version,
            next_pub_number,
            resolved_slug,
        )
        return PublishWebsiteResponse(
            website_id=target.website_id,
            snapshot_id=snapshot_id,
            publication_status=PublicationStatus.PUBLISHED,
            slug=resolved_slug,
            public_path=f"/site/{resolved_slug}",
            published_version=validated_target.version,
            publication_number=next_pub_number,
            published_at=now,
            website_name=validated_target.website_name,
        )

    @classmethod
    async def unpublish_website(
        cls,
        *,
        website_id: str,
        requested_business_id: Optional[str] = None,
    ) -> WebsitePublishStatusResponse:
        """Take a published website offline while preserving drafts and publication history."""
        publications_col, _, _, _ = cls._get_collections()
        latest = await WebsitePersistenceService.get_website_by_id(website_id)
        cls._verify_business_scope(latest.business_id, requested_business_id)
        await BusinessService.get_business_by_id(latest.business_id)

        try:
            existing_pub = await publications_col.find_one({"website_id": latest.website_id})
            if (
                existing_pub is None
                or existing_pub.get("publication_status") != PublicationStatus.PUBLISHED.value
            ):
                raise AppException(
                    message="Only currently published websites can be unpublished.",
                    status_code=409,
                    code="WEBSITE_NOT_PUBLISHED",
                )

            now = datetime.now(timezone.utc)
            await publications_col.update_one(
                {"website_id": latest.website_id},
                {
                    "$set": {
                        "publication_status": PublicationStatus.UNPUBLISHED.value,
                        "unpublished_at": now,
                        "updated_at": now,
                    }
                },
            )
        except AppException:
            raise
        except PyMongoError as exc:
            logger.error("Failed unpublishing '%s': %s", website_id, exc.__class__.__name__)
            raise AppException(
                message="Unable to unpublish website right now.",
                status_code=503,
                code="DATABASE_WRITE_FAILED",
            ) from exc

        logger.info("Unpublished website '%s' (drafts and history preserved).", latest.website_id)
        return await cls.get_publish_status(latest.website_id)

    @classmethod
    async def archive_website(
        cls,
        *,
        website_id: str,
        requested_business_id: Optional[str] = None,
    ) -> WebsitePublishStatusResponse:
        """Archive a website non-destructively and disable public access."""
        publications_col, _, _, _ = cls._get_collections()
        latest = await WebsitePersistenceService.get_website_by_id(website_id)
        cls._verify_business_scope(latest.business_id, requested_business_id)
        await BusinessService.get_business_by_id(latest.business_id)

        now = datetime.now(timezone.utc)
        try:
            existing_pub = await publications_col.find_one({"website_id": latest.website_id})
            if existing_pub is None:
                doc = build_publication_record(
                    website_id=latest.website_id,
                    business_id=latest.business_id,
                    slug=None,
                    publication_status=PublicationStatus.ARCHIVED,
                    archived_at=now,
                )
                await publications_col.insert_one(doc)
            else:
                updates: dict[str, Any] = {
                    "publication_status": PublicationStatus.ARCHIVED.value,
                    "archived_at": now,
                    "updated_at": now,
                }
                if existing_pub.get("publication_status") == PublicationStatus.PUBLISHED.value:
                    updates["unpublished_at"] = now
                await publications_col.update_one(
                    {"website_id": latest.website_id},
                    {"$set": updates},
                )
        except PyMongoError as exc:
            logger.error("Failed archiving '%s': %s", website_id, exc.__class__.__name__)
            raise AppException(
                message="Unable to archive website right now.",
                status_code=503,
                code="DATABASE_WRITE_FAILED",
            ) from exc

        logger.info("Archived website '%s'.", latest.website_id)
        return await cls.get_publish_status(latest.website_id)

    @classmethod
    async def unarchive_website(
        cls,
        *,
        website_id: str,
        requested_business_id: Optional[str] = None,
    ) -> WebsitePublishStatusResponse:
        """Restore an archived website back to unpublished or draft state."""
        publications_col, _, _, _ = cls._get_collections()
        latest = await WebsitePersistenceService.get_website_by_id(website_id)
        cls._verify_business_scope(latest.business_id, requested_business_id)

        try:
            existing_pub = await publications_col.find_one({"website_id": latest.website_id})
            if (
                existing_pub is None
                or existing_pub.get("publication_status") != PublicationStatus.ARCHIVED.value
            ):
                raise AppException(
                    message="Website is not archived.",
                    status_code=409,
                    code="WEBSITE_NOT_ARCHIVED",
                )

            restored_status = (
                PublicationStatus.UNPUBLISHED.value
                if existing_pub.get("published_version")
                else PublicationStatus.DRAFT.value
            )
            await publications_col.update_one(
                {"website_id": latest.website_id},
                {
                    "$set": {
                        "publication_status": restored_status,
                        "archived_at": None,
                        "updated_at": datetime.now(timezone.utc),
                    }
                },
            )
        except AppException:
            raise
        except PyMongoError as exc:
            raise AppException(
                message="Unable to restore website from archive right now.",
                status_code=503,
                code="DATABASE_WRITE_FAILED",
            ) from exc

        return await cls.get_publish_status(latest.website_id)

    @classmethod
    async def get_public_site_by_slug(cls, slug: str) -> PublicSiteResponse:
        """Resolve a public slug strictly to an immutable actively-published snapshot."""
        clean_slug = normalize_slug(slug)
        if not clean_slug or len(clean_slug) < MIN_SLUG_LENGTH:
            raise AppException(
                message="Published website was not found.",
                status_code=404,
                code="PUBLIC_SITE_NOT_FOUND",
            )

        publications_col, snapshots_col, _, _ = cls._get_collections()
        try:
            pub_doc = await publications_col.find_one(
                {
                    "slug": clean_slug,
                    "publication_status": PublicationStatus.PUBLISHED.value,
                }
            )
            if pub_doc is None or not pub_doc.get("current_snapshot_id"):
                raise AppException(
                    message="This website does not exist or is no longer published.",
                    status_code=404,
                    code="PUBLIC_SITE_NOT_FOUND",
                )

            snapshot_doc = await snapshots_col.find_one(
                {"snapshot_id": pub_doc["current_snapshot_id"]}
            )
        except AppException:
            raise
        except PyMongoError as exc:
            logger.error("Failed loading public site '%s': %s", clean_slug, exc.__class__.__name__)
            raise AppException(
                message="Unable to load website right now.",
                status_code=503,
                code="DATABASE_READ_FAILED",
            ) from exc

        if snapshot_doc is None:
            raise AppException(
                message="Published website snapshot was not found.",
                status_code=404,
                code="PUBLIC_SITE_NOT_FOUND",
            )

        return serialize_public_site_response(
            snapshot_doc=snapshot_doc,
            active_slug=pub_doc["slug"],
        )

    @classmethod
    async def list_dashboard_websites(
        cls,
        *,
        business_id: Optional[str] = None,
        owner_user_id: Optional[str] = None,
        include_archived: bool = True,
    ) -> DashboardWebsitesResponse:
        """Return enriched website cards and aggregate status overview scoped cleanly to owner."""
        publications_col, _, websites_col, businesses_col = cls._get_collections()

        cleaned_biz_id = business_id.strip() if business_id else None
        if cleaned_biz_id:
            biz = await BusinessService.get_business_by_id(cleaned_biz_id)
            if owner_user_id and biz.owner_user_id != owner_user_id:
                raise AppException(
                    message="You do not have permission to view websites for this business.",
                    status_code=403,
                    code="RESOURCE_OWNERSHIP_MISMATCH",
                )

        try:
            biz_filter: dict[str, Any] = {}
            if owner_user_id:
                biz_filter["owner_user_id"] = owner_user_id
            biz_docs = await businesses_col.find(biz_filter, {"_id": 0}).sort("created_at", -1).to_list(length=100)
            biz_map = {b["business_id"]: b for b in biz_docs}

            owned_ids = [b["business_id"] for b in biz_docs]
            web_query: dict[str, Any] = {"is_latest": True}
            pub_query: dict[str, Any] = {}
            if cleaned_biz_id:
                web_query["business_id"] = cleaned_biz_id
                pub_query["business_id"] = cleaned_biz_id
            elif owner_user_id:
                web_query["business_id"] = {"$in": owned_ids} if owned_ids else "__none__"
                pub_query["business_id"] = {"$in": owned_ids} if owned_ids else "__none__"

            latest_web_docs = await websites_col.find(web_query).sort("updated_at", -1).to_list(length=100)
            pub_docs = await publications_col.find(pub_query).to_list(length=200)
            pub_map = {p["website_id"]: p for p in pub_docs}
        except PyMongoError as exc:
            logger.error("Failed loading dashboard websites: %s", exc.__class__.__name__)
            raise AppException(
                message="Unable to load dashboard websites right now.",
                status_code=503,
                code="DATABASE_READ_FAILED",
            ) from exc

        cards: list[DashboardWebsiteCard] = []
        overview = DashboardOverview()

        for doc in latest_web_docs:
            web = serialize_website_document(doc)
            biz = biz_map.get(web.business_id, {})
            pub = pub_map.get(web.website_id)

            status_enum = (
                PublicationStatus(pub["publication_status"])
                if pub and pub.get("publication_status")
                else PublicationStatus.DRAFT
            )

            overview.total_websites += 1
            if status_enum == PublicationStatus.PUBLISHED:
                overview.published_websites += 1
            elif status_enum == PublicationStatus.UNPUBLISHED:
                overview.unpublished_websites += 1
            elif status_enum == PublicationStatus.ARCHIVED:
                overview.archived_websites += 1
            else:
                overview.draft_websites += 1

            if not include_archived and status_enum == PublicationStatus.ARCHIVED:
                continue

            slug = pub.get("slug") if pub else None
            suggested_slug = slug or normalize_slug(web.website_name) or f"site-{web.website_id[-6:]}"
            published_version = pub.get("published_version") if pub else None
            has_unpublished_changes = bool(
                published_version is not None and web.version > published_version
            )
            public_path = (
                f"/site/{slug}"
                if slug and status_enum == PublicationStatus.PUBLISHED
                else None
            )

            cards.append(
                DashboardWebsiteCard(
                    website_id=web.website_id,
                    business_id=web.business_id,
                    business_name=biz.get("business_name", web.website_name),
                    business_category=biz.get("category", web.generation_metadata.category),
                    website_name=web.website_name,
                    website_description=web.website_description,
                    publication_status=status_enum,
                    slug=slug,
                    suggested_slug=suggested_slug,
                    public_path=public_path,
                    latest_version=web.version,
                    published_version=published_version,
                    has_unpublished_changes=has_unpublished_changes,
                    page_count=web.generation_metadata.page_count,
                    section_count=web.generation_metadata.section_count,
                    theme_preset=web.theme.preset,
                    theme_palette=web.theme.palette,
                    thumbnail_url=_extract_thumbnail_url(doc.get("pages", [])),
                    created_at=web.created_at,
                    updated_at=web.updated_at,
                    published_at=pub.get("published_at") if pub else None,
                    unpublished_at=pub.get("unpublished_at") if pub else None,
                    archived_at=pub.get("archived_at") if pub else None,
                )
            )

        business_options = [
            DashboardBusinessOption(
                business_id=b["business_id"],
                business_name=b["business_name"],
                category=b["category"],
            )
            for b in biz_docs
        ]

        return DashboardWebsitesResponse(
            overview=overview,
            websites=cards,
            businesses=business_options,
            auth_notice=AUTH_SECURITY_NOTICE,
        )
