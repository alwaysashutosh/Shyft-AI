"""Coordinates AI image prompt creation, KIE submission, polling, safe download, and asset ingestion."""

from datetime import datetime, timezone
import logging
from typing import Any, Optional

from app.core.config import Settings, get_settings
from app.core.exceptions import AppException
from app.schemas.asset import AssetResponse
from app.schemas.business import BusinessResponse
from app.schemas.business_profile import BusinessProfileResponse
from app.schemas.image_generation import (
    TERMINAL_JOB_STATUSES,
    AssetPromptResult,
    CostEstimateRequest,
    CostEstimateResponse,
    GenerationJobCreate,
    GenerationJobHistoryResponse,
    GenerationJobResponse,
    GenerationJobStatus,
    GenerationProcessResult,
    ImageGenerationRequest,
    KieModelCatalogResponse,
    PromptSuggestionInput,
)
from app.schemas.website import WebsiteResponse
from app.services.asset_prompt_service import AssetPromptService, sanitize_prompt_fragment
from app.services.asset_service import AssetService
from app.services.business_service import BusinessService
from app.services.generation_job_repository import GenerationJobRepository
from app.services.kie_client import KieClient
from app.services.kie_model_registry import KieModelRegistry
from app.services.profile_extractor import ProfileExtractorService
from app.services.safe_asset_downloader import SafeAssetDownloader
from app.services.website_persistence import WebsitePersistenceService

logger = logging.getLogger("shyft_studio.image_generation")


