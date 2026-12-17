"""Controlled two-image website generation orchestrator (hero + supporting)."""

import copy
import logging
from typing import Any, Optional

from app.core.config import Settings, get_settings
from app.core.exceptions import AppException
from app.schemas.asset import AssetResponse
from app.schemas.business import BusinessResponse
from app.schemas.business_profile import BusinessProfileResponse
from app.schemas.image_generation import (
    TERMINAL_JOB_STATUSES,
    ApplyWebsiteImagesRequest,
    ApplyWebsiteImagesResponse,
    GenerationJobResponse,
    GenerationJobStatus,
    ImageGenerationRequest,
    ImagePurpose,
    ImageRole,
    PrepareWebsiteImagesRequest,
    PromptSuggestionInput,
    SubmitWebsiteImagesRequest,
    WebsiteImageSpec,
    WebsiteImagesPlanResponse,
    WebsiteImagesStatusResponse,
)
from app.schemas.website import (
    SectionType,
    WebsitePage,
    WebsiteResponse,
    WebsiteSection,
    WebsiteUpdateRequest,
)
from app.services.asset_prompt_service import AssetPromptService, sanitize_prompt_fragment
from app.services.asset_service import AssetService
from app.services.business_service import BusinessService
from app.services.generation_job_repository import GenerationJobRepository
from app.services.image_generation_service import ImageGenerationService
from app.services.kie_model_registry import KieModelRegistry, KieModelSpec, USD_PER_KIE_CREDIT
from app.services.profile_extractor import ProfileExtractorService
from app.services.website_editor_service import WebsiteEditorService
from app.services.website_persistence import WebsitePersistenceService

logger = logging.getLogger("shyft_studio.website_images")

MAX_WEBSITE_AI_IMAGES = 2
DEFAULT_WEBSITE_IMAGE_MODEL_ID = "seedream/5-pro-text-to-image"
FALLBACK_WEBSITE_IMAGE_MODEL_ID = "google/nano-banana"
HERO_ASPECT_RATIO = "16:9"
SUPPORTING_ASPECT_RATIO = "4:3"


