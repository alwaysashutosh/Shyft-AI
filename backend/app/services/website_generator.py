"""Orchestrates end-to-end AI website specification generation and regeneration."""

import json
import logging
from pathlib import Path
from typing import Optional

from app.core.exceptions import AppException
from app.schemas.business_profile import BusinessProfileResponse
from app.schemas.website import (
    DesignDecisionSummary,
    GeminiWebsiteBundle,
    SectionType,
    ThemeConfig,
    WebsiteGenerationMetadata,
    WebsiteGenerationPreferences,
    WebsiteListResponse,
    WebsiteResponse,
)
from app.services.business_service import BusinessService
from app.services.design_system import DesignDecisionEngine, SECTION_ALLOWED_VARIANTS
from app.services.gemini_service import GeminiService, GeminiUnavailableError
from app.services.profile_extractor import ProfileExtractorService
from app.services.theme_generator import ThemeGenerator
from app.services.website_content_generator import WebsiteContentGenerator
from app.services.website_persistence import WebsitePersistenceService
from app.services.website_planner import WebsitePlanner
from app.services.website_validator import WebsiteValidator

logger = logging.getLogger("shyft_studio.website_generator")

PROMPTS_DIR = Path(__file__).resolve().parent.parent / "prompts"


class WebsiteGeneratorService:
    """Coordinates profile verification, AI generation, validation, and versioned persistence."""

    def __init__(
        self,
        *,
        gemini_service: Optional[GeminiService] = None,
        profile_service: Optional[ProfileExtractorService] = None,
    ) -> None:
        self._gemini = gemini_service or GeminiService()
        self._profile_service = profile_service or ProfileExtractorService(
            gemini_service=self._gemini
        )
        self._prompt_template = (PROMPTS_DIR / "website_generation.txt").read_text(
            encoding="utf-8"
        )

    @staticmethod
    def _ensure_profile_ready(profile_res: BusinessProfileResponse) -> None:
        """Reject generation when required facts are missing, conflicted, or unconfirmed."""
        unresolved_conflicts = [
            {"conflict_id": c.conflict_id, "label": c.label, "field_path": c.field_path}
            for c in profile_res.conflicts
            if c.status == "unresolved"
        ]

        if not profile_res.is_ready_for_generation:
            missing_labels = profile_res.completeness.missing_required_labels
            parts = []
            if unresolved_conflicts:
                parts.append(
                    f"resolve {len(unresolved_conflicts)} conflicting detail(s)"
                )
            if missing_labels:
                parts.append(
                    f"complete required info ({', '.join(missing_labels)})"
                )
            detail_msg = " and ".join(parts) or "complete required profile details"
            raise AppException(
                message=f"Your business profile isn't ready yet. Please {detail_msg} first.",
                status_code=409,
                code="PROFILE_NOT_READY",
                details={
                    "missing_required_fields": profile_res.completeness.missing_required_fields,
                    "missing_required_labels": missing_labels,
                    "unresolved_conflicts": unresolved_conflicts,
                },
            )

        if not profile_res.is_confirmed:
            raise AppException(
                message=(
                    "Please review and confirm your business profile before generating "
                    "your website."
                ),
                status_code=409,
                code="PROFILE_NOT_CONFIRMED",
                details={
                    "profile_version": profile_res.version,
                    "is_confirmed": False,
                },
            )

    async def _run_gemini_generation(
        self,
        *,
        profile_res: BusinessProfileResponse,
        preferences: Optional[WebsiteGenerationPreferences],
    ) -> Optional[GeminiWebsiteBundle]:
        if not self._gemini.is_configured:
            logger.info("Gemini not configured; using deterministic website generation.")
            return None

        eligible_types = sorted(
            t.value for t in WebsitePlanner.get_eligible_section_types(profile_res)
        )
        prompt = self._prompt_template.format(
            allowed_section_types=", ".join(eligible_types),
            profile_json=json.dumps(
                profile_res.profile.model_dump(mode="json"), ensure_ascii=False
            ),
            preferences_json=json.dumps(
                preferences.model_dump(mode="json") if preferences else {},
                ensure_ascii=False,
            ),
        )

        try:
            return await self._gemini.generate_structured_json(
                system_prompt=(
                    "You are Shyft Studio's website specification architect. "
                    "Produce clean, strictly factual, structured JSON website plans and copy."
                ),
                user_prompt=prompt,
                response_schema=GeminiWebsiteBundle,
                temperature=0.3,
            )
        except GeminiUnavailableError as exc:
            logger.warning(
                "Gemini website generation unavailable; falling back deterministically: %s",
                exc,
            )
            return None
        except Exception as exc:
            logger.warning(
                "Unexpected error in Gemini website generation (%s); falling back.",
                exc.__class__.__name__,
            )
            return None

    async def _build_and_persist(
        self,
        *,
        profile_res: BusinessProfileResponse,
        preferences: Optional[WebsiteGenerationPreferences],
        target_website_id: Optional[str] = None,
        previous_theme: Optional[ThemeConfig] = None,
    ) -> WebsiteResponse:
        profile_version_id = f"{profile_res.profile_id}_v{profile_res.version}"

        gemini_bundle = await self._run_gemini_generation(
            profile_res=profile_res,
            preferences=preferences,
        )

        gemini_section_variants: dict[SectionType, str] = {}
        if gemini_bundle and gemini_bundle.pages:
            for g_page in gemini_bundle.pages:
                for g_sec in g_page.sections:
                    if g_sec.layout_variant and g_sec.type not in gemini_section_variants:
                        allowed = SECTION_ALLOWED_VARIANTS.get(g_sec.type, ())
                        if g_sec.layout_variant in allowed:
                            gemini_section_variants[g_sec.type] = g_sec.layout_variant

        design_decisions = DesignDecisionEngine.decide(
            profile_res=profile_res,
            preferences=preferences,
            gemini_direction=gemini_bundle.design_direction if gemini_bundle else None,
            gemini_hero=gemini_bundle.hero_composition if gemini_bundle else None,
            gemini_pairing=gemini_bundle.typography_pairing_id if gemini_bundle else None,
            gemini_motion=gemini_bundle.motion_profile if gemini_bundle else None,
            gemini_section_variants=gemini_section_variants,
            gemini_reason=gemini_bundle.design_reasoning if gemini_bundle else None,
            previous_theme=previous_theme,
        )

        theme = ThemeGenerator.generate_theme(
            profile_res=profile_res,
            preferences=preferences,
            gemini_recommended=(
                gemini_bundle.recommended_theme_preset if gemini_bundle else None
            ),
            design_decisions=design_decisions,
            previous_theme=previous_theme,
        )
        planned_pages = WebsitePlanner.plan_website(
            profile_res=profile_res,
            preferences=preferences,
            gemini_bundle=gemini_bundle,
        )
        pages, navigation = WebsiteContentGenerator.generate_pages_and_navigation(
            planned_pages=planned_pages,
            profile_res=profile_res,
            gemini_bundle=gemini_bundle,
            design_decisions=design_decisions,
        )
        pages, theme, navigation = WebsiteValidator.validate_and_sanitize(
            pages=pages,
            theme=theme,
            navigation=navigation,
            profile_res=profile_res,
        )

        section_count = sum(len(page.sections) for page in pages)
        resolved_variants = {}
        for page in pages:
            for sec in page.sections:
                if sec.type.value not in resolved_variants:
                    resolved_variants[sec.type.value] = sec.layout.variant

        design_summary = DesignDecisionSummary(
            design_direction=design_decisions.direction_spec.direction,
            design_direction_label=design_decisions.direction_spec.label,
            hero_composition=design_decisions.hero_composition,
            typography_pairing_id=design_decisions.typography_pairing.pairing_id,
            typography_pairing_label=design_decisions.typography_pairing.label,
            motion_profile=design_decisions.motion_profile,
            respects_reduced_motion=True,
            section_variants=resolved_variants,
            visual_hierarchy=design_decisions.direction_spec.visual_hierarchy,
            image_treatment=design_decisions.direction_spec.image_treatment,
            design_reasoning=design_decisions.design_reasoning,
            preserved_from_previous_draft=design_decisions.preserved_from_previous_draft,
        )

        metadata = WebsiteGenerationMetadata(
            generation_method=(
                "gemini" if gemini_bundle is not None else "deterministic_fallback"
            ),
            category=profile_res.profile.identity.category.value.value,
            theme_preset=theme.preset,
            page_count=len(pages),
            section_count=section_count,
            preferences=preferences,
            save_source="regenerated" if target_website_id and previous_theme is not None else "generated",
            design_summary=design_summary,
        )

        return await WebsitePersistenceService.save_website_version(
            business_id=profile_res.business_id,
            profile_id=profile_res.profile_id,
            profile_version=profile_res.version,
            profile_version_id=profile_version_id,
            website_name=profile_res.profile.identity.business_name.value,
            website_description=profile_res.profile.identity.description.value,
            pages=pages,
            theme=theme,
            navigation=navigation,
            generation_metadata=metadata,
            target_website_id=target_website_id,
        )

    async def generate_website(
        self,
        *,
        business_id: str,
        preferences: Optional[WebsiteGenerationPreferences] = None,
    ) -> WebsiteResponse:
        """Generate a website draft from the latest approved profile (idempotent per version/prefs)."""
        profile_res = await self._profile_service.get_profile(business_id)
        self._ensure_profile_ready(profile_res)

        profile_version_id = f"{profile_res.profile_id}_v{profile_res.version}"
        existing_latest = await WebsitePersistenceService.get_latest_for_business(
            profile_res.business_id
        )

        if existing_latest is not None and existing_latest.profile_version_id == profile_version_id:
            existing_prefs = existing_latest.generation_metadata.preferences
            if preferences is None or existing_prefs == preferences:
                return existing_latest

        target_id = existing_latest.website_id if existing_latest else None
        return await self._build_and_persist(
            profile_res=profile_res,
            preferences=preferences,
            target_website_id=target_id,
        )

    async def regenerate_website(
        self,
        *,
        website_id: str,
        preferences: Optional[WebsiteGenerationPreferences] = None,
    ) -> WebsiteResponse:
        """Always generate a fresh website version using the latest approved profile."""
        existing = await WebsitePersistenceService.get_website_by_id(website_id)
        profile_res = await self._profile_service.get_profile(existing.business_id)
        self._ensure_profile_ready(profile_res)

        effective_prefs = preferences or existing.generation_metadata.preferences
        return await self._build_and_persist(
            profile_res=profile_res,
            preferences=effective_prefs,
            target_website_id=existing.website_id,
            previous_theme=existing.theme,
        )

    async def get_website(
        self,
        website_id: str,
        *,
        version: Optional[int] = None,
    ) -> WebsiteResponse:
        """Retrieve a generated website specification by website_id."""
        return await WebsitePersistenceService.get_website_by_id(
            website_id,
            version=version,
        )

    async def list_business_websites(self, business_id: str) -> WebsiteListResponse:
        """Return the latest website draft and all saved versions for a business."""
        await BusinessService.get_business_by_id(business_id)
        return await WebsitePersistenceService.list_websites_for_business(business_id)
