"""Comprehensive mocked FastAPI tests for Track B2.5 AI image generation endpoints."""

import asyncio
from datetime import datetime, timedelta, timezone
from pathlib import Path
import tempfile
from typing import Any
import unittest
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

from fastapi.testclient import TestClient
import httpx

from app.api.v1.endpoints.asset_generation import get_image_generation_service
from app.core.dependencies import get_current_user
from app.core.config import Settings
from app.core.exceptions import AppException
from app.main import app
from app.schemas.business import (
    BusinessCategory,
    BusinessContact,
    BusinessGoal,
    BusinessLocation,
    BusinessResponse,
)
from app.schemas.image_generation import GenerationJobStatus
from app.schemas.website import (
    GenerationStatus,
    NavigationConfig,
    ThemeConfig,
    ThemePalette,
    ThemePreset,
    ThemeTypography,
    WebsiteGenerationMetadata,
    WebsiteResponse,
)
from app.services.asset_prompt_service import AssetPromptService
from app.services.asset_service import AssetService
from app.services.business_service import BusinessService
from app.services.gemini_service import GeminiService
from app.services.generation_job_repository import GenerationJobRepository
from app.services.image_generation_service import ImageGenerationService
from app.services.kie_client import KieClient
from app.services.safe_asset_downloader import SafeAssetDownloader
from app.services.storage_backend import LocalDiskAssetStorage
from tests.auth_test_utils import sample_test_user
from tests.test_b2_3_generation_infra import InMemoryJobCollection
from tests.test_b2_4_generation_pipeline import (
    VALID_PNG_BYTES,
    InMemoryAssetCollection,
    _public_dns,
    _sample_business,
    _test_settings,
)


def _sample_website(business_id: str, website_id: str = "web_owned_1") -> WebsiteResponse:
    now = datetime.now(timezone.utc)
    return WebsiteResponse(
        website_id=website_id,
        business_id=business_id,
        profile_id="prof_1",
        profile_version=1,
        profile_version_id="prof_1_v1",
        website_name="Verbena Artisan Bakery",
        website_description="Warm neighborhood sourdough bakery in Pune.",
        generation_status=GenerationStatus.GENERATED,
        version=1,
        is_latest=True,
        pages=[],
        theme=ThemeConfig(
            preset=ThemePreset.WARM_WELCOMING,
            preset_label="Warm & Welcoming",
            palette=ThemePalette(
                primary="#8B4513",
                secondary="#F5EFE6",
                accent="#C87D55",
                background="#FAF7F2",
                surface="#FFFFFF",
                text_primary="#2B1F17",
                text_secondary="#6A5A4E",
                text_on_primary="#FFFFFF",
                border="#E5DACB",
            ),
            typography=ThemeTypography(heading_font="Fraunces", body_font="Inter"),
        ),
        navigation=NavigationConfig(
            logo_text="Verbena Bakery",
            cta_label="Visit Us",
            cta_destination="/",
        ),
        generation_metadata=WebsiteGenerationMetadata(
            generation_method="deterministic_fallback",
            category=BusinessCategory.RESTAURANT_CAFE.value,
            theme_preset=ThemePreset.WARM_WELCOMING,
            page_count=1,
            section_count=1,
        ),
        created_at=now,
        updated_at=now,
    )