class WebsiteImageOrchestrator:
    """Coordinates grounded prompt planning, explicit approval, status polling, and draft attachment."""

    def __init__(
        self,
        *,
        settings: Optional[Settings] = None,
        repository: Optional[GenerationJobRepository] = None,
        image_generation_service: Optional[ImageGenerationService] = None,
        prompt_service: Optional[AssetPromptService] = None,
        business_service: Any = BusinessService,
        website_service: Any = WebsitePersistenceService,
        profile_service: Optional[ProfileExtractorService] = None,
        asset_service: Any = AssetService,
        website_editor_service: Any = WebsiteEditorService,
    ) -> None:
        self._settings = settings or get_settings()
        self._repository = repository or GenerationJobRepository()
        self._prompt_service = prompt_service or AssetPromptService()
        self._business_service = business_service
        self._website_service = website_service
        self._profile_service = profile_service or ProfileExtractorService()
        self._asset_service = asset_service
        self._website_editor_service = website_editor_service
        self._image_generation_service = image_generation_service or ImageGenerationService(
            settings=self._settings,
            repository=self._repository,
            prompt_service=self._prompt_service,
            business_service=self._business_service,
            website_service=self._website_service,
            profile_service=self._profile_service,
            asset_service=self._asset_service,
        )

    @staticmethod
    def website_idempotency_key(website_id: str, image_role: ImageRole) -> str:
        """Deterministic website- and role-scoped idempotency key preventing duplicates."""
        return f"webimg:{website_id.strip()}:{image_role}"

    async def _load_verified_context(
        self,
        website_id: str,
        *,
        business_id: str,
    ) -> tuple[BusinessResponse, WebsiteResponse, Optional[BusinessProfileResponse]]:
        business = await self._business_service.get_business_by_id(business_id)
        website = await self._website_service.get_website_by_id(website_id)
        if website.business_id != business.business_id:
            raise AppException(
                message="Website does not belong to the specified business.",
                status_code=403,
                code="WEBSITE_OWNERSHIP_MISMATCH",
            )

        profile: Optional[BusinessProfileResponse] = None
        try:
            profile = await self._profile_service.get_profile(business.business_id)
        except AppException as exc:
            if exc.status_code != 404:
                raise

        return business, website, profile

    @staticmethod
    def _select_model_spec(preferred_model_id: Optional[str] = None) -> tuple[Optional[KieModelSpec], Optional[str]]:
        """Choose an enabled, verified text-to-image model with reliable pricing."""
        if preferred_model_id:
            spec = KieModelRegistry.validate_model_for_generation(
                preferred_model_id,
                mode="text_to_image",
                input_image_count=0,
            )
            if "image_to_image" in spec.supported_modes:
                raise AppException(
                    message="Reference-image models are not enabled for automated website generation.",
                    status_code=422,
                    code="INVALID_GENERATION_PARAMETERS",
                )
            return spec, None

        candidates = [DEFAULT_WEBSITE_IMAGE_MODEL_ID, FALLBACK_WEBSITE_IMAGE_MODEL_ID]
        for model_meta in KieModelRegistry.list_models(include_disabled=False):
            if model_meta.model_id not in candidates:
                candidates.append(model_meta.model_id)

        for candidate_id in candidates:
            try:
                spec = KieModelRegistry.get_spec(candidate_id)
            except AppException:
                continue
            if (
                spec.enabled
                and spec.pricing_available
                and spec.supported_modes == ("text_to_image",)
                and spec.aspect_ratios_verified
            ):
                return spec, None

        return None, "No enabled text-to-image model currently has verified credit pricing."

    @staticmethod
    def _ordered_pages(website: WebsiteResponse) -> list[WebsitePage]:
        home_first = [p for p in website.pages if p.slug == "/"]
        others = [p for p in website.pages if p.slug != "/"]
        return [*home_first, *others]

    @classmethod
    def _find_hero_target(cls, website: WebsiteResponse) -> tuple[Optional[str], str, str]:
        for page in cls._ordered_pages(website):
            for section in page.sections:
                if section.type == SectionType.HERO:
                    return section.section_id, section.type.value, "content.image_url"
        return None, SectionType.HERO.value, "content.image_url"

    @classmethod
    def _find_supporting_target(
        cls, website: WebsiteResponse
    ) -> tuple[ImagePurpose, Optional[str], str, str]:
        pages = cls._ordered_pages(website)
        for page in pages:
            for section in page.sections:
                if section.type in {SectionType.SERVICES, SectionType.PRODUCTS, SectionType.MENU}:
                    items = (section.content or {}).get("items")
                    if isinstance(items, list) and len(items) > 0:
                        purpose = (
                            ImagePurpose.PRODUCT
                            if section.type == SectionType.PRODUCTS
                            else ImagePurpose.SERVICE
                        )
                        return (
                            purpose,
                            section.section_id,
                            section.type.value,
                            "content.items[0].image_url",
                        )

        for page in pages:
            for section in page.sections:
                if section.type == SectionType.ABOUT:
                    return ImagePurpose.ABOUT, section.section_id, section.type.value, "content.image_url"

        return ImagePurpose.ABOUT, None, SectionType.ABOUT.value, "library_only"

    @staticmethod
    def _filter_role_jobs(
        jobs: list[GenerationJobResponse],
    ) -> tuple[Optional[GenerationJobResponse], Optional[GenerationJobResponse], list[GenerationJobResponse]]:
        hero_job: Optional[GenerationJobResponse] = None
        supporting_job: Optional[GenerationJobResponse] = None
        for job in jobs:
            if job.image_role == "hero" and hero_job is None:
                hero_job = job
            elif job.image_role == "supporting" and supporting_job is None:
                supporting_job = job
        ordered = [j for j in (hero_job, supporting_job) if j is not None]
        return hero_job, supporting_job, ordered

    async def prepare_website_images(
        self,
        website_id: str,
        payload: PrepareWebsiteImagesRequest,
    ) -> WebsiteImagesPlanResponse:
        """Build exactly two grounded prompts and indicative estimates without spending credits."""
        business, website, profile = await self._load_verified_context(
            website_id,
            business_id=payload.business_id,
        )

        spec, model_unavailable_reason = self._select_model_spec(payload.preferred_model_id)
        existing_all = await self._repository.list_website_jobs(
            website.website_id,
            business_id=business.business_id,
        )
        _, _, existing_role_jobs = self._filter_role_jobs(existing_all)

        hero_sec_id, hero_sec_type, hero_slot = self._find_hero_target(website)
        supp_purpose, supp_sec_id, supp_sec_type, supp_slot = self._find_supporting_target(website)

        design_direction = (
            website.generation_metadata.design_summary.design_direction.value
            if website.generation_metadata and website.generation_metadata.design_summary
            else None
        )

        hero_aspect = HERO_ASPECT_RATIO
        supp_aspect = SUPPORTING_ASPECT_RATIO
        quality = (spec.default_quality or spec.supported_qualities[0]) if spec and spec.supported_qualities else "standard"

        per_image_credits: Optional[float] = None
        per_image_usd: Optional[float] = None
        pricing_disclaimer = (
            "Indicative credit estimate based on documented KIE pricing tables; "
            "actual balance charges depend on provider billing."
        )
        pricing_confidence = "unknown"

        if spec is not None and spec.pricing_available:
            estimate = KieModelRegistry.estimate_credits(
                spec.model_id,
                quality=quality,
                input_image_count=0,
            )
            per_image_credits = estimate.estimated_credits
            per_image_usd = estimate.estimated_usd
            pricing_confidence = estimate.pricing_confidence
            pricing_disclaimer = estimate.pricing_disclaimer

        hero_prompt_res = await self._prompt_service.generate_prompt(
            PromptSuggestionInput(
                business_id=business.business_id,
                website_id=website.website_id,
                purpose=ImagePurpose.HERO,
                section_id=hero_sec_id,
                section_type=hero_sec_type,
                aspect_ratio=hero_aspect,
                design_direction=design_direction,
            ),
            business=business,
            profile=profile,
            website=website,
        )

        supporting_prompt_res = await self._prompt_service.generate_prompt(
            PromptSuggestionInput(
                business_id=business.business_id,
                website_id=website.website_id,
                purpose=supp_purpose,
                section_id=supp_sec_id,
                section_type=supp_sec_type,
                aspect_ratio=supp_aspect,
                design_direction=design_direction,
            ),
            business=business,
            profile=profile,
            website=website,
        )

        specs = [
            WebsiteImageSpec(
                image_role="hero",
                purpose=ImagePurpose.HERO,
                target_section_id=hero_sec_id,
                target_section_type=hero_sec_type,
                target_slot=hero_slot,
                aspect_ratio=hero_aspect,
                quality=quality,
                prompt=hero_prompt_res.prompt,
                negative_prompt=hero_prompt_res.negative_prompt,
                illustrative_disclaimer=hero_prompt_res.illustrative_disclaimer,
                source_engine=hero_prompt_res.source_engine,
                estimated_credits=per_image_credits,
                estimated_usd=per_image_usd,
            ),
            WebsiteImageSpec(
                image_role="supporting",
                purpose=supp_purpose,
                target_section_id=supp_sec_id,
                target_section_type=supp_sec_type,
                target_slot=supp_slot,
                aspect_ratio=supp_aspect,
                quality=quality,
                prompt=supporting_prompt_res.prompt,
                negative_prompt=supporting_prompt_res.negative_prompt,
                illustrative_disclaimer=supporting_prompt_res.illustrative_disclaimer,
                source_engine=supporting_prompt_res.source_engine,
                estimated_credits=per_image_credits,
                estimated_usd=per_image_usd,
            ),
        ]

        generation_enabled = self._settings.is_kie_generation_enabled
        unavailable_reason: Optional[str] = None
        if not self._settings.KIE_GENERATION_ENABLED:
            unavailable_reason = "AI image generation is disabled on the server."
        elif not self._settings.is_kie_configured:
            unavailable_reason = "AI image generation provider is not configured on the server."
        elif model_unavailable_reason:
            unavailable_reason = model_unavailable_reason

        generation_available = bool(
            generation_enabled and spec is not None and spec.enabled and spec.pricing_available
        )

        total_credits = round(per_image_credits * MAX_WEBSITE_AI_IMAGES, 4) if per_image_credits is not None else None
        total_usd = round(total_credits * USD_PER_KIE_CREDIT, 4) if total_credits is not None else None

        return WebsiteImagesPlanResponse(
            website_id=website.website_id,
            business_id=business.business_id,
            generation_enabled=generation_enabled,
            generation_available=generation_available,
            unavailable_reason=unavailable_reason,
            model_id=spec.model_id if spec else None,
            model_display_name=spec.display_name if spec else None,
            pricing_confidence=pricing_confidence,
            pricing_disclaimer=pricing_disclaimer,
            total_estimated_credits=total_credits,
            total_estimated_usd=total_usd,
            max_website_images=MAX_WEBSITE_AI_IMAGES,
            specs=specs,
            existing_jobs=existing_role_jobs,
        )

    async def _build_status_response(
        self,
        *,
        website_id: str,
        business_id: str,
        hero_job: Optional[GenerationJobResponse],
        supporting_job: Optional[GenerationJobResponse],
        hero_assets: list[AssetResponse],
        supporting_assets: list[AssetResponse],
        polling_deferred: bool = False,
        poll_cooldown_seconds: Optional[float] = None,
    ) -> WebsiteImagesStatusResponse:
        cooldown = poll_cooldown_seconds or float(self._settings.KIE_STATUS_POLL_COOLDOWN_SECONDS)
        enabled = self._settings.is_kie_generation_enabled
        jobs = [j for j in (hero_job, supporting_job) if j is not None]

        if not jobs:
            overall = "not_started" if enabled else "unavailable"
            msg = (
                "Ready to review and approve two custom images for your website."
                if enabled
                else "Website draft is ready. AI image generation is currently disabled on the server."
            )
            return WebsiteImagesStatusResponse(
                website_id=website_id,
                business_id=business_id,
                generation_enabled=enabled,
                overall_status=overall,
                max_website_images=MAX_WEBSITE_AI_IMAGES,
                hero_job=hero_job,
                supporting_job=supporting_job,
                hero_assets=hero_assets,
                supporting_assets=supporting_assets,
                polling_deferred=polling_deferred,
                poll_cooldown_seconds=cooldown,
                status_message=msg,
            )

        statuses = {j.status for j in jobs}
        succeeded_count = sum(1 for j in jobs if j.status == GenerationJobStatus.SUCCEEDED)
        failed_count = sum(
            1 for j in jobs if j.status in {GenerationJobStatus.FAILED, GenerationJobStatus.EXPIRED}
        )
        active_count = sum(1 for j in jobs if j.status not in TERMINAL_JOB_STATUSES)

        if active_count > 0:
            overall = "generating"
            msg = "Creating your website images cleanly in the background. You can stay here or come back later."
        elif succeeded_count == MAX_WEBSITE_AI_IMAGES and len(jobs) == MAX_WEBSITE_AI_IMAGES:
            overall = "ready"
            msg = "Both custom website images are ready to use on your draft."
        elif succeeded_count > 0 and failed_count > 0:
            overall = "partial_failed"
            msg = "One website image succeeded and one could not complete. You can apply the ready image or upload your own."
        elif succeeded_count > 0:
            overall = "partial_ready"
            msg = "One website image is ready."
        elif failed_count == len(jobs):
            overall = "failed"
            msg = "We couldn't finish creating the AI images. You can still upload your own photos or continue without them."
        else:
            overall = "generating"
            msg = "Processing your website images."

        return WebsiteImagesStatusResponse(
            website_id=website_id,
            business_id=business_id,
            generation_enabled=enabled,
            overall_status=overall,
            max_website_images=MAX_WEBSITE_AI_IMAGES,
            hero_job=hero_job,
            supporting_job=supporting_job,
            hero_assets=hero_assets,
            supporting_assets=supporting_assets,
            polling_deferred=polling_deferred,
            poll_cooldown_seconds=cooldown,
            status_message=msg,
        )

    async def submit_website_images(
        self,
        website_id: str,
        payload: SubmitWebsiteImagesRequest,
    ) -> WebsiteImagesStatusResponse:
        """Enforce explicit owner approval, strict 2-image limit, and safe idempotent submission."""
        if not payload.explicit_approval:
            raise AppException(
                message="Please review and confirm image generation before creating images.",
                status_code=422,
                code="EXPLICIT_APPROVAL_REQUIRED",
            )

        self._image_generation_service._require_feature_enabled()

        plan = await self.prepare_website_images(
            website_id,
            PrepareWebsiteImagesRequest(
                business_id=payload.business_id,
                preferred_model_id=payload.preferred_model_id,
            ),
        )
        if not plan.generation_available or not plan.model_id:
            raise AppException(
                message=plan.unavailable_reason or "AI image generation is currently unavailable.",
                status_code=422,
                code="GENERATION_UNAVAILABLE",
            )

        model_spec = KieModelRegistry.validate_model_for_generation(
            plan.model_id,
            mode="text_to_image",
            input_image_count=0,
        )
        if not model_spec.pricing_available:
            raise AppException(
                message="Pricing for the selected model is unverified.",
                status_code=422,
                code="PRICING_UNAVAILABLE",
            )

        existing_all = await self._repository.list_website_jobs(
            plan.website_id,
            business_id=plan.business_id,
        )
        hero_job, supporting_job, _ = self._filter_role_jobs(existing_all)
        role_map = {"hero": hero_job, "supporting": supporting_job}
        custom_prompts = {
            "hero": payload.hero_prompt,
            "supporting": payload.supporting_prompt,
        }

        for spec_item in plan.specs:
            role = spec_item.image_role
            if role_map.get(role) is not None:
                # Strict B2.6 policy: reuse existing job for this role rather than spending more credits.
                continue

            raw_override = custom_prompts.get(role)
            resolved_prompt = spec_item.prompt
            if raw_override is not None:
                cleaned_override = sanitize_prompt_fragment(
                    raw_override,
                    max_length=model_spec.max_prompt_length,
                    allow_empty=False,
                )
                if cleaned_override and len(cleaned_override) >= 3:
                    resolved_prompt = cleaned_override

            gen_req = ImageGenerationRequest(
                business_id=plan.business_id,
                website_id=plan.website_id,
                image_role=role,
                idempotency_key=self.website_idempotency_key(plan.website_id, role),
                model_id=plan.model_id,
                purpose=spec_item.purpose,
                section_id=spec_item.target_section_id,
                section_type=spec_item.target_section_type,
                prompt=resolved_prompt,
                negative_prompt=spec_item.negative_prompt,
                aspect_ratio=spec_item.aspect_ratio,
                quality=spec_item.quality,
                explicit_approval=True,
            )

            try:
                created_job = await self._image_generation_service.create_and_submit_job(gen_req)
                role_map[role] = created_job
            except AppException:
                # Distinguish pre-creation validation/rate-limit errors from post-creation provider failures
                refreshed = await self._repository.list_website_jobs(
                    plan.website_id,
                    business_id=plan.business_id,
                )
                refreshed_hero, refreshed_supp, _ = self._filter_role_jobs(refreshed)
                persisted = refreshed_hero if role == "hero" else refreshed_supp
                if persisted is None:
                    raise
                role_map[role] = persisted

        hero_assets = (
            await self._asset_service.list_assets_by_ids(
                role_map["hero"].result_asset_ids,
                business_id=plan.business_id,
            )
            if role_map["hero"] and role_map["hero"].result_asset_ids
            else []
        )
        supporting_assets = (
            await self._asset_service.list_assets_by_ids(
                role_map["supporting"].result_asset_ids,
                business_id=plan.business_id,
            )
            if role_map["supporting"] and role_map["supporting"].result_asset_ids
            else []
        )

        return await self._build_status_response(
            website_id=plan.website_id,
            business_id=plan.business_id,
            hero_job=role_map["hero"],
            supporting_job=role_map["supporting"],
            hero_assets=hero_assets,
            supporting_assets=supporting_assets,
            polling_deferred=False,
        )

    async def get_website_images_status(
        self,
        website_id: str,
        *,
        business_id: str,
    ) -> WebsiteImagesStatusResponse:
        """Poll website hero & supporting jobs with server cooldown protection."""
        business, website, _ = await self._load_verified_context(
            website_id,
            business_id=business_id,
        )
        existing_all = await self._repository.list_website_jobs(
            website.website_id,
            business_id=business.business_id,
        )
        hero_job, supporting_job, _ = self._filter_role_jobs(existing_all)

        results: dict[str, tuple[Optional[GenerationJobResponse], list[AssetResponse], bool, float]] = {}
        for role, job in (("hero", hero_job), ("supporting", supporting_job)):
            if job is None:
                results[role] = (None, [], False, float(self._settings.KIE_STATUS_POLL_COOLDOWN_SECONDS))
                continue

            if (
                job.status in TERMINAL_JOB_STATUSES
                or not self._settings.is_kie_generation_enabled
                or not job.provider_task_id
            ):
                assets = (
                    await self._asset_service.list_assets_by_ids(
                        job.result_asset_ids,
                        business_id=business.business_id,
                    )
                    if job.result_asset_ids
                    else []
                )
                results[role] = (job, assets, False, float(self._settings.KIE_STATUS_POLL_COOLDOWN_SECONDS))
                continue

            try:
                proc = await self._image_generation_service.process_job(
                    job.job_id,
                    business_id=business.business_id,
                    respect_poll_cooldown=True,
                )
                results[role] = (
                    proc.job,
                    proc.ingested_assets,
                    proc.polling_deferred,
                    proc.poll_cooldown_seconds or float(self._settings.KIE_STATUS_POLL_COOLDOWN_SECONDS),
                )
            except AppException:
                latest_job = await self._repository.get_job_by_id(
                    job.job_id,
                    business_id=business.business_id,
                )
                assets = (
                    await self._asset_service.list_assets_by_ids(
                        latest_job.result_asset_ids,
                        business_id=business.business_id,
                    )
                    if latest_job.result_asset_ids
                    else []
                )
                results[role] = (
                    latest_job,
                    assets,
                    True,
                    float(self._settings.KIE_STATUS_POLL_COOLDOWN_SECONDS),
                )

        hero_res = results["hero"]
        supp_res = results["supporting"]
        return await self._build_status_response(
            website_id=website.website_id,
            business_id=business.business_id,
            hero_job=hero_res[0],
            supporting_job=supp_res[0],
            hero_assets=hero_res[1],
            supporting_assets=supp_res[1],
            polling_deferred=(hero_res[2] or supp_res[2]),
            poll_cooldown_seconds=max(hero_res[3], supp_res[3]),
        )

    @staticmethod
    def _ordered_page_indices(pages: list[WebsitePage]) -> list[int]:
        home_indices = [idx for idx, p in enumerate(pages) if p.slug == "/"]
        other_indices = [idx for idx, p in enumerate(pages) if p.slug != "/"]
        return [*home_indices, *other_indices]

    @classmethod
    def _attach_hero_url(
        cls,
        pages: list[WebsitePage],
        hero_url: Optional[str],
    ) -> tuple[str, bool]:
        if not hero_url:
            return "not_ready", False
        for p_idx in cls._ordered_page_indices(pages):
            for section in pages[p_idx].sections:
                if section.type == SectionType.HERO:
                    existing = (section.content or {}).get("image_url")
                    if existing == hero_url:
                        return "already_applied", False
                    if isinstance(existing, str) and existing.strip():
                        return "skipped_existing_image", False
                    if section.content is None:
                        section.content = {}
                    section.content["image_url"] = hero_url
                    return "applied", True
        return "no_target_section", False

    @classmethod
    def _attach_supporting_url(
        cls,
        pages: list[WebsitePage],
        supporting_url: Optional[str],
    ) -> tuple[str, bool]:
        if not supporting_url:
            return "not_ready", False

        page_indices = cls._ordered_page_indices(pages)
        # Priority 1: first offerings grid section (services / products / menu) with >= 1 item
        for p_idx in page_indices:
            for section in pages[p_idx].sections:
                if section.type in {SectionType.SERVICES, SectionType.PRODUCTS, SectionType.MENU}:
                    items = (section.content or {}).get("items")
                    if isinstance(items, list) and len(items) > 0 and isinstance(items[0], dict):
                        existing = items[0].get("image_url")
                        if existing == supporting_url:
                            return "already_applied", False
                        if isinstance(existing, str) and existing.strip():
                            return "skipped_existing_image", False
                        items[0]["image_url"] = supporting_url
                        return "applied", True

        # Priority 2: fallback to about section image_url
        for p_idx in page_indices:
            for section in pages[p_idx].sections:
                if section.type == SectionType.ABOUT:
                    existing = (section.content or {}).get("image_url")
                    if existing == supporting_url:
                        return "already_applied", False
                    if isinstance(existing, str) and existing.strip():
                        return "skipped_existing_image", False
                    if section.content is None:
                        section.content = {}
                    section.content["image_url"] = supporting_url
                    return "applied", True

        return "retained_in_library", False

    async def apply_website_images(
        self,
        website_id: str,
        payload: ApplyWebsiteImagesRequest,
    ) -> ApplyWebsiteImagesResponse:
        """Attach completed website AI images to empty draft slots without overwriting manual uploads."""
        business, website, _ = await self._load_verified_context(
            website_id,
            business_id=payload.business_id,
        )
        if payload.expected_version is not None and website.version != payload.expected_version:
            raise AppException(
                message="Your website draft changed while images were preparing. Reload to attach images cleanly.",
                status_code=409,
                code="VERSION_CONFLICT",
            )

        existing_all = await self._repository.list_website_jobs(
            website.website_id,
            business_id=business.business_id,
        )
        hero_job, supporting_job, _ = self._filter_role_jobs(existing_all)

        hero_url: Optional[str] = None
        if (
            hero_job
            and hero_job.status == GenerationJobStatus.SUCCEEDED
            and hero_job.asset_urls
        ):
            hero_url = hero_job.asset_urls[0]

        supporting_url: Optional[str] = None
        if (
            supporting_job
            and supporting_job.status == GenerationJobStatus.SUCCEEDED
            and supporting_job.asset_urls
        ):
            supporting_url = supporting_job.asset_urls[0]

        updated_pages = [copy.deepcopy(page) for page in website.pages]
        hero_outcome, hero_changed = self._attach_hero_url(updated_pages, hero_url)
        supporting_outcome, supporting_changed = self._attach_supporting_url(updated_pages, supporting_url)

        applied_count = int(hero_changed) + int(supporting_changed)
        saved_website = website
        if applied_count > 0:
            design_summary = (
                website.generation_metadata.design_summary
                if website.generation_metadata
                else None
            )
            update_req = WebsiteUpdateRequest(
                website_name=website.website_name,
                website_description=website.website_description,
                pages=updated_pages,
                navigation=website.navigation,
                theme=website.theme,
                design_summary=design_summary,
                expected_version=payload.expected_version or website.version,
            )
            saved_website = await self._website_editor_service.update_website(
                website_id=website.website_id,
                payload=update_req,
            )

        if applied_count == 2:
            message = "Both custom images have been added to your website draft."
        elif applied_count == 1:
            message = "Ready website image has been added to your draft."
        elif hero_outcome == "already_applied" or supporting_outcome == "already_applied":
            message = "Your generated images are already attached to this website draft."
        elif hero_outcome == "skipped_existing_image" or supporting_outcome == "skipped_existing_image":
            message = "Existing manual photos on your draft were preserved. Generated images remain in your asset library."
        else:
            message = "No new image changes were applied to your draft."

        return ApplyWebsiteImagesResponse(
            website=saved_website,
            applied_count=applied_count,
            hero_outcome=hero_outcome,
            supporting_outcome=supporting_outcome,
            message=message,
        )
