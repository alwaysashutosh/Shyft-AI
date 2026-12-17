"""Consolidated integration tests for Phase 7 Visual Website Editor & Asset APIs."""

import asyncio
import copy
from datetime import datetime, timezone
import unittest
from unittest.mock import MagicMock

import certifi
from fastapi.testclient import TestClient
from pymongo import MongoClient

from app.api.v1.endpoints.websites import get_website_generator_service
from app.core.config import get_settings
from app.database.mongodb import mongodb_manager
from app.main import app
from app.models.asset import MEDIA_ASSETS_COLLECTION
from app.models.business import BUSINESSES_COLLECTION
from app.models.business_profile import BUSINESS_PROFILES_COLLECTION
from app.models.conversation import CONVERSATIONS_COLLECTION
from app.models.website import WEBSITES_COLLECTION
from app.services.asset_service import UPLOADS_DIR
from app.services.gemini_service import GeminiService
from app.services.profile_extractor import ProfileExtractorService
from app.services.website_generator import WebsiteGeneratorService
from tests.auth_test_utils import (
    cleanup_test_users_async,
    register_and_authenticate_client,
)

# Minimal valid 1x1 PNG binary
VALID_PNG_BYTES = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
    b"\x08\x06\x00\x00\x00\x1f\x15c4\x00\x00\x00\x0bIDATx\x9cc\x00\x01\x00"
    b"\x00\x05\x00\x01\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82"
)


