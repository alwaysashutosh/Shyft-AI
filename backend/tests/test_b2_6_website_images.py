"""Comprehensive mocked tests for Track B2.6 two-image website generation & draft attachment."""

import copy
from datetime import datetime, timezone
from pathlib import Path
import tempfile
from typing import Any
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from fastapi.testclient import TestClient
import httpx

from app.api.v1.endpoints.asset_generation import (
    get_image_generation_service,
    get_website_image_orchestrator,
)
from app.core.dependencies import get_current_user
from app.core.config import Settings
from app.core.exceptions import AppException
from app.main import app
from app.schemas.business import (
    BusinessCategory,
    BusinessResponse,
)
from app.schemas.image_generation import (
    GenerationJobCreate,
    GenerationJobStatus,
)
from app.schemas.website import (
    GenerationStatus,
    NavigationConfig,
    SectionLayoutConfig,
    SectionType,
    ThemeConfig,
    ThemePalette,
    ThemePreset,
    ThemeTypography,
    WebsiteGenerationMetadata,
    WebsitePage,
    WebsiteResponse,
    WebsiteSection,
    WebsiteUpdateRequest,
    PageType,
)
from app.services.asset_prompt_service import AssetPromptService
from app.services.asset_service import AssetService
from app.services.gemini_service import GeminiService
from app.services.generation_job_repository import GenerationJobRepository
from app.services.image_generation_service import ImageGenerationService
from app.services.kie_client import KieClient
from app.services.safe_asset_downloader import SafeAssetDownloader
from app.services.storage_backend import LocalDiskAssetStorage
from app.services.website_editor_service import WebsiteEditorService
from app.services.website_image_orchestrator import WebsiteImageOrchestrator
from tests.auth_test_utils import sample_test_user
from tests.test_b2_3_generation_infra import InMemoryJobCollection
from tests.test_b2_4_generation_pipeline import (
    VALID_PNG_BYTES,
    InMemoryAssetCollection,
    _public_dns,
    _sample_business,
    _test_settings,
)


def _sample_website_with_sections(
    business_id: str,
    website_id: str = "web_b26_1",
    *,
    include_services: bool = True,
    include_about: bool = True,
    hero_image_url: str | None = None,
    service_image_url: str | None = None,
    about_image_url: str | None = None,
) -> WebsiteResponse:
    now = datetime.now(timezone.utc)
    sections: list[WebsiteSection] = [
        WebsiteSection(
            section_id="sec_hero",
            type=SectionType.HERO,
            title="Fresh Sourdough & Artisan Pastry",
            subtitle="Baked daily in Pune",
            content={
                "headline": "Fresh Sourdough & Artisan Pastry",
                "subheadline": "Baked daily in Pune",
                "primary_cta_label": "Visit Us",
                "primary_cta_target": "/contact",
                **({"image_url": hero_image_url} if hero_image_url else {}),
            },
            layout=SectionLayoutConfig(variant="split"),
            ordering=0,
        )
    ]
    if include_services:
        sections.append(
            WebsiteSection(
                section_id="sec_services",
                type=SectionType.SERVICES,
                title="Our Specialties",
                content={
                    "items": [
                        {
                            "name": "Country Sourdough",
                            "description": "Long-fermented crust and open crumb.",
                            "category": "Bread",
                            **({"image_url": service_image_url} if service_image_url else {}),
                        }
                    ]
                },
                layout=SectionLayoutConfig(variant="grid"),
                ordering=1,
            )
        )
    if include_about:
        sections.append(
            WebsiteSection(
                section_id="sec_about",
                type=SectionType.ABOUT,
                title="Our Story",
                content={
                    "heading": "Our Story",
                    "body": "Neighborhood bakery crafting slow-fermented loaves.",
                    "city": "Pune",
                    "country": "India",
                    **({"image_url": about_image_url} if about_image_url else {}),
                },
                layout=SectionLayoutConfig(variant="split"),
                ordering=2,
            )
        )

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
        pages=[
            WebsitePage(
                page_id="page_home",
                title="Home",
                slug="/",
                page_type=PageType.HOME,
                navigation_label="Home",
                seo_title="Verbena Artisan Bakery",
                seo_description="Fresh sourdough in Pune.",
                sections=sections,
            )
        ],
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
            section_count=len(sections),
        ),
        created_at=now,
        updated_at=now,
    )


