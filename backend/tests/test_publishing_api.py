"""Consolidated integration tests for Phase 8 Publishing Engine & Business Dashboard."""

from datetime import datetime, timezone
import copy
import unittest
from unittest.mock import MagicMock

import certifi
from fastapi.testclient import TestClient
from pymongo import MongoClient

from app.api.v1.endpoints.profiles import get_profile_extractor_service
from app.api.v1.endpoints.websites import get_website_generator_service
from app.core.config import get_settings
from app.main import app
from app.models.asset import MEDIA_ASSETS_COLLECTION
from app.models.business import BUSINESSES_COLLECTION
from app.models.business_profile import BUSINESS_PROFILES_COLLECTION
from app.models.conversation import CONVERSATIONS_COLLECTION
from app.models.publishing import (
    PUBLISHED_SITES_COLLECTION,
    WEBSITE_PUBLICATIONS_COLLECTION,
)
from app.models.website import WEBSITES_COLLECTION
from app.services.asset_service import UPLOADS_DIR
from app.services.gemini_service import GeminiService
from app.services.profile_extractor import ProfileExtractorService
from app.services.website_generator import WebsiteGeneratorService
from tests.auth_test_utils import (
    cleanup_test_users_sync,
    register_and_authenticate_client,
)

VALID_PNG_BYTES = (
    b"\x89PNG\r\n\x1a\n"
    b"\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15c4"
    b"\x00\x00\x00\nIDATx\x9cc\x00\x01\x00\x00\x05\x00\x01\r\n-\xb4"
    b"\x00\x00\x00\x00IEND\xaeB`\x82"
)


