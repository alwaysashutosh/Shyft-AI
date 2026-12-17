"""Orchestrates structured business profile extraction, updates, conflict resolution, and versioning."""

import json
import logging
from pathlib import Path
from typing import Any, Optional

from pymongo.asynchronous.collection import AsyncCollection
from pymongo.errors import PyMongoError

from app.core.exceptions import AppException
from app.database.mongodb import mongodb_manager
from app.models.business_profile import (
    BUSINESS_PROFILES_COLLECTION,
    build_profile_version_document,
    generate_profile_id,
    serialize_profile_document,
)
from app.models.conversation import CONVERSATIONS_COLLECTION
from app.schemas.business import BusinessResponse
from app.schemas.business_profile import (
    BusinessProfileData,
    BusinessProfileResponse,
    ConflictResolutionInput,
    FactSource,
    GeminiProfileExtraction,
    OfferingItem,
    ProfileCompletenessResponse,
    ProfileConflict,
    ProfileSourceMetadata,
    ProfileUpdateRequest,
    TrackedValue,
    VerificationStatus,
)
from app.services.business_service import BusinessService
from app.services.gemini_service import GeminiService, GeminiUnavailableError
from app.services.profile_completeness import ProfileCompletenessEngine
from app.services.profile_merger import ProfileMerger
from app.services.profile_normalizer import ProfileNormalizer
from app.services.profile_validator import ProfileValidator

logger = logging.getLogger("shyft_studio.profile_extractor")

PROMPTS_DIR = Path(__file__).resolve().parent.parent / "prompts"


def _resolve_matching_conflict(
    conflicts: list[ProfileConflict],
    field_path: str,
    chosen_value: Any,
) -> None:
    """Mark any unresolved conflict for field_path as resolved when directly edited."""
    for conflict in conflicts:
        if conflict.field_path == field_path and conflict.status == "unresolved":
            conflict.status = "resolved"
            conflict.resolved_value = chosen_value
            conflict.resolution_choice = "custom"


def _confirmed_tracked(value: Any) -> TrackedValue[Any]:
    return TrackedValue(
        value=value,
        source=FactSource.DISCOVERY_ANSWER,
        confidence=1.0,
        verification_status=VerificationStatus.OWNER_CONFIRMED,
    )