class TestWebsiteTwoImageGeneration(unittest.TestCase):
    """Covers Track B2.6 end-to-end backend rules without live KIE calls."""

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
        website: WebsiteResponse | None = None,
    ) -> dict[str, Any]:
        cfg = settings or _test_settings(
            KIE_STATUS_POLL_COOLDOWN_SECONDS=5.0,
            KIE_JOB_RATE_LIMIT_MAX_REQUESTS=10,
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
        primary_site = website or _sample_website_with_sections("biz_bakery_1", "web_b26_1")
        known_websites: dict[str, WebsiteResponse] = {
            primary_site.website_id: primary_site,
            "web_other_2": _sample_website_with_sections("biz_other_2", "web_other_2"),
        }

        async def _get_business(business_id: str) -> BusinessResponse:
            biz = known_businesses.get(business_id.strip())
            if biz is None:
                raise AppException("Business not found.", status_code=404, code="BUSINESS_NOT_FOUND")
            return biz

        async def _get_website(website_id: str, **_kwargs: Any) -> WebsiteResponse:
            web = known_websites.get(website_id.strip())
            if web is None:
                raise AppException("Website not found.", status_code=404, code="WEBSITE_NOT_FOUND")
            return copy.deepcopy(web)

        async def _update_website(*, website_id: str, payload: WebsiteUpdateRequest) -> WebsiteResponse:
            current = known_websites.get(website_id)
            if current is None:
                raise AppException("Website not found.", status_code=404, code="WEBSITE_NOT_FOUND")
            if payload.expected_version is not None and current.version != payload.expected_version:
                raise AppException("Version conflict.", status_code=409, code="VERSION_CONFLICT")
            cleaned_pages = WebsiteEditorService._validate_and_clean_pages(payload.pages)
            updated = current.model_copy(deep=True)
            updated.pages = cleaned_pages
            updated.version = current.version + 1
            updated.updated_at = datetime.now(timezone.utc)
            known_websites[website_id] = updated
            return copy.deepcopy(updated)

        mock_biz = MagicMock()
        mock_biz.get_business_by_id = AsyncMock(side_effect=_get_business)
        mock_web = MagicMock()
        mock_web.get_website_by_id = AsyncMock(side_effect=_get_website)
        mock_editor = MagicMock()
        mock_editor.update_website = AsyncMock(side_effect=_update_website)
        mock_prof = MagicMock()
        mock_prof.get_profile = AsyncMock(
            side_effect=AppException("Not found", status_code=404, code="PROFILE_NOT_FOUND")
        )
        mock_gemini = MagicMock(spec=GeminiService)
        mock_gemini.is_configured = False

        task_seq = {"n": 0}

        def _default_kie(req: httpx.Request) -> httpx.Response:
            if req.url.path.endswith("/createTask"):
                task_seq["n"] += 1
                return httpx.Response(
                    200,
                    json={"code": 200, "msg": "ok", "data": {"taskId": f"task_web_{task_seq['n']}"}},
                )
            return httpx.Response(
                200,
                json={"code": 200, "data": {"taskId": "task_web_1", "state": "waiting"}},
            )

        def _default_dl(_req: httpx.Request) -> httpx.Response:
            return httpx.Response(
                200, headers={"Content-Type": "image/png"}, content=VALID_PNG_BYTES
            )

        repo = GenerationJobRepository(collection=jobs)
        prompt_service = AssetPromptService(gemini_service=mock_gemini)
        gen_service = ImageGenerationService(
            settings=cfg,
            repository=repo,
            kie_client=KieClient(
                settings=cfg,
                transport=httpx.MockTransport(kie_handler or _default_kie),
                base_backoff_seconds=0.0,
            ),
            prompt_service=prompt_service,
            downloader=SafeAssetDownloader(
                settings=cfg,
                transport=httpx.MockTransport(dl_handler or _default_dl),
                dns_resolver=_public_dns,
            ),
            business_service=mock_biz,
            website_service=mock_web,
            profile_service=mock_prof,
            asset_service=AssetService,
        )
        orchestrator = WebsiteImageOrchestrator(
            settings=cfg,
            repository=repo,
            image_generation_service=gen_service,
            prompt_service=prompt_service,
            business_service=mock_biz,
            website_service=mock_web,
            profile_service=mock_prof,
            asset_service=AssetService,
            website_editor_service=mock_editor,
        )
        app.dependency_overrides[get_image_generation_service] = lambda: gen_service
        app.dependency_overrides[get_website_image_orchestrator] = lambda: orchestrator
        app.dependency_overrides[get_current_user] = lambda: sample_test_user("usr_test_owner")
        return {
            "orchestrator": orchestrator,
            "gen_service": gen_service,
            "repo": repo,
            "jobs": jobs,
            "assets": assets,
            "websites": known_websites,
        }

    def test_prepare_returns_two_grounded_specs_and_fallbacks(self) -> None:
        self._build_harness()
        with TestClient(app) as client:
            resp = client.post(
                "/api/v1/assets/generation/website/web_b26_1/prepare",
                json={"business_id": "biz_bakery_1"},
            )
        self.assertEqual(resp.status_code, 200, resp.text)
        data = resp.json()
        self.assertEqual(data["max_website_images"], 2)
        self.assertTrue(data["generation_available"])
        self.assertEqual(len(data["specs"]), 2)
        self.assertEqual([s["image_role"] for s in data["specs"]], ["hero", "supporting"])
        self.assertEqual(data["specs"][0]["target_slot"], "content.image_url")
        self.assertEqual(data["specs"][0]["aspect_ratio"], "16:9")
        self.assertEqual(data["specs"][1]["target_slot"], "content.items[0].image_url")
        self.assertEqual(data["specs"][1]["aspect_ratio"], "4:3")
        self.assertEqual(data["total_estimated_credits"], 14.0)
        self.assertIn("estimate", data["pricing_disclaimer"].lower())
        # Grounded prompt must not include fake contact info or private secrets
        self.assertNotIn("kie-b24-secret-token", resp.text)
        self.assertNotIn("@", data["specs"][0]["prompt"])

        # Fallback when services is absent -> targets about; when both absent -> library_only
        about_only_site = _sample_website_with_sections(
            "biz_bakery_1", "web_about", include_services=False, include_about=True
        )
        self._build_harness(website=about_only_site)
        with TestClient(app) as client:
            r2 = client.post(
                "/api/v1/assets/generation/website/web_about/prepare",
                json={"business_id": "biz_bakery_1"},
            )
        self.assertEqual(r2.json()["specs"][1]["target_section_type"], "about")
        self.assertEqual(r2.json()["specs"][1]["target_slot"], "content.image_url")

        minimal_site = _sample_website_with_sections(
            "biz_bakery_1", "web_minimal", include_services=False, include_about=False
        )
        self._build_harness(website=minimal_site)
        with TestClient(app) as client:
            r3 = client.post(
                "/api/v1/assets/generation/website/web_minimal/prepare",
                json={"business_id": "biz_bakery_1"},
            )
        self.assertEqual(r3.json()["specs"][1]["target_slot"], "library_only")

    def test_disabled_generation_and_explicit_approval_and_pricing_guards(self) -> None:
        kie_calls = 0

        def _counting_kie(_req: httpx.Request) -> httpx.Response:
            nonlocal kie_calls
            kie_calls += 1
            return httpx.Response(200, json={"code": 200, "data": {"taskId": "task_1"}})

        # Disabled feature flag -> safe plan + 503 on submit + zero KIE calls
        self._build_harness(
            settings=_test_settings(KIE_GENERATION_ENABLED=False, KIE_AI_API_KEY="secret-val"),
            kie_handler=_counting_kie,
        )
        with TestClient(app) as client:
            plan = client.post(
                "/api/v1/assets/generation/website/web_b26_1/prepare",
                json={"business_id": "biz_bakery_1"},
            )
            self.assertEqual(plan.status_code, 200)
            self.assertFalse(plan.json()["generation_available"])
            self.assertIn("disabled", plan.json()["unavailable_reason"].lower())

            st = client.get(
                "/api/v1/assets/generation/website/web_b26_1/status",
                params={"business_id": "biz_bakery_1"},
            )
            self.assertEqual(st.status_code, 200)
            self.assertEqual(st.json()["overall_status"], "unavailable")

            denied = client.post(
                "/api/v1/assets/generation/website/web_b26_1/submit",
                json={"business_id": "biz_bakery_1", "explicit_approval": True},
            )
            self.assertEqual(denied.status_code, 503)
            self.assertEqual(denied.json()["error"]["code"], "KIE_GENERATION_DISABLED")
        self.assertEqual(kie_calls, 0)

        # Enabled flag, unapproved submit -> 422 EXPLICIT_APPROVAL_REQUIRED
        self._build_harness(kie_handler=_counting_kie)
        with TestClient(app) as client:
            unapproved = client.post(
                "/api/v1/assets/generation/website/web_b26_1/submit",
                json={"business_id": "biz_bakery_1", "explicit_approval": False},
            )
            self.assertEqual(unapproved.status_code, 422)
            self.assertEqual(unapproved.json()["error"]["code"], "EXPLICIT_APPROVAL_REQUIRED")

            # Reject image-to-image & unpriced model
            bad_model = client.post(
                "/api/v1/assets/generation/website/web_b26_1/submit",
                json={
                    "business_id": "biz_bakery_1",
                    "preferred_model_id": "flux-2/pro-image-to-image",
                    "explicit_approval": True,
                },
            )
            self.assertEqual(bad_model.status_code, 422)
        self.assertEqual(kie_calls, 0)

    def test_strict_two_image_limit_idempotent_retry_and_repo_constraint(self) -> None:
        create_calls = 0

        def _kie(req: httpx.Request) -> httpx.Response:
            nonlocal create_calls
            if req.url.path.endswith("/createTask"):
                create_calls += 1
                return httpx.Response(
                    200, json={"code": 200, "data": {"taskId": f"task_strict_{create_calls}"}}
                )
            return httpx.Response(200, json={"code": 200, "data": {"state": "waiting"}})

        harness = self._build_harness(kie_handler=_kie)
        with TestClient(app) as client:
            first = client.post(
                "/api/v1/assets/generation/website/web_b26_1/submit",
                json={"business_id": "biz_bakery_1", "explicit_approval": True},
            )
            self.assertEqual(first.status_code, 201, first.text)
            body = first.json()
            self.assertEqual(body["overall_status"], "generating")
            self.assertEqual(body["hero_job"]["image_role"], "hero")
            self.assertEqual(body["supporting_job"]["image_role"], "supporting")
            self.assertEqual(create_calls, 2)

            # Repeat submit reuses existing 2 jobs — zero extra paid tasks!
            second = client.post(
                "/api/v1/assets/generation/website/web_b26_1/submit",
                json={"business_id": "biz_bakery_1", "explicit_approval": True},
            )
            self.assertEqual(second.status_code, 201)
            self.assertEqual(second.json()["hero_job"]["job_id"], body["hero_job"]["job_id"])
            self.assertEqual(
                second.json()["supporting_job"]["job_id"], body["supporting_job"]["job_id"]
            )
            self.assertEqual(create_calls, 2)

            # Direct /assets/generation/jobs call trying to create another role-tagged image on same website -> 409
            extra = client.post(
                "/api/v1/assets/generation/jobs",
                json={
                    "business_id": "biz_bakery_1",
                    "website_id": "web_b26_1",
                    "image_role": "hero",
                    "idempotency_key": "sneaky-extra-hero-1",
                    "model_id": "google/nano-banana",
                    "purpose": "hero",
                    "aspect_ratio": "16:9",
                    "explicit_approval": True,
                },
            )
            self.assertEqual(extra.status_code, 409)
            self.assertEqual(extra.json()["error"]["code"], "TWO_IMAGE_LIMIT_REACHED")
            self.assertEqual(create_calls, 2)

        # Repository partial unique index blocks duplicate (website_id, image_role) even with distinct idempotency_key
        import asyncio

        async def _assert_repo_limit() -> None:
            with self.assertRaises(AppException) as dup_role:
                await harness["repo"].create_job(
                    GenerationJobCreate(
                        business_id="biz_bakery_1",
                        website_id="web_b26_1",
                        image_role="supporting",
                        idempotency_key="bypass-attempt-key",
                        model_id="google/nano-banana",
                        prompt="Third attempt image",
                    )
                )
            self.assertEqual(dup_role.exception.code, "TWO_IMAGE_LIMIT_REACHED")

        asyncio.run(_assert_repo_limit())

    def test_polling_cooldown_ingestion_draft_attachment_and_manual_preservation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            storage = LocalDiskAssetStorage(Path(tmp_dir))
            poll_counts = {"task_hero": 0, "task_supp": 0}

            def _kie(req: httpx.Request) -> httpx.Response:
                if req.url.path.endswith("/createTask"):
                    import json as _json

                    body = _json.loads(req.content.decode("utf-8"))
                    ratio = (body.get("input") or {}).get("aspect_ratio")
                    tid = "task_hero" if ratio == "16:9" else "task_supp"
                    return httpx.Response(200, json={"code": 200, "data": {"taskId": tid}})

                task_id = req.url.params.get("taskId")
                poll_counts[task_id] = poll_counts.get(task_id, 0) + 1
                temp_url = f"https://cdn.kie.ai/tmp/{task_id}.png"
                import json as _json

                return httpx.Response(
                    200,
                    json={
                        "code": 200,
                        "data": {
                            "taskId": task_id,
                            "state": "success",
                            "resultJson": _json.dumps({"resultUrls": [temp_url]}),
                        },
                    },
                )

            harness = self._build_harness(storage=storage, kie_handler=_kie)
            assets_col = harness["assets"]

            with (
                patch.object(AssetService, "_get_collection", return_value=assets_col),
                patch("app.services.safe_asset_downloader.socket.getaddrinfo", side_effect=_public_dns),
            ):
                with TestClient(app) as client:
                    sub = client.post(
                        "/api/v1/assets/generation/website/web_b26_1/submit",
                        json={"business_id": "biz_bakery_1", "explicit_approval": True},
                    )
                    self.assertEqual(sub.status_code, 201)

                    # First status poll ingests both images cleanly
                    st1 = client.get(
                        "/api/v1/assets/generation/website/web_b26_1/status",
                        params={"business_id": "biz_bakery_1"},
                    )
                    self.assertEqual(st1.status_code, 200, st1.text)
                    sdata = st1.json()
                    self.assertEqual(sdata["overall_status"], "ready", st1.text)
                    self.assertEqual(len(sdata["hero_assets"]), 1)
                    self.assertEqual(len(sdata["supporting_assets"]), 1)
                    self.assertEqual(sdata["hero_assets"][0]["source"], "kie_ai")
                    self.assertEqual(sdata["supporting_assets"][0]["source"], "kie_ai")
                    # Never expose temporary KIE URLs or credentials
                    self.assertNotIn("cdn.kie.ai", st1.text)
                    self.assertNotIn("kie-b24-secret-token", st1.text)

                    # Immediate repeat status check must not re-poll terminal KIE jobs
                    st2 = client.get(
                        "/api/v1/assets/generation/website/web_b26_1/status",
                        params={"business_id": "biz_bakery_1"},
                    )
                    self.assertEqual(st2.json()["overall_status"], "ready")
                    self.assertEqual(poll_counts["task_hero"], 1)
                    self.assertEqual(poll_counts["task_supp"], 1)

                    # Stale expected_version fails cleanly with 409
                    stale = client.post(
                        "/api/v1/assets/generation/website/web_b26_1/apply",
                        json={"business_id": "biz_bakery_1", "expected_version": 99},
                    )
                    self.assertEqual(stale.status_code, 409)

                    # Apply attaches hero & supporting into empty draft slots
                    applied = client.post(
                        "/api/v1/assets/generation/website/web_b26_1/apply",
                        json={"business_id": "biz_bakery_1", "expected_version": 1},
                    )
                    self.assertEqual(applied.status_code, 200, applied.text)
                    app_body = applied.json()
                    self.assertEqual(app_body["applied_count"], 2)
                    self.assertEqual(app_body["hero_outcome"], "applied")
                    self.assertEqual(app_body["supporting_outcome"], "applied")
                    self.assertEqual(app_body["website"]["version"], 2)
                    sections = app_body["website"]["pages"][0]["sections"]
                    self.assertEqual(
                        sections[0]["content"]["image_url"], sdata["hero_assets"][0]["url"]
                    )
                    self.assertEqual(
                        sections[1]["content"]["items"][0]["image_url"],
                        sdata["supporting_assets"][0]["url"],
                    )

                    # Re-applying is idempotent
                    reapplied = client.post(
                        "/api/v1/assets/generation/website/web_b26_1/apply",
                        json={"business_id": "biz_bakery_1", "expected_version": 2},
                    )
                    self.assertEqual(reapplied.status_code, 200)
                    self.assertEqual(reapplied.json()["applied_count"], 0)
                    self.assertEqual(reapplied.json()["hero_outcome"], "already_applied")
                    self.assertEqual(reapplied.json()["supporting_outcome"], "already_applied")

                    # Manual photo must NEVER be overwritten!
                    harness["websites"]["web_b26_1"].pages[0].sections[0].content[
                        "image_url"
                    ] = "/api/v1/assets/ast_manual_photo"
                    preserved = client.post(
                        "/api/v1/assets/generation/website/web_b26_1/apply",
                        json={"business_id": "biz_bakery_1", "expected_version": 2},
                    )
                    self.assertEqual(preserved.status_code, 200)
                    self.assertEqual(preserved.json()["hero_outcome"], "skipped_existing_image")
                    self.assertEqual(
                        preserved.json()["website"]["pages"][0]["sections"][0]["content"][
                            "image_url"
                        ],
                        "/api/v1/assets/ast_manual_photo",
                    )

                    # Cross-business isolation -> 403
                    forbidden = client.get(
                        "/api/v1/assets/generation/website/web_b26_1/status",
                        params={"business_id": "biz_other_2"},
                    )
                    self.assertEqual(forbidden.status_code, 403)

    def test_partial_failure_does_not_create_third_job_and_cooldown_defers_poll(self) -> None:
        create_calls = 0
        poll_calls = 0

        def _kie(req: httpx.Request) -> httpx.Response:
            nonlocal create_calls, poll_calls
            if req.url.path.endswith("/createTask"):
                create_calls += 1
                if create_calls == 2:
                    return httpx.Response(
                        200, json={"code": 200, "data": {"taskId": "task_fail_supp"}}
                    )
                return httpx.Response(200, json={"code": 200, "data": {"taskId": "task_ok_hero"}})
            poll_calls += 1
            tid = req.url.params.get("taskId")
            if tid == "task_fail_supp":
                return httpx.Response(
                    200,
                    json={
                        "code": 200,
                        "data": {"taskId": tid, "state": "fail", "failMsg": "Provider error"},
                    },
                )
            return httpx.Response(200, json={"code": 200, "data": {"taskId": tid, "state": "waiting"}})

        self._build_harness(kie_handler=_kie)
        with TestClient(app) as client:
            sub = client.post(
                "/api/v1/assets/generation/website/web_b26_1/submit",
                json={"business_id": "biz_bakery_1", "explicit_approval": True},
            )
            self.assertEqual(sub.status_code, 201)
            self.assertEqual(create_calls, 2)

            st1 = client.get(
                "/api/v1/assets/generation/website/web_b26_1/status",
                params={"business_id": "biz_bakery_1"},
            )
            self.assertEqual(st1.status_code, 200)
            self.assertEqual(st1.json()["supporting_job"]["status"], "failed")
            self.assertEqual(st1.json()["hero_job"]["status"], "waiting")
            self.assertEqual(poll_calls, 2)

            # Immediate second poll -> hero job deferred by 5s cooldown, failed supporting job is terminal (not polled!)
            st2 = client.get(
                "/api/v1/assets/generation/website/web_b26_1/status",
                params={"business_id": "biz_bakery_1"},
            )
            self.assertTrue(st2.json()["polling_deferred"])
            self.assertEqual(poll_calls, 2)

            # Retry submit must reuse existing 2 jobs — never create a 3rd paid job
            retry = client.post(
                "/api/v1/assets/generation/website/web_b26_1/submit",
                json={"business_id": "biz_bakery_1", "explicit_approval": True},
            )
            self.assertEqual(retry.status_code, 201)
            self.assertEqual(create_calls, 2)

    def test_text_regeneration_never_calls_kie_orchestrator(self) -> None:
        # Verify WebsiteGeneratorService.regenerate_website has zero dependency on image/KIE clients
        import inspect
        from app.services import website_generator

        src = inspect.getsource(website_generator)
        self.assertNotIn("WebsiteImageOrchestrator", src)
        self.assertNotIn("KieClient", src)
        self.assertNotIn("create_and_submit_job", src)