class TestPublishingAPI(unittest.TestCase):
    """End-to-end verification of Phase 8 publishing lifecycle, snapshots, slugs, dashboard, and isolation."""

    @classmethod
    def setUpClass(cls) -> None:
        settings = get_settings()
        if not settings.is_mongodb_configured:
            raise unittest.SkipTest("MONGODB_URI is not configured in backend/.env")

    def setUp(self) -> None:
        self.created_business_ids: list[str] = []
        self.created_asset_ids: list[str] = []
        self.created_user_ids: list[str] = []
        app.dependency_overrides.clear()

        mock_gemini = MagicMock(spec=GeminiService)
        mock_gemini.is_configured = False
        profile_service = ProfileExtractorService(gemini_service=mock_gemini)
        service = WebsiteGeneratorService(
            gemini_service=mock_gemini,
            profile_service=profile_service,
        )
        app.dependency_overrides[get_profile_extractor_service] = lambda: profile_service
        app.dependency_overrides[get_website_generator_service] = lambda: service

    def tearDown(self) -> None:
        app.dependency_overrides.clear()
        settings = get_settings()
        if not settings.is_mongodb_configured:
            return
        client = MongoClient(
            settings.MONGODB_URI,
            tlsCAFile=certifi.where(),
            serverSelectionTimeoutMS=5000,
        )
        try:
            db = client[settings.DATABASE_NAME]
            for biz_id in self.created_business_ids:
                db[BUSINESSES_COLLECTION].delete_many({"business_id": biz_id})
                db[CONVERSATIONS_COLLECTION].delete_many({"business_id": biz_id})
                db[BUSINESS_PROFILES_COLLECTION].delete_many({"business_id": biz_id})
                db[WEBSITES_COLLECTION].delete_many({"business_id": biz_id})
                db[WEBSITE_PUBLICATIONS_COLLECTION].delete_many({"business_id": biz_id})
                db[PUBLISHED_SITES_COLLECTION].delete_many({"business_id": biz_id})
                db[MEDIA_ASSETS_COLLECTION].delete_many({"business_id": biz_id})
            for asset_id in self.created_asset_ids:
                for p in UPLOADS_DIR.glob(f"{asset_id}.*"):
                    p.unlink(missing_ok=True)
        finally:
            client.close()
        cleanup_test_users_sync(self.created_user_ids)

    def _seed_website(self, client: TestClient, *, name: str) -> tuple[str, dict]:
        if "Authorization" not in client.headers:
            register_and_authenticate_client(client, self.created_user_ids)
        biz_res = client.post(
            "/api/v1/businesses",
            json={
                "business_name": name,
                "category": "healthcare_clinic",
                "description": f"{name} provides modern dental care and preventive treatments for local families.",
                "location": {
                    "country": "India",
                    "city": "Bengaluru",
                    "address": "12 MG Road",
                },
                "primary_goal": "receive_bookings",
                "contact": {
                    "phone": "+91 9876543210",
                    "email": "care@sunrisedental.example",
                },
            },
        )
        self.assertEqual(biz_res.status_code, 201, biz_res.text)
        biz_id = biz_res.json()["business_id"]
        self.created_business_ids.append(biz_id)

        now = datetime.now(timezone.utc)
        settings = get_settings()
        client_kwargs = (
            {"tlsCAFile": certifi.where()}
            if settings.MONGODB_URI.startswith("mongodb+srv://")
            else {}
        )
        with MongoClient(settings.MONGODB_URI, **client_kwargs) as sync_client:
            sync_client[settings.DATABASE_NAME][CONVERSATIONS_COLLECTION].insert_one(
                {
                    "_id": f"conv_p8_{biz_id}",
                    "conversation_id": f"conv_p8_{biz_id}",
                    "business_id": biz_id,
                    "business_name": name,
                    "business_category": "healthcare_clinic",
                    "status": "completed",
                    "current_question": None,
                    "collected_information": {
                        "medical_specialties": "General Dentistry, Orthodontics",
                        "services_offered": "Dental Cleaning, Root Canal, Braces",
                        "patient_audience": "Families and working professionals",
                        "unique_selling_point": "Gentle, painless treatments with modern digital diagnostics",
                        "appointment_process": "Call or book online in 1 minute",
                        "operating_hours": "Mon-Sat 9:00 AM - 7:00 PM",
                    },
                    "covered_topics": [
                        "medical_specialties",
                        "services_offered",
                        "patient_audience",
                        "unique_selling_point",
                        "appointment_process",
                        "operating_hours",
                    ],
                    "follow_up_counts": {},
                    "messages": [],
                    "progress": {
                        "completed_fields": [],
                        "completed_topics": [],
                        "missing_fields": [],
                        "missing_topics": [],
                        "optional_remaining_fields": [],
                    },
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

    def test_empty_dashboard_publish_snapshot_immutability_and_unpublish(self) -> None:
        with TestClient(app) as client:
            register_and_authenticate_client(client, self.created_user_ids)
            # 1. Empty business dashboard before website generation
            empty_biz = client.post(
                "/api/v1/businesses",
                json={
                    "business_name": "Fresh Start Studio",
                    "category": "other",
                    "description": "A brand new local studio getting started with Shyft.",
                    "location": {"country": "India", "city": "Mumbai"},
                    "primary_goal": "build_online_presence",
                    "contact": {"phone": "+91 9811112222", "email": "hi@fresh.example"},
                },
            )
            self.assertEqual(empty_biz.status_code, 201)
            empty_biz_id = empty_biz.json()["business_id"]
            self.created_business_ids.append(empty_biz_id)

            empty_dash = client.get(f"/api/v1/businesses/{empty_biz_id}/websites")
            self.assertEqual(empty_dash.status_code, 200, empty_dash.text)
            self.assertEqual(empty_dash.json()["overview"]["total_websites"], 0)
            self.assertEqual(empty_dash.json()["websites"], [])

            # 2. Seed clinic website draft + upload hero image thumbnail
            biz_id, v1 = self._seed_website(client, name="Sunrise Dental Clinic")
            website_id = v1["website_id"]

            upload_res = client.post(
                "/api/v1/assets/upload",
                data={"business_id": biz_id, "website_id": website_id},
                files={"file": ("clinic.png", VALID_PNG_BYTES, "image/png")},
            )
            self.assertEqual(upload_res.status_code, 201, upload_res.text)
            asset = upload_res.json()
            self.created_asset_ids.append(asset["asset_id"])

            pages_v1 = copy.deepcopy(v1["pages"])
            pages_v1[0]["sections"][0]["content"]["image_url"] = asset["url"]
            patch_img = client.patch(
                f"/api/v1/websites/{website_id}",
                json={
                    "expected_version": 1,
                    "pages": pages_v1,
                    "theme": v1["theme"],
                    "navigation": v1["navigation"],
                    "save_source": "manual_save",
                    "change_summary": "Added clinic hero photo",
                },
            )
            self.assertEqual(patch_img.status_code, 200, patch_img.text)
            v2 = patch_img.json()
            original_v2_headline = v2["pages"][0]["sections"][0]["content"]["headline"]

            # 3. Draft must NEVER be publicly accessible before explicit publish
            pre_status = client.get(f"/api/v1/websites/{website_id}/publish-status")
            self.assertEqual(pre_status.status_code, 200, pre_status.text)
            suggested_slug = pre_status.json()["suggested_slug"]
            self.assertTrue(suggested_slug.startswith("sunrise-dental-clinic"))
            self.assertEqual(pre_status.json()["publication_status"], "draft")

            pre_public = client.get(f"/api/v1/public/sites/{suggested_slug}")
            self.assertEqual(pre_public.status_code, 404)

            # 4. Require explicit publish confirmation
            no_confirm = client.post(
                f"/api/v1/websites/{website_id}/publish",
                json={"confirm_publish": False},
            )
            self.assertEqual(no_confirm.status_code, 400)

            # 5. Ownership scope check blocks wrong business_id with 403
            wrong_owner = client.post(
                f"/api/v1/websites/{website_id}/publish",
                json={"confirm_publish": True, "business_id": empty_biz_id},
            )
            self.assertEqual(wrong_owner.status_code, 403)

            # 6. Publish v2 live
            pub_res = client.post(
                f"/api/v1/websites/{website_id}/publish",
                json={"confirm_publish": True, "business_id": biz_id},
            )
            self.assertEqual(pub_res.status_code, 200, pub_res.text)
            pub_data = pub_res.json()
            self.assertEqual(pub_data["publication_status"], "published")
            self.assertEqual(pub_data["published_version"], 2)
            self.assertEqual(pub_data["publication_number"], 1)
            live_slug = pub_data["slug"]

            # 7. Public endpoint serves v2 snapshot and omits private internal fields
            public_res = client.get(f"/api/v1/public/sites/{live_slug}")
            self.assertEqual(public_res.status_code, 200, public_res.text)
            public_json = public_res.json()
            self.assertEqual(public_json["published_version"], 2)
            self.assertEqual(
                public_json["pages"][0]["sections"][0]["content"]["headline"],
                original_v2_headline,
            )
            self.assertEqual(
                public_json["pages"][0]["sections"][0]["content"]["image_url"],
                asset["url"],
            )
            self.assertNotIn("business_id", public_json)
            self.assertNotIn("profile_id", public_json)
            self.assertNotIn("website_id", public_json)
            self.assertTrue(public_json["seo"]["seo_title"])

            # 8. Dashboard reflects published status, thumbnail, and URL
            dash_res = client.get(f"/api/v1/businesses/{biz_id}/websites")
            self.assertEqual(dash_res.status_code, 200)
            dash_json = dash_res.json()
            self.assertEqual(dash_json["overview"]["published_websites"], 1)
            card = dash_json["websites"][0]
            self.assertEqual(card["publication_status"], "published")
            self.assertEqual(card["public_path"], f"/site/{live_slug}")
            self.assertEqual(card["thumbnail_url"], asset["url"])
            self.assertFalse(card["has_unpublished_changes"])

            # 9. Edit draft to v3 AFTER publishing -> public snapshot MUST stay v2
            pages_v3 = copy.deepcopy(v2["pages"])
            pages_v3[0]["sections"][0]["content"]["headline"] = "Unpublished v3 Draft Headline"
            v3_res = client.patch(
                f"/api/v1/websites/{website_id}",
                json={
                    "expected_version": 2,
                    "pages": pages_v3,
                    "theme": v2["theme"],
                    "navigation": v2["navigation"],
                    "save_source": "manual_save",
                },
            )
            self.assertEqual(v3_res.status_code, 200)

            still_v2 = client.get(f"/api/v1/public/sites/{live_slug}")
            self.assertEqual(still_v2.status_code, 200)
            self.assertEqual(
                still_v2.json()["pages"][0]["sections"][0]["content"]["headline"],
                original_v2_headline,
            )

            # Dashboard shows unpublished draft edits indicator
            dash_after_edit = client.get(f"/api/v1/websites/dashboard?business_id={biz_id}")
            self.assertEqual(dash_after_edit.status_code, 200)
            self.assertTrue(dash_after_edit.json()["websites"][0]["has_unpublished_changes"])

            # 10. Republish -> creates snapshot #2 serving v3, preserving history
            repub_res = client.post(
                f"/api/v1/websites/{website_id}/publish",
                json={"confirm_publish": True},
            )
            self.assertEqual(repub_res.status_code, 200)
            self.assertEqual(repub_res.json()["published_version"], 3)
            self.assertEqual(repub_res.json()["publication_number"], 2)

            now_v3 = client.get(f"/api/v1/public/sites/{live_slug}")
            self.assertEqual(
                now_v3.json()["pages"][0]["sections"][0]["content"]["headline"],
                "Unpublished v3 Draft Headline",
            )

            # 11. Unpublish -> removes public access cleanly while preserving drafts & history
            unpub_res = client.post(
                f"/api/v1/websites/{website_id}/unpublish",
                json={"business_id": biz_id},
            )
            self.assertEqual(unpub_res.status_code, 200, unpub_res.text)
            self.assertEqual(unpub_res.json()["publication_status"], "unpublished")
            self.assertEqual(len(unpub_res.json()["publication_history"]), 2)

            after_unpub_public = client.get(f"/api/v1/public/sites/{live_slug}")
            self.assertEqual(after_unpub_public.status_code, 404)

            draft_preserved = client.get(f"/api/v1/websites/{website_id}")
            self.assertEqual(draft_preserved.status_code, 200)
            self.assertEqual(draft_preserved.json()["version"], 3)

    def test_slug_customization_uniqueness_and_archive_flow(self) -> None:
        with TestClient(app) as client:
            biz_a, web_a = self._seed_website(client, name="Sunrise Dental Clinic")
            biz_b, web_b = self._seed_website(client, name="Sunrise Dental Clinic")

            # Custom slug validation & reserved slug rejection
            reserved = client.post(
                f"/api/v1/websites/{web_a['website_id']}/slug",
                json={"slug": "dashboard"},
            )
            self.assertEqual(reserved.status_code, 422)

            # Save custom slug for Site A & publish it
            save_a = client.post(
                f"/api/v1/websites/{web_a['website_id']}/slug",
                json={"slug": "Sunrise Custom Care!", "business_id": biz_a},
            )
            self.assertEqual(save_a.status_code, 200, save_a.text)
            self.assertEqual(save_a.json()["slug"], "sunrise-custom-care")

            pub_a = client.post(f"/api/v1/websites/{web_a['website_id']}/publish")
            self.assertEqual(pub_a.status_code, 200)
            self.assertEqual(pub_a.json()["slug"], "sunrise-custom-care")

            # Site B checking same slug returns available=False; saving returns 409 SLUG_TAKEN
            check_b = client.post(
                f"/api/v1/websites/{web_b['website_id']}/slug",
                json={"slug": "sunrise-custom-care", "check_only": True},
            )
            self.assertEqual(check_b.status_code, 200)
            self.assertFalse(check_b.json()["available"])

            conflict_b = client.post(
                f"/api/v1/websites/{web_b['website_id']}/slug",
                json={"slug": "sunrise-custom-care"},
            )
            self.assertEqual(conflict_b.status_code, 409)
            self.assertEqual(conflict_b.json()["error"]["code"], "SLUG_TAKEN")

            # Default auto-slug on Site B resolves collision cleanly
            pub_b = client.post(f"/api/v1/websites/{web_b['website_id']}/publish")
            self.assertEqual(pub_b.status_code, 200)
            self.assertNotEqual(pub_b.json()["slug"], pub_a.json()["slug"])

            # Changing Site A slug switches public access cleanly & retires old slug
            rename_a = client.post(
                f"/api/v1/websites/{web_a['website_id']}/slug",
                json={"slug": "sunrise-care-bengaluru"},
            )
            self.assertEqual(rename_a.status_code, 200)
            self.assertEqual(
                client.get("/api/v1/public/sites/sunrise-custom-care").status_code, 404
            )
            self.assertEqual(
                client.get("/api/v1/public/sites/sunrise-care-bengaluru").status_code, 200
            )

            # Archiving Site A removes public visibility and blocks direct publishing
            arch_a = client.post(f"/api/v1/websites/{web_a['website_id']}/archive")
            self.assertEqual(arch_a.status_code, 200)
            self.assertEqual(arch_a.json()["publication_status"], "archived")
            self.assertEqual(
                client.get("/api/v1/public/sites/sunrise-care-bengaluru").status_code, 404
            )
            blocked_pub = client.post(f"/api/v1/websites/{web_a['website_id']}/publish")
            self.assertEqual(blocked_pub.status_code, 409)

            # Unarchive restores to unpublished
            unarch_a = client.post(f"/api/v1/websites/{web_a['website_id']}/unarchive")
            self.assertEqual(unarch_a.status_code, 200)
            self.assertEqual(unarch_a.json()["publication_status"], "unpublished")


if __name__ == "__main__":
    unittest.main()