class ProfileExtractorService:
    """Coordinates Gemini extraction, deterministic fallback, versioning, and owner edits."""

    def __init__(self, gemini_service: Optional[GeminiService] = None) -> None:
        self._gemini = gemini_service or GeminiService()
        self._extraction_template = (PROMPTS_DIR / "profile_extraction.txt").read_text(
            encoding="utf-8"
        )

    @staticmethod
    def _get_profiles_collection() -> AsyncCollection:
        if not mongodb_manager.is_configured or mongodb_manager.client is None:
            raise AppException(
                message="Database service is currently unavailable.",
                status_code=503,
                code="DATABASE_UNAVAILABLE",
            )
        return mongodb_manager.get_collection(BUSINESS_PROFILES_COLLECTION)

    @staticmethod
    def _get_conversations_collection() -> AsyncCollection:
        if not mongodb_manager.is_configured or mongodb_manager.client is None:
            raise AppException(
                message="Database service is currently unavailable.",
                status_code=503,
                code="DATABASE_UNAVAILABLE",
            )
        return mongodb_manager.get_collection(CONVERSATIONS_COLLECTION)

    async def _run_gemini_extraction(
        self,
        *,
        business: BusinessResponse,
        collected_information: dict[str, Any],
        messages: list[dict[str, Any]],
    ) -> Optional[GeminiProfileExtraction]:
        if not self._gemini.is_configured:
            logger.info("Gemini not configured; using deterministic profile extraction.")
            return None

        allowed_keys = ProfileNormalizer.get_allowed_industry_keys(business.category)
        transcript_lines = [
            f"{'Assistant' if m.get('role') == 'assistant' else 'Owner'}: {m.get('content', '')}"
            for m in messages
        ]

        prompt = self._extraction_template.format(
            allowed_industry_keys=", ".join(allowed_keys),
            onboarding_json=json.dumps(
                business.model_dump(mode="json"), ensure_ascii=False
            ),
            collected_information_json=json.dumps(
                collected_information, ensure_ascii=False
            ),
            transcript_text="\n".join(transcript_lines) or "No transcript messages.",
        )

        try:
            return await self._gemini.generate_structured_json(
                system_prompt=(
                    "You extract factual, structured business profiles strictly from user-provided "
                    "onboarding and discovery inputs without inventing facts or website copy."
                ),
                user_prompt=prompt,
                response_schema=GeminiProfileExtraction,
                temperature=0.1,
            )
        except GeminiUnavailableError as exc:
            logger.warning("Gemini extraction unavailable; falling back deterministically: %s", exc)
            return None
        except Exception as exc:
            logger.warning(
                "Unexpected Gemini extraction error (%s); falling back deterministically.",
                exc.__class__.__name__,
            )
            return None

    async def _persist_new_version(
        self,
        *,
        business_id: str,
        profile_id: str,
        version: int,
        is_confirmed: bool,
        profile: BusinessProfileData,
        source_metadata: ProfileSourceMetadata,
        conflicts: list[ProfileConflict],
    ) -> BusinessProfileResponse:
        completeness = ProfileCompletenessEngine.evaluate(
            profile=profile,
            conflicts=conflicts,
        )
        document = build_profile_version_document(
            profile_id=profile_id,
            business_id=business_id,
            version=version,
            is_confirmed=is_confirmed,
            profile=profile,
            source_metadata=source_metadata,
            conflicts=conflicts,
            completeness=completeness,
        )

        collection = self._get_profiles_collection()
        try:
            await collection.update_many(
                {"business_id": business_id, "is_latest": True},
                {"$set": {"is_latest": False}},
            )
            await collection.insert_one(document)
        except PyMongoError as exc:
            logger.error(
                "Failed persisting business profile v%d for '%s': %s",
                version,
                business_id,
                exc.__class__.__name__,
            )
            raise AppException(
                message="Unable to save business profile right now. Please try again.",
                status_code=503,
                code="DATABASE_WRITE_FAILED",
            ) from exc

        logger.info(
            "Saved business profile '%s' v%d for business '%s'.",
            profile_id,
            version,
            business_id,
        )
        return serialize_profile_document(document)

    async def _get_latest_document(
        self,
        business_id: str,
        version: Optional[int] = None,
    ) -> dict[str, Any]:
        collection = self._get_profiles_collection()
        query: dict[str, Any] = {"business_id": business_id}
        if version is not None:
            query["version"] = version
        else:
            query["is_latest"] = True

        try:
            doc = await collection.find_one(query, sort=[("version", -1)])
        except PyMongoError as exc:
            logger.error(
                "Failed retrieving profile for '%s': %s",
                business_id,
                exc.__class__.__name__,
            )
            raise AppException(
                message="Unable to load business profile right now.",
                status_code=503,
                code="DATABASE_READ_FAILED",
            ) from exc

        if doc is None:
            raise AppException(
                message="Business profile has not been extracted yet.",
                status_code=404,
                code="PROFILE_NOT_FOUND",
            )
        return doc

    async def extract_or_refresh(self, business_id: str) -> BusinessProfileResponse:
        """Extract or refresh a normalized business profile from onboarding + discovery."""
        business = await BusinessService.get_business_by_id(business_id)
        conversations_col = self._get_conversations_collection()

        try:
            conversation = await conversations_col.find_one({"business_id": business.business_id})
        except PyMongoError as exc:
            logger.error(
                "Failed reading discovery conversation for '%s': %s",
                business.business_id,
                exc.__class__.__name__,
            )
            raise AppException(
                message="Unable to load discovery data right now.",
                status_code=503,
                code="DATABASE_READ_FAILED",
            ) from exc

        if conversation is None:
            raise AppException(
                message="Complete business discovery before extracting a profile.",
                status_code=404,
                code="DISCOVERY_NOT_FOUND",
            )

        collected_info = conversation.get("collected_information", {})
        messages = conversation.get("messages", [])

        if conversation.get("status") != "completed" and not collected_info:
            raise AppException(
                message="Please answer at least one discovery question before building the profile.",
                status_code=409,
                code="DISCOVERY_INCOMPLETE",
            )

        gemini_extraction = await self._run_gemini_extraction(
            business=business,
            collected_information=collected_info,
            messages=messages,
        )

        merged_profile, conflicts = ProfileMerger.merge(
            business=business,
            collected_information=collected_info,
            messages=messages,
            gemini_extraction=gemini_extraction,
        )
        validated_profile = ProfileValidator.enforce_factual_guardrails(
            merged_profile,
            business.category,
        )

        # Determine version & preserve profile_id across versions
        profiles_col = self._get_profiles_collection()
        existing_latest = await profiles_col.find_one(
            {"business_id": business.business_id},
            sort=[("version", -1)],
        )
        if existing_latest is not None:
            profile_id = existing_latest["profile_id"]
            next_version = existing_latest["version"] + 1
        else:
            profile_id = generate_profile_id()
            next_version = 1

        source_metadata = ProfileSourceMetadata(
            business_id=business.business_id,
            conversation_id=conversation.get("conversation_id") or conversation.get("_id"),
            discovery_status=conversation.get("status"),
            extraction_method=(
                "gemini" if gemini_extraction is not None else "deterministic_fallback"
            ),
            onboarding_updated_at=business.updated_at,
            discovery_updated_at=conversation.get("updated_at"),
        )

        return await self._persist_new_version(
            business_id=business.business_id,
            profile_id=profile_id,
            version=next_version,
            is_confirmed=False,
            profile=validated_profile,
            source_metadata=source_metadata,
            conflicts=conflicts,
        )

    async def get_profile(
        self,
        business_id: str,
        *,
        version: Optional[int] = None,
    ) -> BusinessProfileResponse:
        """Retrieve the latest (or specified) version of a business profile."""
        await BusinessService.get_business_by_id(business_id)
        doc = await self._get_latest_document(business_id, version=version)
        return serialize_profile_document(doc)

    async def get_completeness(self, business_id: str) -> ProfileCompletenessResponse:
        """Return completeness, readiness, missing fields, and conflicts."""
        profile_res = await self.get_profile(business_id)
        comp = profile_res.completeness
        return ProfileCompletenessResponse(
            profile_id=profile_res.profile_id,
            business_id=profile_res.business_id,
            version=profile_res.version,
            is_confirmed=profile_res.is_confirmed,
            overall_percentage=comp.overall_percentage,
            is_ready_for_generation=comp.is_ready_for_generation,
            missing_required_fields=comp.missing_required_fields,
            missing_required_labels=comp.missing_required_labels,
            missing_optional_fields=comp.missing_optional_fields,
            missing_optional_labels=comp.missing_optional_labels,
            conflicts=comp.conflicts,
            category=comp.category,
        )

    @staticmethod
    def _apply_conflict_resolution(
        *,
        profile: BusinessProfileData,
        conflict: ProfileConflict,
        resolution: ConflictResolutionInput,
    ) -> None:
        if resolution.resolution_choice == "onboarding":
            chosen = conflict.onboarding_value
            src = FactSource.ONBOARDING
        elif resolution.resolution_choice == "discovery":
            chosen = conflict.discovery_value
            src = FactSource.DISCOVERY_ANSWER
        else:
            if resolution.custom_value is None or not str(resolution.custom_value).strip():
                raise AppException(
                    message=f"Please provide a custom value to resolve '{conflict.label}'.",
                    status_code=422,
                    code="INVALID_CONFLICT_RESOLUTION",
                )
            chosen = str(resolution.custom_value).strip()
            src = FactSource.DISCOVERY_ANSWER

        if conflict.field_path == "contact.phone":
            ProfileValidator.validate_contact_edits(phone=str(chosen))
            profile.contact.phone = TrackedValue(
                value=str(chosen),
                source=src,
                confidence=1.0,
                verification_status=VerificationStatus.OWNER_CONFIRMED,
            )
        elif conflict.field_path == "contact.email":
            ProfileValidator.validate_contact_edits(email=str(chosen))
            profile.contact.email = TrackedValue(
                value=str(chosen).lower(),
                source=src,
                confidence=1.0,
                verification_status=VerificationStatus.OWNER_CONFIRMED,
            )
        elif conflict.field_path == "identity.business_name":
            profile.identity.business_name = TrackedValue(
                value=str(chosen),
                source=src,
                confidence=1.0,
                verification_status=VerificationStatus.OWNER_CONFIRMED,
            )
        elif conflict.field_path == "location.city":
            profile.location.city = TrackedValue(
                value=str(chosen),
                source=src,
                confidence=1.0,
                verification_status=VerificationStatus.OWNER_CONFIRMED,
            )
        elif conflict.field_path == "location.full_address":
            profile.location.full_address = TrackedValue(
                value=str(chosen),
                source=src,
                confidence=1.0,
                verification_status=VerificationStatus.OWNER_CONFIRMED,
            )

        conflict.status = "resolved"
        conflict.resolved_value = chosen
        conflict.resolution_choice = resolution.resolution_choice

    async def update_profile(
        self,
        business_id: str,
        payload: ProfileUpdateRequest,
    ) -> BusinessProfileResponse:
        """Apply owner edits and conflict resolutions as a new profile version."""
        await BusinessService.get_business_by_id(business_id)
        latest_doc = await self._get_latest_document(business_id)
        current = serialize_profile_document(latest_doc)
        profile = current.profile.model_copy(deep=True)
        conflicts = [c.model_copy(deep=True) for c in current.conflicts]
        category = profile.identity.category.value

        ProfileValidator.validate_contact_edits(
            phone=payload.phone,
            email=payload.email,
            existing_website=payload.existing_website,
        )

        # Resolve conflicts first
        if payload.conflict_resolutions:
            conflict_map = {c.conflict_id: c for c in conflicts}
            for res in payload.conflict_resolutions:
                target = conflict_map.get(res.conflict_id)
                if target is None:
                    raise AppException(
                        message=f"Conflict '{res.conflict_id}' was not found.",
                        status_code=404,
                        code="CONFLICT_NOT_FOUND",
                    )
                self._apply_conflict_resolution(
                    profile=profile,
                    conflict=target,
                    resolution=res,
                )

        # Helper for scalar updates
        def _set_optional_str(val: Optional[str]) -> Optional[TrackedValue[str]]:
            if val is None:
                return None
            cleaned = ProfileNormalizer.clean_string(val)
            return _confirmed_tracked(cleaned) if cleaned else None

        # Identity
        if payload.business_name is not None:
            profile.identity.business_name = TrackedValue(
                value=payload.business_name,
                source=FactSource.ONBOARDING,
                confidence=1.0,
                verification_status=VerificationStatus.OWNER_CONFIRMED,
            )
            _resolve_matching_conflict(conflicts, "identity.business_name", payload.business_name)
        if payload.description is not None:
            profile.identity.description = TrackedValue(
                value=payload.description,
                source=FactSource.ONBOARDING,
                confidence=1.0,
                verification_status=VerificationStatus.OWNER_CONFIRMED,
            )
        if "tagline" in payload.model_fields_set:
            profile.identity.tagline = _set_optional_str(payload.tagline)
        if "year_established" in payload.model_fields_set:
            profile.identity.year_established = (
                _confirmed_tracked(payload.year_established)
                if payload.year_established is not None
                else None
            )

        # Location
        if payload.country is not None:
            profile.location.country = _confirmed_tracked(payload.country)
        if "state" in payload.model_fields_set:
            profile.location.state = _set_optional_str(payload.state)
        if payload.city is not None:
            profile.location.city = _confirmed_tracked(payload.city)
            _resolve_matching_conflict(conflicts, "location.city", payload.city)
        if "full_address" in payload.model_fields_set:
            profile.location.full_address = _set_optional_str(payload.full_address)
            if payload.full_address:
                _resolve_matching_conflict(
                    conflicts, "location.full_address", payload.full_address
                )
        if "service_area" in payload.model_fields_set:
            profile.location.service_area = _set_optional_str(payload.service_area)

        # Audience
        if payload.target_customer_groups is not None:
            items = ProfileNormalizer.normalize_string_list(payload.target_customer_groups)
            profile.audience.target_customer_groups = (
                _confirmed_tracked(items) if items else None
            )
        if payload.customer_needs is not None:
            items = ProfileNormalizer.normalize_string_list(payload.customer_needs)
            profile.audience.customer_needs = _confirmed_tracked(items) if items else None
        if payload.customer_problems_addressed is not None:
            items = ProfileNormalizer.normalize_string_list(payload.customer_problems_addressed)
            profile.audience.customer_problems_addressed = (
                _confirmed_tracked(items) if items else None
            )

        # Offerings
        if payload.products is not None:
            profile.offerings.products = [
                OfferingItem(
                    name=name,
                    source=FactSource.DISCOVERY_ANSWER,
                    confidence=1.0,
                    verification_status=VerificationStatus.OWNER_CONFIRMED,
                )
                for name in ProfileNormalizer.normalize_string_list(payload.products)
            ]
        if payload.services is not None:
            profile.offerings.services = [
                OfferingItem(
                    name=name,
                    source=FactSource.DISCOVERY_ANSWER,
                    confidence=1.0,
                    verification_status=VerificationStatus.OWNER_CONFIRMED,
                )
                for name in ProfileNormalizer.normalize_string_list(payload.services)
            ]
        if payload.offering_categories is not None:
            items = ProfileNormalizer.normalize_string_list(payload.offering_categories)
            profile.offerings.categories = _confirmed_tracked(items) if items else None

        # USP
        if payload.main_differentiators is not None:
            items = ProfileNormalizer.normalize_string_list(payload.main_differentiators)
            profile.unique_selling_proposition.main_differentiators = (
                _confirmed_tracked(items) if items else None
            )
        if payload.business_strengths is not None:
            items = ProfileNormalizer.normalize_string_list(payload.business_strengths)
            profile.unique_selling_proposition.business_strengths = (
                _confirmed_tracked(items) if items else None
            )
        if "brand_positioning" in payload.model_fields_set:
            profile.unique_selling_proposition.brand_positioning = _set_optional_str(
                payload.brand_positioning
            )

        # Brand identity
        if payload.brand_personality is not None:
            items = ProfileNormalizer.normalize_string_list(payload.brand_personality)
            profile.brand_identity.brand_personality = (
                _confirmed_tracked(items) if items else None
            )
        if "preferred_communication_tone" in payload.model_fields_set:
            profile.brand_identity.preferred_communication_tone = _set_optional_str(
                payload.preferred_communication_tone
            )
        if payload.visual_preferences is not None:
            items = ProfileNormalizer.normalize_string_list(payload.visual_preferences)
            profile.brand_identity.visual_preferences = (
                _confirmed_tracked(items) if items else None
            )
        if payload.preferred_colors is not None:
            items = ProfileNormalizer.normalize_string_list(payload.preferred_colors)
            profile.brand_identity.preferred_colors = (
                _confirmed_tracked(items) if items else None
            )

        # Operations
        if "opening_hours" in payload.model_fields_set:
            profile.operations.opening_hours = _set_optional_str(payload.opening_hours)
        if "booking_process" in payload.model_fields_set:
            profile.operations.booking_process = _set_optional_str(payload.booking_process)
        if "reservation_process" in payload.model_fields_set:
            profile.operations.reservation_process = _set_optional_str(
                payload.reservation_process
            )
        if payload.delivery_options is not None:
            items = ProfileNormalizer.normalize_string_list(payload.delivery_options)
            profile.operations.delivery_options = (
                _confirmed_tracked(items) if items else None
            )
        if payload.payment_methods is not None:
            items = ProfileNormalizer.normalize_string_list(payload.payment_methods)
            profile.operations.payment_methods = (
                _confirmed_tracked(items) if items else None
            )
        if payload.customer_inquiry_channels is not None:
            items = ProfileNormalizer.normalize_string_list(payload.customer_inquiry_channels)
            profile.operations.customer_inquiry_channels = (
                _confirmed_tracked(items) if items else None
            )

        # Contact
        if payload.phone is not None:
            cleaned_phone = ProfileNormalizer.clean_string(payload.phone)
            if cleaned_phone:
                profile.contact.phone = _confirmed_tracked(cleaned_phone)
                _resolve_matching_conflict(conflicts, "contact.phone", cleaned_phone)
        if payload.email is not None:
            cleaned_email = ProfileNormalizer.clean_string(payload.email)
            if cleaned_email:
                profile.contact.email = _confirmed_tracked(cleaned_email.lower())
                _resolve_matching_conflict(conflicts, "contact.email", cleaned_email.lower())
        if "existing_website" in payload.model_fields_set:
            profile.contact.existing_website = _set_optional_str(payload.existing_website)
        if payload.social_media_links is not None:
            items = ProfileNormalizer.normalize_string_list(payload.social_media_links)
            profile.contact.social_media_links = (
                _confirmed_tracked(items) if items else None
            )

        # Industry-specific edits
        if payload.industry_specific is not None:
            allowed_keys = set(ProfileNormalizer.get_allowed_industry_keys(category))
            updated_ind = dict(profile.industry_specific)
            for key, raw_val in payload.industry_specific.items():
                if key not in allowed_keys:
                    raise AppException(
                        message=f"Unsupported field '{key}' for business category.",
                        status_code=422,
                        code="INVALID_INDUSTRY_FIELD",
                    )
                if raw_val is None or raw_val == "" or raw_val == []:
                    updated_ind.pop(key, None)
                else:
                    updated_ind[key] = _confirmed_tracked(raw_val)
            profile.industry_specific = updated_ind

        profile = ProfileValidator.enforce_factual_guardrails(profile, category)
        completeness = ProfileCompletenessEngine.evaluate(
            profile=profile,
            conflicts=conflicts,
        )

        is_confirmed = current.is_confirmed
        if payload.confirm_profile is True:
            if not completeness.is_ready_for_generation:
                raise AppException(
                    message=(
                        "Please resolve conflicts and fill in missing required information "
                        "before confirming the profile."
                    ),
                    status_code=409,
                    code="PROFILE_NOT_READY",
                )
            is_confirmed = True

        source_metadata = ProfileSourceMetadata(
            business_id=current.business_id,
            conversation_id=current.source_metadata.conversation_id,
            discovery_status=current.source_metadata.discovery_status,
            extraction_method="owner_edit",
            onboarding_updated_at=current.source_metadata.onboarding_updated_at,
            discovery_updated_at=current.source_metadata.discovery_updated_at,
        )

        return await self._persist_new_version(
            business_id=business_id,
            profile_id=current.profile_id,
            version=current.version + 1,
            is_confirmed=is_confirmed,
            profile=profile,
            source_metadata=source_metadata,
            conflicts=conflicts,
        )