class TestGenerationRestAPIs(unittest.TestCase):
    """Covers /api/v1/assets/generation/* and /api/v1/assets/{asset_id}/metadata."""

    def setUp(self) -> None:
        app.dependency_overrides.clear()
        AssetService.set_storage(None)

    def tearDown(self) -> None:
        app.dependency_overrides.clear()
        AssetService.set_storage(None)

    def _build_harness(
        self,
        *,
        settings: Settings | None = None,
        kie_handler: Any = None,
        dl_handler: Any = None,
        storage: LocalDiskAssetStorage | None = None,
    ) -> dict[str, Any]:
        cfg = settings or _test_settings(
            KIE_STATUS_POLL_COOLDOWN_SECONDS=5.0,
            KIE_JOB_RATE_LIMIT_MAX_REQUESTS=3,
            KIE_JOB_RATE_LIMIT_WINDOW_SECONDS=60,
        )
        jobs = InMemoryJobCollection()
        assets = InMemoryAssetCollection()
        if storage is not None:
            AssetService.set_storage(storage)

        known_businesses: dict[str, BusinessResponse] = {
            "biz_bakery_1": _sample_business("biz_bakery_1"),
            "biz_other_2": _sample_business("biz_other_2"),
        }
        known_websites: dict[str, WebsiteResponse] = {
            "web_bakery_1": _sample_website("biz_bakery_1", "web_bakery_1"),
            "web_other_2": _sample_website("biz_other_2", "web_other_2"),
        }

        async def _get_business(business_id: str) -> BusinessResponse:
            biz = known_businesses.get(business_id.strip())
            if biz is None:
                raise AppException("Business record was not found.", status_code=404, code="BUSINESS_NOT_FOUND")
            return biz

        async def _get_website(website_id: str, **_kwargs: Any) -> WebsiteResponse:
            web = known_websites.get(website_id.strip())
            if web is None:
                raise AppException("Website draft was not found.", status_code=404, code="WEBSITE_NOT_FOUND")
            return web

        mock_biz = MagicMock()
        mock_biz.get_business_by_id = AsyncMock(side_effect=_get_business)
        mock_web = MagicMock()
        mock_web.get_website_by_id = AsyncMock(side_effect=_get_website)
        mock_prof = MagicMock()
        mock_prof.get_profile = AsyncMock(
            side_effect=AppException("Not found", status_code=404, code="PROFILE_NOT_FOUND")
        )
        mock_gemini = MagicMock(spec=GeminiService)
        mock_gemini.is_configured = False

        default_kie = lambda _req: httpx.Response(
            200, json={"code": 200, "msg": "ok", "data": {"taskId": f"task_api_{uuid4().hex[:8]}"}}
        )
        default_dl = lambda _req: httpx.Response(
            200, headers={"Content-Type": "image/png"}, content=VALID_PNG_BYTES
        )

        service = ImageGenerationService(
            settings=cfg,
            repository=GenerationJobRepository(collection=jobs),
            kie_client=KieClient(
                settings=cfg,
                transport=httpx.MockTransport(kie_handler or default_kie),
                base_backoff_seconds=0.0,
            ),
            prompt_service=AssetPromptService(gemini_service=mock_gemini),
            downloader=SafeAssetDownloader(
                settings=cfg,
                transport=httpx.MockTransport(dl_handler or default_dl),
                dns_resolver=_public_dns,
            ),
            business_service=mock_biz,
            website_service=mock_web,
            profile_service=mock_prof,
            asset_service=AssetService,
        )
        app.dependency_overrides[get_image_generation_service] = lambda: service
        app.dependency_overrides[get_current_user] = lambda: sample_test_user("usr_test_owner")
        return {
            "service": service,
            "jobs": jobs,
            "assets": assets,
            "settings": cfg,
        }

    def test_models_endpoint_curated_disabled_unknown_pricing_and_secret_safety(self) -> None:
        self._build_harness(
            settings=_test_settings(KIE_GENERATION_ENABLED=False, KIE_AI_API_KEY="top-secret-key-abc")
        )
        with TestClient(app) as client:
            res = client.get("/api/v1/assets/generation/models")
        self.assertEqual(res.status_code, 200, res.text)
        data = res.json()
        self.assertFalse(data["generation_enabled"])
        self.assertNotIn("top-secret-key-abc", res.text)
        self.assertNotIn("Authorization", res.text)

        by_id = {m["model_id"]: m for m in data["models"]}
        self.assertTrue(by_id["seedream/5-pro-text-to-image"]["enabled"])
        self.assertTrue(by_id["seedream/5-pro-text-to-image"]["pricing_available"])
        self.assertFalse(by_id["gpt-image-2"]["enabled"])
        self.assertFalse(by_id["flux-2/pro-image-to-image"]["pricing_available"])
        self.assertEqual(by_id["flux-2/pro-image-to-image"]["pricing_confidence"], "unknown")
        self.assertFalse(by_id["flux-2/pro-image-to-image"]["enabled"])

    def test_prompt_suggestion_ignores_fabricated_client_data_and_calls_zero_kie(self) -> None:
        kie_calls = 0

        def _kie(_req: httpx.Request) -> httpx.Response:
            nonlocal kie_calls
            kie_calls += 1
            return httpx.Response(200, json={"code": 200})

        self._build_harness(kie_handler=_kie)
        with TestClient(app) as client:
            # Valid request with extra fabricated fields -> extra ignored, server business used
            ok_res = client.post(
                "/api/v1/assets/generation/prompt-suggestion",
                json={
                    "business_id": "biz_bakery_1",
                    "website_id": "web_bakery_1",
                    "purpose": "hero",
                    "section_type": "hero",
                    "aspect_ratio": "16:9",
                    "custom_instructions": "Warm morning window light",
                    "profile": {
                        "awards": ["Best Bakery 2099"],
                        "offerings": ["Gold plated croissant $999"],
                    },
                },
            )
            self.assertEqual(ok_res.status_code, 200, ok_res.text)
            payload = ok_res.json()
            self.assertNotIn("Best Bakery 2099", payload["prompt"])
            self.assertNotIn("Gold plated", payload["prompt"])
            self.assertEqual(payload["source_engine"], "deterministic")
            self.assertIn("illustrative", payload["illustrative_disclaimer"].lower())
            self.assertEqual(kie_calls, 0)

            # Missing business rejected 404
            missing_res = client.post(
                "/api/v1/assets/generation/prompt-suggestion",
                json={"business_id": "biz_unknown", "purpose": "hero"},
            )
            self.assertEqual(missing_res.status_code, 404)
            self.assertEqual(missing_res.json()["error"]["code"], "BUSINESS_NOT_FOUND")
            self.assertEqual(kie_calls, 0)

    def test_estimate_endpoint_known_unknown_unsupported_and_invalid_options(self) -> None:
        kie_calls = 0

        def _kie(_req: httpx.Request) -> httpx.Response:
            nonlocal kie_calls
            kie_calls += 1
            return httpx.Response(200, json={"code": 200})

        self._build_harness(kie_handler=_kie)
        with TestClient(app) as client:
            ok_res = client.post(
                "/api/v1/assets/generation/estimate",
                json={
                    "model_id": "seedream/5-pro-text-to-image",
                    "mode": "text_to_image",
                    "aspect_ratio": "16:9",
                    "quality": "High",
                },
            )
            self.assertEqual(ok_res.status_code, 200, ok_res.text)
            body = ok_res.json()
            self.assertTrue(body["available"])
            self.assertTrue(body["is_estimate"])
            self.assertEqual(body["estimated_credits"], 14.0)
            self.assertEqual(body["estimated_usd"], 0.07)

            # Unknown pricing rejected
            unpriced = client.post(
                "/api/v1/assets/generation/estimate",
                json={"model_id": "flux-2/pro-image-to-image", "input_image_count": 1},
            )
            self.assertEqual(unpriced.status_code, 422)
            self.assertEqual(unpriced.json()["error"]["code"], "PRICING_UNAVAILABLE")

            # Unsupported model
            unknown = client.post(
                "/api/v1/assets/generation/estimate",
                json={"model_id": "nonexistent/model"},
            )
            self.assertEqual(unknown.status_code, 422)
            self.assertEqual(unknown.json()["error"]["code"], "UNKNOWN_GENERATION_MODEL")

            # Invalid options
            bad_opt = client.post(
                "/api/v1/assets/generation/estimate",
                json={
                    "model_id": "seedream/5-pro-text-to-image",
                    "aspect_ratio": "99:1",
                },
            )
            self.assertEqual(bad_opt.status_code, 422)
            self.assertEqual(bad_opt.json()["error"]["code"], "INVALID_GENERATION_PARAMETERS")
            self.assertEqual(kie_calls, 0)

    def test_create_job_validation_feature_gate_idempotency_deferral_and_rate_limit(self) -> None:
        kie_calls = 0

        def _kie(_req: httpx.Request) -> httpx.Response:
            nonlocal kie_calls
            kie_calls += 1
            return httpx.Response(
                200, json={"code": 200, "data": {"taskId": f"task_api_{kie_calls}"}}
            )

        # 1. Feature disabled -> 503
        self._build_harness(
            settings=_test_settings(KIE_GENERATION_ENABLED=False),
            kie_handler=_kie,
        )
        with TestClient(app) as client:
            dis_res = client.post(
                "/api/v1/assets/generation/jobs",
                json={
                    "business_id": "biz_bakery_1",
                    "idempotency_key": "idem-dis-1",
                    "model_id": "google/nano-banana",
                    "explicit_approval": True,
                },
            )
            self.assertEqual(dis_res.status_code, 503)
            self.assertEqual(dis_res.json()["error"]["code"], "KIE_GENERATION_DISABLED")
        self.assertEqual(kie_calls, 0)

        # 2. Missing KIE key -> 503
        self._build_harness(
            settings=_test_settings(KIE_GENERATION_ENABLED=True, KIE_AI_API_KEY=""),
            kie_handler=_kie,
        )
        with TestClient(app) as client:
            nokey_res = client.post(
                "/api/v1/assets/generation/jobs",
                json={
                    "business_id": "biz_bakery_1",
                    "idempotency_key": "idem-nokey-1",
                    "model_id": "google/nano-banana",
                    "explicit_approval": True,
                },
            )
            self.assertEqual(nokey_res.status_code, 503)
            self.assertEqual(nokey_res.json()["error"]["code"], "KIE_NOT_CONFIGURED")
        self.assertEqual(kie_calls, 0)

        # 3. Active harness for validation, ownership, deferral, idempotency, rate-limit
        harness = self._build_harness(kie_handler=_kie)
        assets = harness["assets"]
        assets.docs.append(
            {
                "asset_id": "ast_other_biz",
                "business_id": "biz_other_2",
                "filename": "x.png",
                "storage_filename": "ast_other_biz.png",
                "content_type": "image/png",
                "size_bytes": 68,
                "url": "/api/v1/assets/ast_other_biz",
                "created_at": datetime.now(timezone.utc),
            }
        )
        assets.docs.append(
            {
                "asset_id": "ast_owned_1",
                "business_id": "biz_bakery_1",
                "filename": "y.png",
                "storage_filename": "ast_owned_1.png",
                "content_type": "image/png",
                "size_bytes": 68,
                "url": "/api/v1/assets/ast_owned_1",
                "created_at": datetime.now(timezone.utc),
            }
        )

        with (
            patch.object(AssetService, "_get_collection", return_value=assets),
            TestClient(app) as client,
        ):
            # Missing explicit approval
            no_app = client.post(
                "/api/v1/assets/generation/jobs",
                json={
                    "business_id": "biz_bakery_1",
                    "idempotency_key": "idem-no-app",
                    "model_id": "google/nano-banana",
                    "explicit_approval": False,
                },
            )
            self.assertEqual(no_app.status_code, 422)
            self.assertEqual(no_app.json()["error"]["code"], "EXPLICIT_APPROVAL_REQUIRED")

            # Website owned by another business -> 403
            bad_web = client.post(
                "/api/v1/assets/generation/jobs",
                json={
                    "business_id": "biz_bakery_1",
                    "website_id": "web_other_2",
                    "idempotency_key": "idem-bad-web",
                    "model_id": "google/nano-banana",
                    "explicit_approval": True,
                },
            )
            self.assertEqual(bad_web.status_code, 403)
            self.assertEqual(bad_web.json()["error"]["code"], "WEBSITE_OWNERSHIP_MISMATCH")

            # Wrong business reference asset -> 404
            bad_ref = client.post(
                "/api/v1/assets/generation/jobs",
                json={
                    "business_id": "biz_bakery_1",
                    "idempotency_key": "idem-bad-ref",
                    "model_id": "seedream/5-pro-image-to-image",
                    "reference_asset_ids": ["ast_other_biz"],
                    "explicit_approval": True,
                },
            )
            self.assertEqual(bad_ref.status_code, 404)

            # Valid owned reference asset -> 501 IMAGE_TO_IMAGE_DEFERRED
            i2i = client.post(
                "/api/v1/assets/generation/jobs",
                json={
                    "business_id": "biz_bakery_1",
                    "idempotency_key": "idem-i2i-1",
                    "model_id": "seedream/5-pro-image-to-image",
                    "reference_asset_ids": ["ast_owned_1"],
                    "explicit_approval": True,
                },
            )
            self.assertEqual(i2i.status_code, 501)
            self.assertEqual(i2i.json()["error"]["code"], "IMAGE_TO_IMAGE_DEFERRED")

            # Valid submit #1 + duplicate idempotency key returns existing job
            valid_payload = {
                "business_id": "biz_bakery_1",
                "website_id": "web_bakery_1",
                "idempotency_key": "idem-valid-1",
                "model_id": "seedream/5-pro-text-to-image",
                "purpose": "hero",
                "aspect_ratio": "16:9",
                "quality": "Basic",
                "explicit_approval": True,
            }
            created = client.post("/api/v1/assets/generation/jobs", json=valid_payload)
            self.assertEqual(created.status_code, 201, created.text)
            job1 = created.json()
            self.assertEqual(job1["status"], "submitted")
            self.assertEqual(job1["asset_urls"], [])
            self.assertNotIn("kie-b24-secret-token", created.text)

            replay = client.post("/api/v1/assets/generation/jobs", json=valid_payload)
            self.assertEqual(replay.status_code, 201)
            self.assertEqual(replay.json()["job_id"], job1["job_id"])
            self.assertEqual(kie_calls, 1)

            # Submit #2 and #3 succeed; #4 hits rate limit 429 (max_requests=3)
            for idx in (2, 3):
                r = client.post(
                    "/api/v1/assets/generation/jobs",
                    json={**valid_payload, "idempotency_key": f"idem-valid-{idx}"},
                )
                self.assertEqual(r.status_code, 201, r.text)

            limited = client.post(
                "/api/v1/assets/generation/jobs",
                json={**valid_payload, "idempotency_key": "idem-valid-4"},
            )
            self.assertEqual(limited.status_code, 429)
            self.assertEqual(limited.json()["error"]["code"], "GENERATION_RATE_LIMITED")

    def test_status_cooldown_concurrency_terminal_guard_and_asset_metadata(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            storage = LocalDiskAssetStorage(Path(tmp_dir))
            poll_state = {"count": 0, "mode": "waiting"}

            def _kie(req: httpx.Request) -> httpx.Response:
                if req.url.path.endswith("/createTask"):
                    return httpx.Response(
                        200, json={"code": 200, "data": {"taskId": "task_poll_1"}}
                    )
                poll_state["count"] += 1
                mode = poll_state["mode"]
                if mode == "waiting":
                    return httpx.Response(
                        200, json={"code": 200, "data": {"taskId": "task_poll_1", "state": "waiting"}}
                    )
                if mode == "generating":
                    return httpx.Response(
                        200, json={"code": 200, "data": {"taskId": "task_poll_1", "state": "generating"}}
                    )
                if mode == "rate_limit":
                    return httpx.Response(429, headers={"Retry-After": "4"}, json={"code": 429})
                return httpx.Response(
                    200,
                    json={
                        "code": 200,
                        "data": {
                            "taskId": "task_poll_1",
                            "state": "success",
                            "resultJson": '{"resultUrls": ["https://cdn.kie.ai/out/img.png?sig=temp_secret"]}',
                        },
                    },
                )

            harness = self._build_harness(kie_handler=_kie, storage=storage)
            jobs = harness["jobs"]
            assets = harness["assets"]

            with (
                patch.object(AssetService, "_get_collection", return_value=assets),
                patch.object(
                    BusinessService,
                    "get_business_by_id",
                    side_effect=harness["service"]._business_service.get_business_by_id,
                ),
                TestClient(app) as client,
            ):
                created = client.post(
                    "/api/v1/assets/generation/jobs",
                    json={
                        "business_id": "biz_bakery_1",
                        "website_id": "web_bakery_1",
                        "idempotency_key": "idem-status-1",
                        "model_id": "google/nano-banana",
                        "explicit_approval": True,
                    },
                )
                self.assertEqual(created.status_code, 201)
                job_id = created.json()["job_id"]

                # Wrong business scope -> 404
                wrong_biz = client.get(
                    f"/api/v1/assets/generation/jobs/{job_id}?business_id=biz_other_2"
                )
                self.assertEqual(wrong_biz.status_code, 404)

                # Unknown job -> 404
                unknown_job = client.get(
                    "/api/v1/assets/generation/jobs/job_missing?business_id=biz_bakery_1"
                )
                self.assertEqual(unknown_job.status_code, 404)

                # Poll 1: hits KIE -> waiting
                s1 = client.get(f"/api/v1/assets/generation/jobs/{job_id}?business_id=biz_bakery_1")
                self.assertEqual(s1.status_code, 200)
                self.assertTrue(s1.json()["provider_polled"])
                self.assertEqual(s1.json()["job"]["status"], "waiting")
                self.assertEqual(poll_state["count"], 1)

                # Immediate Poll 2 inside 5s cooldown -> returns persisted state, ZERO KIE poll
                s2 = client.get(f"/api/v1/assets/generation/jobs/{job_id}?business_id=biz_bakery_1")
                self.assertEqual(s2.status_code, 200)
                self.assertFalse(s2.json()["provider_polled"])
                self.assertTrue(s2.json()["polling_deferred"])
                self.assertEqual(poll_state["count"], 1)

                # Age cooldown & test upstream 429 stays responsive (200 OK, polling_deferred=True)
                jobs.docs[0]["last_provider_poll_at"] = datetime.now(timezone.utc) - timedelta(seconds=10)
                poll_state["mode"] = "rate_limit"
                s_rl = client.get(f"/api/v1/assets/generation/jobs/{job_id}?business_id=biz_bakery_1")
                self.assertEqual(s_rl.status_code, 200)
                self.assertTrue(s_rl.json()["polling_deferred"])
                self.assertEqual(s_rl.json()["job"]["status"], "waiting")

                # Clear backoff & advance to generating then succeeded
                jobs.docs[0].pop("poll_not_before", None)
                jobs.docs[0]["last_provider_poll_at"] = datetime.now(timezone.utc) - timedelta(seconds=10)
                poll_state["mode"] = "generating"
                s3 = client.get(f"/api/v1/assets/generation/jobs/{job_id}?business_id=biz_bakery_1")
                self.assertEqual(s3.json()["job"]["status"], "generating")

                jobs.docs[0]["last_provider_poll_at"] = datetime.now(timezone.utc) - timedelta(seconds=10)
                poll_state["mode"] = "success"
                s4 = client.get(f"/api/v1/assets/generation/jobs/{job_id}?business_id=biz_bakery_1")
                self.assertEqual(s4.status_code, 200, s4.text)
                body4 = s4.json()
                self.assertEqual(body4["job"]["status"], "succeeded")
                self.assertTrue(body4["newly_ingested"])
                self.assertEqual(len(body4["job"]["asset_urls"]), 1)
                safe_asset_url = body4["job"]["asset_urls"][0]
                asset_id = body4["job"]["result_asset_ids"][0]
                self.assertTrue(safe_asset_url.startswith("/api/v1/assets/ast_"))
                self.assertNotIn("sig=temp_secret", s4.text)
                self.assertNotIn("cdn.kie.ai", s4.text)

                # Terminal state NEVER polls KIE even with aged last_provider_poll_at
                polls_before_terminal = poll_state["count"]
                jobs.docs[0]["last_provider_poll_at"] = datetime.now(timezone.utc) - timedelta(seconds=60)
                s5 = client.get(f"/api/v1/assets/generation/jobs/{job_id}?business_id=biz_bakery_1")
                self.assertEqual(s5.status_code, 200)
                self.assertFalse(s5.json()["provider_polled"])
                self.assertEqual(poll_state["count"], polls_before_terminal)

                # Dedicated asset metadata endpoint scoped to business_id & safe
                meta_res = client.get(f"/api/v1/assets/{asset_id}/metadata?business_id=biz_bakery_1")
                self.assertEqual(meta_res.status_code, 200, meta_res.text)
                meta_json = meta_res.json()
                self.assertEqual(meta_json["source"], "kie_ai")
                self.assertEqual(meta_json["generation_job_id"], job_id)
                self.assertNotIn("sig=temp_secret", meta_res.text)
                self.assertNotIn(str(tmp_dir), meta_res.text)

                wrong_meta = client.get(f"/api/v1/assets/{asset_id}/metadata?business_id=biz_other_2")
                self.assertEqual(wrong_meta.status_code, 404)

    def test_concurrent_status_polling_executes_single_provider_call(self) -> None:
        poll_count = 0

        def _kie(req: httpx.Request) -> httpx.Response:
            nonlocal poll_count
            if req.url.path.endswith("/createTask"):
                return httpx.Response(200, json={"code": 200, "data": {"taskId": "task_conc"}})
            poll_count += 1
            return httpx.Response(
                200, json={"code": 200, "data": {"taskId": "task_conc", "state": "waiting"}}
            )

        harness = self._build_harness(kie_handler=_kie)
        svc: ImageGenerationService = harness["service"]

        async def _run_concurrent() -> tuple[Any, Any]:
            job = await svc.create_and_submit_job(
                # minimal valid payload
                __import__("app.schemas.image_generation", fromlist=["ImageGenerationRequest"]).ImageGenerationRequest(
                    business_id="biz_bakery_1",
                    idempotency_key="idem-conc-1",
                    model_id="google/nano-banana",
                    explicit_approval=True,
                )
            )
            return await asyncio.gather(
                svc.get_job_status(job.job_id, business_id="biz_bakery_1"),
                svc.get_job_status(job.job_id, business_id="biz_bakery_1"),
            )

        r1, r2 = asyncio.run(_run_concurrent())
        self.assertEqual(poll_count, 1)
        self.assertNotEqual(r1.provider_polled, r2.provider_polled)

    def test_history_endpoint_pagination_filtering_and_scoping(self) -> None:
        harness = self._build_harness(
            settings=_test_settings(KIE_JOB_RATE_LIMIT_MAX_REQUESTS=50)
        )
        jobs = harness["jobs"]

        with TestClient(app) as client:
            # Empty history initially
            empty_res = client.get("/api/v1/assets/generation/jobs?business_id=biz_bakery_1")
            self.assertEqual(empty_res.status_code, 200)
            self.assertEqual(empty_res.json()["total"], 0)
            self.assertEqual(empty_res.json()["jobs"], [])
            self.assertFalse(empty_res.json()["has_more"])

            # Invalid pagination rejected 422
            self.assertEqual(
                client.get("/api/v1/assets/generation/jobs?business_id=biz_bakery_1&page=0").status_code,
                422,
            )
            self.assertEqual(
                client.get("/api/v1/assets/generation/jobs?business_id=biz_bakery_1&page_size=100").status_code,
                422,
            )

            # Seed 3 jobs for biz_bakery_1 and 1 for biz_other_2
            for idx in range(3):
                r = client.post(
                    "/api/v1/assets/generation/jobs",
                    json={
                        "business_id": "biz_bakery_1",
                        "idempotency_key": f"idem-hist-{idx}",
                        "model_id": "google/nano-banana",
                        "explicit_approval": True,
                    },
                )
                self.assertEqual(r.status_code, 201)
                jobs.docs[-1]["created_at"] = datetime(2026, 12, 17, 12, idx, tzinfo=timezone.utc)
            jobs.docs[0]["status"] = GenerationJobStatus.FAILED.value

            client.post(
                "/api/v1/assets/generation/jobs",
                json={
                    "business_id": "biz_other_2",
                    "idempotency_key": "idem-other-hist",
                    "model_id": "google/nano-banana",
                    "explicit_approval": True,
                },
            )

            page1 = client.get(
                "/api/v1/assets/generation/jobs?business_id=biz_bakery_1&page=1&page_size=2"
            )
            self.assertEqual(page1.status_code, 200)
            p1_json = page1.json()
            self.assertEqual(p1_json["total"], 3)
            self.assertEqual(len(p1_json["jobs"]), 2)
            self.assertTrue(p1_json["has_more"])

            page2 = client.get(
                "/api/v1/assets/generation/jobs?business_id=biz_bakery_1&page=2&page_size=2"
            )
            self.assertEqual(len(page2.json()["jobs"]), 1)
            self.assertFalse(page2.json()["has_more"])

            filtered = client.get(
                "/api/v1/assets/generation/jobs?business_id=biz_bakery_1&status=failed"
            )
            self.assertEqual(filtered.json()["total"], 1)

            other_hist = client.get("/api/v1/assets/generation/jobs?business_id=biz_other_2")
            self.assertEqual(other_hist.json()["total"], 1)


if __name__ == "__main__":
    unittest.main()