class ImageGenerationService:
    """Orchestrates validated business image generation jobs and safe ingestion."""

    def __init__(
        self,
        *,
        settings: Optional[Settings] = None,
        repository: Optional[GenerationJobRepository] = None,
        kie_client: Optional[KieClient] = None,
        prompt_service: Optional[AssetPromptService] = None,
        downloader: Optional[SafeAssetDownloader] = None,
        business_service: Any = BusinessService,
        website_service: Any = WebsitePersistenceService,
        profile_service: Optional[ProfileExtractorService] = None,
        asset_service: Any = AssetService,
        ingestion_lease_seconds: float = 60.0,
    ) -> None:
        self._settings = settings or get_settings()
        self._repository = repository or GenerationJobRepository()
        self._kie_client = kie_client or KieClient(settings=self._settings)
        self._prompt_service = prompt_service or AssetPromptService()
        self._downloader = downloader or SafeAssetDownloader(settings=self._settings)
        self._business_service = business_service
        self._website_service = website_service
        self._profile_service = profile_service or ProfileExtractorService()
        self._asset_service = asset_service
        self._ingestion_lease_seconds = max(0.0, ingestion_lease_seconds)

    def _require_feature_enabled(self) -> None:
        """Enforce global KIE feature gate and credential presence before paid work."""
        if not self._settings.KIE_GENERATION_ENABLED:
            raise AppException(
                message="AI image generation is currently disabled.",
                status_code=503,
                code="KIE_GENERATION_DISABLED",
            )
        if not self._settings.is_kie_configured:
            raise AppException(
                message="AI image generation provider is not configured.",
                status_code=503,
                code="KIE_NOT_CONFIGURED",
            )

    async def _load_business_context(
        self,
        business_id: str,
        website_id: Optional[str] = None,
    ) -> tuple[BusinessResponse, Optional[BusinessProfileResponse], Optional[WebsiteResponse]]:
        business = await self._business_service.get_business_by_id(business_id)

        website: Optional[WebsiteResponse] = None
        if website_id:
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

        return business, profile, website

    async def suggest_prompt(self, request: PromptSuggestionInput) -> AssetPromptResult:
        """Generate an editable, business-grounded visual prompt without calling KIE."""
        business, profile, website = await self._load_business_context(
            request.business_id,
            request.website_id,
        )
        return await self._prompt_service.generate_prompt(
            request,
            business=business,
            profile=profile,
            website=website,
        )

    def list_models(self) -> KieModelCatalogResponse:
        """Return safe curated model catalog metadata and feature gate flag."""
        return KieModelCatalogResponse(
            generation_enabled=self._settings.is_kie_generation_enabled,
            models=KieModelRegistry.list_models(include_disabled=True),
        )

    @staticmethod
    def estimate_cost(request: CostEstimateRequest) -> CostEstimateResponse:
        """Validate model options and return an indicative credit/cost estimate."""
        spec = KieModelRegistry.validate_model_for_generation(
            request.model_id,
            mode=request.mode,
            aspect_ratio=request.aspect_ratio,
            quality=request.quality,
            output_format=request.output_format,
            input_image_count=request.input_image_count,
        )
        estimate = KieModelRegistry.estimate_credits(
            spec.model_id,
            quality=request.quality,
            input_image_count=request.input_image_count,
        )
        return CostEstimateResponse(
            model_id=spec.model_id,
            available=True,
            supported_options={
                "modes": list(spec.supported_modes),
                "aspect_ratios": list(spec.supported_aspect_ratios),
                "qualities": list(spec.supported_qualities),
                "output_formats": list(spec.supported_output_formats),
                "min_input_images": spec.min_input_images,
                "max_input_images": spec.max_input_images,
            },
            estimated_credits=estimate.estimated_credits,
            estimated_usd=estimate.estimated_usd,
            pricing_confidence=estimate.pricing_confidence,
            is_estimate=True,
            pricing_disclaimer=estimate.pricing_disclaimer,
        )

    async def get_job_history(
        self,
        *,
        business_id: str,
        page: int = 1,
        page_size: int = 20,
        status: Optional[GenerationJobStatus] = None,
    ) -> GenerationJobHistoryResponse:
        """Validate business existence and return paginated job history."""
        business = await self._business_service.get_business_by_id(business_id)
        clamped_page = max(1, page)
        clamped_size = max(1, min(page_size, 50))
        offset = (clamped_page - 1) * clamped_size
        listed = await self._repository.list_business_jobs(
            business.business_id,
            limit=clamped_size,
            offset=offset,
            status=status,
        )
        return GenerationJobHistoryResponse(
            business_id=listed.business_id,
            jobs=listed.jobs,
            total=listed.total,
            page=clamped_page,
            page_size=clamped_size,
            has_more=listed.has_more,
        )

    async def get_job_status(
        self,
        job_id: str,
        *,
        business_id: str,
    ) -> GenerationProcessResult:
        """Retrieve business-scoped job status respecting polling cooldown and rate protection."""
        return await self.process_job(
            job_id,
            business_id=business_id,
            respect_poll_cooldown=True,
        )

    async def _validate_reference_assets(
        self,
        *,
        business_id: str,
        reference_asset_ids: list[str],
    ) -> None:
        """Verify all supplied reference asset IDs belong strictly to business_id."""
        for raw_id in reference_asset_ids:
            cleaned = (raw_id or "").strip()
            if not cleaned or "://" in cleaned or cleaned.startswith("/"):
                raise AppException(
                    message="Only verified Shyft Studio asset IDs are accepted as references.",
                    status_code=422,
                    code="INVALID_REFERENCE_ASSET",
                )
            await self._asset_service.get_business_asset(cleaned, business_id=business_id)

    async def create_and_submit_job(
        self,
        request: ImageGenerationRequest,
    ) -> GenerationJobResponse:
        """Validate, estimate, persist idempotently, and submit a KIE generation job."""
        self._require_feature_enabled()

        if not request.explicit_approval:
            raise AppException(
                message="Explicit user approval is required before submitting paid image generation.",
                status_code=422,
                code="EXPLICIT_APPROVAL_REQUIRED",
            )

        business, profile, website = await self._load_business_context(
            request.business_id,
            request.website_id,
        )

        ref_ids = [rid.strip() for rid in request.reference_asset_ids if rid and rid.strip()]
        mode = "image_to_image" if ref_ids else "text_to_image"

        spec = KieModelRegistry.validate_model_for_generation(
            request.model_id,
            mode=mode,
            aspect_ratio=request.aspect_ratio,
            quality=request.quality,
            output_format=request.output_format,
            input_image_count=len(ref_ids),
        )

        if ref_ids:
            await self._validate_reference_assets(
                business_id=business.business_id,
                reference_asset_ids=ref_ids,
            )

        if mode == "image_to_image" or "image_to_image" in spec.supported_modes:
            raise AppException(
                message=(
                    "Reference-image generation is temporarily deferred until secure provider "
                    "input asset staging is enabled."
                ),
                status_code=501,
                code="IMAGE_TO_IMAGE_DEFERRED",
            )

        estimate = KieModelRegistry.estimate_credits(
            spec.model_id,
            quality=request.quality,
            input_image_count=len(ref_ids),
        )

        existing = await self._repository.get_job_by_idempotency_key(
            business.business_id,
            request.idempotency_key,
        )
        if existing is not None:
            return existing

        if request.website_id and request.image_role is not None:
            website_jobs = await self._repository.list_website_jobs(
                request.website_id,
                business_id=business.business_id,
            )
            role_jobs = [j for j in website_jobs if j.image_role is not None]
            if any(j.image_role == request.image_role for j in role_jobs):
                raise AppException(
                    message=f"Website already has a '{request.image_role}' AI image job.",
                    status_code=409,
                    code="TWO_IMAGE_LIMIT_REACHED",
                )
            if len(role_jobs) >= 2:
                raise AppException(
                    message="Each website can have at most two AI-generated images (hero and supporting).",
                    status_code=409,
                    code="TWO_IMAGE_LIMIT_REACHED",
                )

        await self._repository.enforce_business_rate_limit(
            business.business_id,
            max_requests=self._settings.KIE_JOB_RATE_LIMIT_MAX_REQUESTS,
            window_seconds=self._settings.KIE_JOB_RATE_LIMIT_WINDOW_SECONDS,
        )

        resolved_ratio = request.aspect_ratio or spec.default_aspect_ratio or "16:9"
        resolved_negative = sanitize_prompt_fragment(request.negative_prompt, max_length=400)

        if request.prompt is not None:
            resolved_prompt = sanitize_prompt_fragment(
                request.prompt,
                max_length=spec.max_prompt_length,
                allow_empty=False,
            )
            if not resolved_prompt or len(resolved_prompt) < 3:
                raise AppException(
                    message="Image prompt must contain at least 3 valid characters.",
                    status_code=422,
                    code="INVALID_GENERATION_PARAMETERS",
                )
        else:
            prompt_result = await self._prompt_service.generate_prompt(
                PromptSuggestionInput(
                    business_id=business.business_id,
                    website_id=request.website_id,
                    purpose=request.purpose,
                    section_id=request.section_id,
                    section_type=request.section_type,
                    aspect_ratio=resolved_ratio,
                    custom_instructions=request.custom_instructions,
                    negative_prompt=resolved_negative,
                    has_reference_images=bool(ref_ids),
                ),
                business=business,
                profile=profile,
                website=website,
            )
            resolved_prompt = prompt_result.prompt[: spec.max_prompt_length]
            resolved_negative = resolved_negative or prompt_result.negative_prompt

        job_create = GenerationJobCreate(
            business_id=business.business_id,
            website_id=request.website_id,
            image_role=request.image_role,
            idempotency_key=request.idempotency_key,
            provider="kie_ai",
            model_id=spec.model_id,
            prompt=resolved_prompt,
            negative_prompt=resolved_negative,
            aspect_ratio=resolved_ratio,
            status=GenerationJobStatus.QUEUED,
            estimated_credits=estimate.estimated_credits,
            metadata={
                "purpose": request.purpose.value,
                "section_id": request.section_id,
                "section_type": request.section_type,
                "quality": estimate.quality,
                "output_format": request.output_format or spec.default_output_format,
                "is_estimate": True,
                "explicit_approval": True,
            },
        )

        job = await self._repository.create_job(job_create, return_existing_on_conflict=True)
        if job.status != GenerationJobStatus.QUEUED or job.provider_task_id is not None:
            return job

        try:
            task_res = await self._kie_client.create_task(
                model_id=spec.model_id,
                prompt=resolved_prompt,
                aspect_ratio=resolved_ratio,
                quality=request.quality,
                output_format=request.output_format,
                negative_prompt=resolved_negative,
            )
        except AppException as exc:
            await self._repository.update_job_state(
                job.job_id,
                business_id=job.business_id,
                new_status=GenerationJobStatus.FAILED,
                expected_status=GenerationJobStatus.QUEUED,
                error_code=exc.code,
                error_message=exc.message,
            )
            raise

        return await self._repository.update_job_state(
            job.job_id,
            business_id=job.business_id,
            new_status=GenerationJobStatus.SUBMITTED,
            expected_status=GenerationJobStatus.QUEUED,
            provider_task_id=task_res.provider_task_id,
        )

    async def process_job(
        self,
        job_id: str,
        *,
        business_id: str,
        respect_poll_cooldown: bool = False,
    ) -> GenerationProcessResult:
        """Check provider status for a job and safely download/ingest completed images."""
        job = await self._repository.get_job_by_id(job_id, business_id=business_id)

        if job.status in TERMINAL_JOB_STATUSES:
            existing_assets = await self._asset_service.list_assets_by_ids(
                job.result_asset_ids,
                business_id=business_id,
            )
            return GenerationProcessResult(
                job=job,
                ingested_assets=existing_assets,
                newly_ingested=False,
                provider_polled=False,
                polling_deferred=False,
            )

        if not job.provider_task_id:
            raise AppException(
                message="Generation job does not have a provider task identifier.",
                status_code=409,
                code="MISSING_PROVIDER_TASK_ID",
            )

        if job.expires_at is not None:
            now = datetime.now(timezone.utc)
            expires_aware = (
                job.expires_at.replace(tzinfo=timezone.utc)
                if job.expires_at.tzinfo is None
                else job.expires_at
            )
            if now > expires_aware:
                expired_job = await self._repository.update_job_state(
                    job.job_id,
                    business_id=job.business_id,
                    new_status=GenerationJobStatus.EXPIRED,
                    error_code="JOB_EXPIRED",
                    error_message="Generation job expired before completion.",
                )
                return GenerationProcessResult(job=expired_job, ingested_assets=[], newly_ingested=False)

        self._require_feature_enabled()

        cooldown = self._settings.KIE_STATUS_POLL_COOLDOWN_SECONDS
        if respect_poll_cooldown:
            should_poll, job = await self._repository.acquire_provider_poll_slot(
                job.job_id,
                business_id=job.business_id,
                cooldown_seconds=cooldown,
                ingestion_lease_seconds=self._ingestion_lease_seconds,
            )
            if not should_poll:
                existing_assets = await self._asset_service.list_assets_by_ids(
                    job.result_asset_ids,
                    business_id=job.business_id,
                )
                return GenerationProcessResult(
                    job=job,
                    ingested_assets=existing_assets,
                    newly_ingested=False,
                    provider_polled=False,
                    polling_deferred=True,
                    poll_cooldown_seconds=cooldown,
                )

        try:
            status_res = await self._kie_client.get_task_status(job.provider_task_id)
        except AppException as exc:
            if respect_poll_cooldown and exc.code == "KIE_RATE_LIMITED":
                raw_retry = (exc.details or {}).get("retry_after_seconds")
                try:
                    backoff = float(raw_retry) if raw_retry else max(cooldown, 5.0)
                except (TypeError, ValueError):
                    backoff = max(cooldown, 5.0)
                deferred_job = await self._repository.extend_provider_poll_backoff(
                    job.job_id,
                    business_id=job.business_id,
                    backoff_seconds=backoff,
                )
                return GenerationProcessResult(
                    job=deferred_job,
                    ingested_assets=[],
                    newly_ingested=False,
                    provider_polled=True,
                    polling_deferred=True,
                    poll_cooldown_seconds=backoff,
                )
            raise

        if status_res.normalized_status in {
            GenerationJobStatus.WAITING,
            GenerationJobStatus.GENERATING,
        }:
            if job.status != status_res.normalized_status:
                job = await self._repository.update_job_state(
                    job.job_id,
                    business_id=job.business_id,
                    new_status=status_res.normalized_status,
                )
            return GenerationProcessResult(
                job=job,
                ingested_assets=[],
                newly_ingested=False,
                provider_polled=True,
                polling_deferred=False,
                poll_cooldown_seconds=cooldown if respect_poll_cooldown else 0.0,
            )

        if status_res.normalized_status == GenerationJobStatus.FAILED:
            failed_job = await self._repository.update_job_state(
                job.job_id,
                business_id=job.business_id,
                new_status=GenerationJobStatus.FAILED,
                error_code=status_res.provider_error_code or "PROVIDER_TASK_FAILED",
                error_message=status_res.provider_error_message or "Image generation failed on provider.",
            )
            return GenerationProcessResult(
                job=failed_job,
                ingested_assets=[],
                newly_ingested=False,
                provider_polled=True,
            )

        if status_res.normalized_status == GenerationJobStatus.EXPIRED:
            expired_job = await self._repository.update_job_state(
                job.job_id,
                business_id=job.business_id,
                new_status=GenerationJobStatus.EXPIRED,
                error_code="PROVIDER_TASK_EXPIRED",
                error_message="Image generation task expired on provider.",
            )
            return GenerationProcessResult(
                job=expired_job,
                ingested_assets=[],
                newly_ingested=False,
                provider_polled=True,
            )

        # Provider succeeded — validate URLs exist before entering INGESTING
        if not status_res.result_urls:
            await self._repository.update_job_state(
                job.job_id,
                business_id=job.business_id,
                new_status=GenerationJobStatus.FAILED,
                error_code="KIE_RESULT_MISSING",
                error_message="Image generation finished without downloadable output URLs.",
            )
            raise AppException(
                message="Provider finished generation without returning image outputs.",
                status_code=502,
                code="KIE_RESULT_MISSING",
            )

        job = await self._repository.acquire_ingestion_lease(
            job.job_id,
            business_id=job.business_id,
            lease_seconds=self._ingestion_lease_seconds,
        )

        # Reconcile assets from BOTH result_asset_ids AND media_assets.generation_job_id
        # so crashes between asset persistence and job update never duplicate downloads.
        existing_by_ids = await self._asset_service.list_assets_by_ids(
            job.result_asset_ids,
            business_id=job.business_id,
        )
        existing_for_job = await self._asset_service.list_assets_for_job(
            job.job_id,
            business_id=job.business_id,
        )
        seen_asset_ids: set[str] = set()
        existing_assets: list[AssetResponse] = []
        for candidate in [*existing_by_ids, *existing_for_job]:
            if candidate.asset_id not in seen_asset_ids:
                seen_asset_ids.add(candidate.asset_id)
                existing_assets.append(candidate)
        if existing_assets and len(existing_assets) >= len(status_res.result_urls):
            completed_job = await self._repository.update_job_state(
                job.job_id,
                business_id=job.business_id,
                new_status=GenerationJobStatus.SUCCEEDED,
                expected_status=GenerationJobStatus.INGESTING,
                result_asset_ids=[a.asset_id for a in existing_assets],
            )
            return GenerationProcessResult(
                job=completed_job,
                ingested_assets=existing_assets,
                newly_ingested=False,
                provider_polled=True,
            )

        created_this_run: list[AssetResponse] = []
        all_assets: list[AssetResponse] = list(existing_assets)
        start_index = len(existing_assets)

        try:
            for result_url in status_res.result_urls[start_index:]:
                downloaded = await self._downloader.download_image(result_url)
                ingested = await self._asset_service.ingest_generated_image(
                    raw_bytes=downloaded.data,
                    business_id=job.business_id,
                    website_id=job.website_id,
                    generation_job_id=job.job_id,
                    model_id=job.model_id,
                    aspect_ratio=job.aspect_ratio,
                    prompt_summary=job.prompt[:180],
                    max_bytes=self._settings.KIE_MAX_DOWNLOAD_BYTES,
                )
                created_this_run.append(ingested)
                all_assets.append(ingested)

            final_job = await self._repository.update_job_state(
                job.job_id,
                business_id=job.business_id,
                new_status=GenerationJobStatus.SUCCEEDED,
                expected_status=GenerationJobStatus.INGESTING,
                result_asset_ids=[a.asset_id for a in all_assets],
            )
        except Exception as exc:
            for created in created_this_run:
                await self._asset_service._rollback_ingested_asset(
                    created.asset_id,
                    business_id=job.business_id,
                    storage_key=created.storage_key,
                )
            err_code = exc.code if isinstance(exc, AppException) else "ASSET_INGESTION_FAILED"
            err_msg = exc.message if isinstance(exc, AppException) else "Failed saving generated image asset."
            try:
                await self._repository.update_job_state(
                    job.job_id,
                    business_id=job.business_id,
                    new_status=GenerationJobStatus.FAILED,
                    expected_status=GenerationJobStatus.INGESTING,
                    error_code=err_code,
                    error_message=err_msg,
                )
            except Exception as update_exc:
                logger.warning(
                    "Unable to persist FAILED state after ingestion rollback (%s).",
                    update_exc.__class__.__name__,
                )
            if isinstance(exc, AppException):
                raise
            raise AppException(
                message="Failed ingesting generated image asset.",
                status_code=500,
                code="ASSET_INGESTION_FAILED",
            ) from exc

        return GenerationProcessResult(
            job=final_job,
            ingested_assets=all_assets,
            newly_ingested=bool(created_this_run),
            provider_polled=True,
        )