class TestWebsiteEditorAPI(unittest.TestCase):
    """Covers editor load, PATCH edits, XSS stripping, concurrency, restore, and image uploads."""

    def setUp(self) -> None:
        self.created_business_ids: list[str] = []
        self.created_asset_ids: list[str] = []
        self.created_user_ids: list[str] = []
        app.dependency_overrides.clear()

    def tearDown(self) -> None:
        app.dependency_overrides.clear()
        for ast_id in self.created_asset_ids:
            for ext in ("png", "jpg", "webp"):
                (UPLOADS_DIR / f"{ast_id}.{ext}").unlink(missing_ok=True)

        if not self.created_business_ids and not self.created_asset_ids and not self.created_user_ids:
            return

        async def _cleanup() -> None:
            settings = get_settings()
            if not settings.is_mongodb_configured:
                return
            await mongodb_manager.connect(settings)
            try:
                if self.created_asset_ids:
                    await mongodb_manager.get_collection(MEDIA_ASSETS_COLLECTION).delete_many(
                        {"asset_id": {"$in": self.created_asset_ids}}
                    )
                if self.created_business_ids:
                    for col_name in (
                        WEBSITES_COLLECTION,
                        BUSINESS_PROFILES_COLLECTION,
                        CONVERSATIONS_COLLECTION,
                        BUSINESSES_COLLECTION,
                    ):
                        await mongodb_manager.get_collection(col_name).delete_many(
                            {"business_id": {"$in": self.created_business_ids}}
                        )
                await cleanup_test_users_async(mongodb_manager, self.created_user_ids)
            finally:
                await mongodb_manager.close()

        asyncio.run(_cleanup())

    def _create_generated_website(self, client: TestClient) -> tuple[str, dict]:
        if "Authorization" not in client.headers:
            register_and_authenticate_client(client, self.created_user_ids)
        mock_gemini = MagicMock(spec=GeminiService)
        mock_gemini.is_configured = False
        service = WebsiteGeneratorService(
            gemini_service=mock_gemini,
            profile_service=ProfileExtractorService(gemini_service=mock_gemini),
        )
        app.dependency_overrides[get_website_generator_service] = lambda: service

        biz_res = client.post(
            "/api/v1/businesses",
            json={
                "business_name": "Editor Test Cafe",
                "category": "restaurant_cafe",
                "description": "Cozy neighborhood cafe serving fresh sourdough and coffee in Pune.",
                "location": {"country": "India", "city": "Pune", "address": "Lane 6"},
                "primary_goal": "get_more_customers",
                "contact": {"phone": "+91 98765 43210", "email": "cafe@example.in"},
            },
        )
        self.assertEqual(biz_res.status_code, 201, biz_res.text)
        biz_id = biz_res.json()["business_id"]
        self.created_business_ids.append(biz_id)

        now = datetime.now(timezone.utc)
        settings = get_settings()
        client_kwargs = {"tlsCAFile": certifi.where()} if settings.MONGODB_URI.startswith("mongodb+srv://") else {}
        with MongoClient(settings.MONGODB_URI, **client_kwargs) as sync_client:
            sync_client[settings.DATABASE_NAME][CONVERSATIONS_COLLECTION].insert_one(
                {
                    "_id": f"conv_ed_{biz_id}",
                    "conversation_id": f"conv_ed_{biz_id}",
                    "business_id": biz_id,
                    "business_name": "Editor Test Cafe",
                    "business_category": "restaurant_cafe",
                    "status": "completed",
                    "current_question": None,
                    "collected_information": {
                        "cuisine_and_specialties": "Artisan bakery & coffee",
                        "signature_items": "Sourdough Loaf, Cold Brew",
                        "target_customers": "Families",
                        "unique_selling_point": "Slow 24-hour fermentation",
                        "dining_and_delivery": "Dine-in, Takeaway",
                    },
                    "covered_topics": [
                        "cuisine_and_specialties",
                        "signature_items",
                        "target_customers",
                        "unique_selling_point",
                        "dining_and_delivery",
                    ],
                    "follow_up_counts": {},
                    "messages": [],
                    "progress": {
                        "completed_fields": [],
                        "completed_topics": [],
                        "missing_fields": [],
                        "missing_topics": [],
                        "optional_remaining_fields": [],
                        "current_stage": "Completed",
                        "questions_asked": 5,
                        "max_questions": 8,
                        "percentage": 100,
                    },
                    "completion_message": "Done",
                    "created_at": now,
                    "updated_at": now,
                    "completed_at": now,
                }
            )

        ext_res = client.post(f"/api/v1/profiles/extract/{biz_id}")
        self.assertEqual(ext_res.status_code, 200, ext_res.text)
        conf_res = client.patch(
            f"/api/v1/profiles/{biz_id}",
            json={"confirm_profile": True},
        )
        self.assertEqual(conf_res.status_code, 200, conf_res.text)

        gen_res = client.post("/api/v1/websites/generate", json={"business_id": biz_id})
        self.assertEqual(gen_res.status_code, 200, gen_res.text)
        return biz_id, gen_res.json()

    def test_editor_load_edit_concurrency_conflict_and_version_restore(self) -> None:
        with TestClient(app) as client:
            _, v1 = self._create_generated_website(client)
            website_id = v1["website_id"]

            # 1. Load editor bundle
            ed_res = client.get(f"/api/v1/websites/{website_id}/editor")
            self.assertEqual(ed_res.status_code, 200, ed_res.text)
            bundle = ed_res.json()
            self.assertEqual(bundle["website"]["version"], 1)
            self.assertGreaterEqual(len(bundle["available_section_types"]), 15)

            # 2. Edit hero headline + theme color + XSS sanitization + hide a section -> creates v2
            original_headline = v1["pages"][0]["sections"][0]["content"]["headline"]
            pages = copy.deepcopy(v1["pages"])
            hero_sec = pages[0]["sections"][0]
            hero_sec["content"]["headline"] = "Handcrafted Morning Loaves <script>alert(1)</script>"
            if len(pages[0]["sections"]) > 1:
                pages[0]["sections"][1]["visibility"] = False

            theme = copy.deepcopy(v1["theme"])
            theme["palette"]["primary"] = "#2D5A3C"

            patch_res = client.patch(
                f"/api/v1/websites/{website_id}",
                json={
                    "expected_version": 1,
                    "pages": pages,
                    "theme": theme,
                    "navigation": v1["navigation"],
                    "save_source": "manual_save",
                    "change_summary": "Updated hero headline and brand color",
                },
            )
            self.assertEqual(patch_res.status_code, 200, patch_res.text)
            v2 = patch_res.json()
            self.assertEqual(v2["version"], 2)
            self.assertEqual(v2["pages"][0]["sections"][0]["content"]["headline"], "Handcrafted Morning Loaves")
            self.assertEqual(v2["theme"]["palette"]["primary"], "#2D5A3C")

            # 3. Stale expected_version=1 must return 409 VERSION_CONFLICT
            conflict_res = client.patch(
                f"/api/v1/websites/{website_id}",
                json={
                    "expected_version": 1,
                    "pages": pages,
                    "theme": theme,
                    "navigation": v1["navigation"],
                    "save_source": "auto_save",
                },
            )
            self.assertEqual(conflict_res.status_code, 409)
            self.assertEqual(conflict_res.json()["error"]["code"], "VERSION_CONFLICT")
            self.assertEqual(conflict_res.json()["error"]["details"]["latest_version"], 2)

            # 4. Unsupported section type rejected with 422
            bad_pages = [dict(pages[0], sections=[dict(hero_sec, type="hacked_widget")])]
            bad_res = client.patch(
                f"/api/v1/websites/{website_id}",
                json={
                    "expected_version": 2,
                    "pages": bad_pages,
                    "theme": theme,
                    "navigation": v1["navigation"],
                },
            )
            self.assertEqual(bad_res.status_code, 422)

            # 5. Version history lists v2 and v1
            hist_res = client.get(f"/api/v1/websites/{website_id}/versions")
            self.assertEqual(hist_res.status_code, 200)
            versions = hist_res.json()["versions"]
            self.assertEqual([v["version"] for v in versions], [2, 1])

            # 6. Restore v1 -> creates v3 preserving v1 & v2
            restore_res = client.post(f"/api/v1/websites/{website_id}/versions/1/restore")
            self.assertEqual(restore_res.status_code, 200, restore_res.text)
            v3 = restore_res.json()
            self.assertEqual(v3["version"], 3)
            self.assertEqual(v3["generation_metadata"]["save_source"], "restore")
            self.assertEqual(
                v3["pages"][0]["sections"][0]["content"]["headline"],
                original_headline,
            )

    def test_image_upload_validation_and_serving(self) -> None:
        with TestClient(app) as client:
            biz_id, web = self._create_generated_website(client)

            # 1. Valid PNG upload
            upload_res = client.post(
                "/api/v1/assets/upload",
                data={"business_id": biz_id, "website_id": web["website_id"]},
                files={"file": ("bakery.png", VALID_PNG_BYTES, "image/png")},
            )
            self.assertEqual(upload_res.status_code, 201, upload_res.text)
            asset = upload_res.json()
            self.created_asset_ids.append(asset["asset_id"])
            self.assertEqual(asset["content_type"], "image/png")

            # Serve uploaded image back
            get_res = client.get(asset["url"])
            self.assertEqual(get_res.status_code, 200)
            self.assertEqual(get_res.headers["content-type"], "image/png")
            self.assertEqual(get_res.content, VALID_PNG_BYTES)

            # 2. Reject spoofed PNG containing script payload
            spoof_res = client.post(
                "/api/v1/assets/upload",
                data={"business_id": biz_id},
                files={"file": ("evil.png", b"<script>alert(1)</script>", "image/png")},
            )
            self.assertEqual(spoof_res.status_code, 422)
            self.assertEqual(spoof_res.json()["error"]["code"], "INVALID_IMAGE_CONTENT")

            # 3. Reject unsupported SVG upload
            svg_res = client.post(
                "/api/v1/assets/upload",
                data={"business_id": biz_id},
                files={"file": ("icon.svg", b"<svg></svg>", "image/svg+xml")},
            )
            self.assertEqual(svg_res.status_code, 422)
            self.assertEqual(svg_res.json()["error"]["code"], "UNSUPPORTED_FILE_TYPE")


if __name__ == "__main__":
    unittest.main()
