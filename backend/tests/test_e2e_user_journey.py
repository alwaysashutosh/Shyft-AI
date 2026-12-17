"""Consolidated E2E verification of Section 11 17-step journey across 3 business categories."""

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
from app.models.business import BUSINESSES_COLLECTION
from app.models.business_profile import BUSINESS_PROFILES_COLLECTION
from app.models.conversation import CONVERSATIONS_COLLECTION
from app.models.publishing import (
    PUBLISHED_SITES_COLLECTION,
    WEBSITE_PUBLICATIONS_COLLECTION,
)
from app.models.user import USERS_COLLECTION
from app.models.website import WEBSITES_COLLECTION
from app.services.gemini_service import GeminiService
from app.services.profile_extractor import ProfileExtractorService
from app.services.website_generator import WebsiteGeneratorService


class TestConsolidatedE2EJourney(unittest.TestCase):
    """End-to-end verification across registration, 3 industries, B2.6 review, editor, publishing, and account usage."""

    @classmethod
    def setUpClass(cls) -> None:
        settings = get_settings()
        if not settings.is_mongodb_configured:
            raise unittest.SkipTest("MONGODB_URI is not configured in backend/.env")

    def setUp(self) -> None:
        self.created_user_ids: list[str] = []
        self.created_business_ids: list[str] = []
        app.dependency_overrides.clear()

        mock_gemini = MagicMock(spec=GeminiService)
        mock_gemini.is_configured = False
        profile_service = ProfileExtractorService(gemini_service=mock_gemini)
        website_service = WebsiteGeneratorService(
            gemini_service=mock_gemini,
            profile_service=profile_service,
        )
        app.dependency_overrides[get_profile_extractor_service] = lambda: profile_service
        app.dependency_overrides[get_website_generator_service] = lambda: website_service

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
            if self.created_user_ids:
                db[USERS_COLLECTION].delete_many({"user_id": {"$in": self.created_user_ids}})
        finally:
            client.close()

    def _complete_discovery_with_resume(
        self,
        client: TestClient,
        business_id: str,
        answer_hint: str,
    ) -> None:
        started = client.post("/api/v1/discovery/start", json={"business_id": business_id})
        self.assertEqual(started.status_code, 200, started.text)
        session = started.json()
        conv_id = session["conversation_id"]

        for step in range(15):
            if session["status"] == "completed" or not session.get("current_question"):
                break
            q = session["current_question"]
            suggestions = q.get("suggested_options") or []
            answer = suggestions[0] if suggestions else f"{answer_hint} detail {step + 1}"
            ans = client.post(
                "/api/v1/discovery/answer",
                json={
                    "conversation_id": conv_id,
                    "question_id": q["question_id"],
                    "answer": answer,
                },
            )
            self.assertEqual(ans.status_code, 200, ans.text)
            session = ans.json()

            # Simulate mid-flow browser refresh / resume once on step 1
            if step == 1:
                resumed = client.get(f"/api/v1/discovery/{conv_id}")
                self.assertEqual(resumed.status_code, 200, resumed.text)
                self.assertGreaterEqual(len(resumed.json()["messages"]), 2)

        self.assertEqual(session["status"], "completed")

    def test_full_owner_journey_across_three_business_categories(self) -> None:
        from uuid import uuid4

        email = f"e2e-owner-{uuid4().hex[:8]}@example.in"
        password = "E2eUserPass123"

        with TestClient(app) as client:
            # 1-2. Register -> Login
            reg = client.post(
                "/api/v1/auth/register",
                json={
                    "full_name": "Aarav Kulkarni",
                    "email": email,
                    "password": password,
                    "company_role": "Owner",
                },
            )
            self.assertEqual(reg.status_code, 201, reg.text)
            self.created_user_ids.append(reg.json()["user"]["user_id"])

            login = client.post(
                "/api/v1/auth/login",
                json={"email": email, "password": password},
            )
            self.assertEqual(login.status_code, 200, login.text)
            client.headers.update({"Authorization": f"Bearer {login.json()['access_token']}"})

            # 3-7. Complete onboarding, discovery (with resume), profile confirmation, and website generation for 3 categories
            categories_spec = [
                (
                    "Amber Hearth Sourdough",
                    "restaurant_cafe",
                    "Neighborhood artisan sourdough bakery and cozy breakfast cafe in Pune.",
                    "get_more_customers",
                ),
                (
                    "Dr. Rao Dental Care",
                    "healthcare_clinic",
                    "Gentle family dental practice focused on preventive hygiene and painless treatments.",
                    "receive_bookings",
                ),
                (
                    "Verge Strategy Partners",
                    "consultancy_agency",
                    "Independent B2B growth and digital operations consultancy serving regional manufacturers.",
                    "receive_inquiries",
                ),
            ]

            generated_websites = []
            for name, category, desc, goal in categories_spec:
                biz_res = client.post(
                    "/api/v1/businesses",
                    json={
                        "business_name": name,
                        "category": category,
                        "description": desc,
                        "location": {"country": "India", "city": "Pune", "address": "MG Road"},
                        "primary_goal": goal,
                        "contact": {"phone": "+91 98220 12345", "email": "contact@example.in"},
                    },
                )
                self.assertEqual(biz_res.status_code, 201, biz_res.text)
                biz_id = biz_res.json()["business_id"]
                self.created_business_ids.append(biz_id)

                self._complete_discovery_with_resume(client, biz_id, name)

                ext = client.post(f"/api/v1/profiles/extract/{biz_id}")
                self.assertEqual(ext.status_code, 200, ext.text)
                prof = ext.json()

                confirm = client.patch(
                    f"/api/v1/profiles/{biz_id}",
                    json={"confirm_profile": True},
                )
                self.assertEqual(confirm.status_code, 200, confirm.text)
                self.assertTrue(confirm.json()["is_ready_for_generation"])

                gen = client.post("/api/v1/websites/generate", json={"business_id": biz_id})
                self.assertEqual(gen.status_code, 200, gen.text)
                site = gen.json()
                generated_websites.append(site)

                # 8-9. Inspect B2.6 image plan safely (KIE disabled by default -> no credit spend)
                plan = client.post(
                    f"/api/v1/assets/generation/website/{site['website_id']}/prepare",
                    json={"business_id": biz_id},
                )
                self.assertEqual(plan.status_code, 200, plan.text)
                self.assertEqual(len(plan.json()["specs"]), 2)
                self.assertFalse(plan.json()["generation_available"])

            # Verify design diversity across generated categories
            directions = {w["theme"]["design_direction"] for w in generated_websites}
            self.assertGreaterEqual(len(directions), 2)

            # 10-14. Visual editor edits (text, section variant, theme direction/motion, navigation footer) + save + reload
            site1 = generated_websites[0]
            website_id = site1["website_id"]
            pages_v2 = copy.deepcopy(site1["pages"])
            pages_v2[0]["sections"][0]["content"]["headline"] = "Edited Bakery Headline Live"
            pages_v2[0]["sections"][0]["layout"]["variant"] = "layered_depth"

            theme_v2 = copy.deepcopy(site1["theme"])
            theme_v2["design_direction"] = "warm_artisan"
            theme_v2["motion_profile"] = "editorial"

            nav_v2 = copy.deepcopy(site1["navigation"])
            nav_v2["footer_tagline"] = "Baked fresh every morning in Pune."

            saved = client.patch(
                f"/api/v1/websites/{website_id}",
                json={
                    "expected_version": site1["version"],
                    "pages": pages_v2,
                    "theme": theme_v2,
                    "navigation": nav_v2,
                    "save_source": "manual_save",
                },
            )
            self.assertEqual(saved.status_code, 200, saved.text)
            self.assertEqual(saved.json()["version"], 2)

            reloaded = client.get(f"/api/v1/websites/{website_id}")
            self.assertEqual(reloaded.status_code, 200)
            self.assertEqual(
                reloaded.json()["pages"][0]["sections"][0]["content"]["headline"],
                "Edited Bakery Headline Live",
            )
            self.assertEqual(
                reloaded.json()["navigation"]["footer_tagline"],
                "Baked fresh every morning in Pune.",
            )

            # 15-16. Publish -> verify public snapshot renders updated edits anonymously
            pub = client.post(
                f"/api/v1/websites/{website_id}/publish",
                json={"confirm_publish": True, "business_id": site1["business_id"]},
            )
            self.assertEqual(pub.status_code, 200, pub.text)
            slug = pub.json()["slug"]

            auth_hdr = client.headers.pop("Authorization", None)
            try:
                public_res = client.get(f"/api/v1/public/sites/{slug}")
                self.assertEqual(public_res.status_code, 200, public_res.text)
                self.assertEqual(
                    public_res.json()["pages"][0]["sections"][0]["content"]["headline"],
                    "Edited Bakery Headline Live",
                )
            finally:
                if auth_hdr:
                    client.headers["Authorization"] = auth_hdr

            # Unpublish removes public route while preserving draft
            unpub = client.post(
                f"/api/v1/websites/{website_id}/unpublish",
                json={"business_id": site1["business_id"]},
            )
            self.assertEqual(unpub.status_code, 200)
            auth_hdr = client.headers.pop("Authorization", None)
            try:
                self.assertEqual(client.get(f"/api/v1/public/sites/{slug}").status_code, 404)
            finally:
                if auth_hdr:
                    client.headers["Authorization"] = auth_hdr

            # 17. Dashboard, Account usage, profile update, and Logout
            dash = client.get("/api/v1/websites/dashboard")
            self.assertEqual(dash.status_code, 200)
            self.assertEqual(dash.json()["overview"]["total_websites"], 3)

            usage = client.get("/api/v1/auth/usage")
            self.assertEqual(usage.status_code, 200, usage.text)
            self.assertEqual(usage.json()["businesses_count"], 3)
            self.assertEqual(usage.json()["websites_count"], 3)
            self.assertEqual(usage.json()["estimated_ai_credits_used"], 0.0)

            out = client.post("/api/v1/auth/logout")
            self.assertEqual(out.status_code, 200)
            self.assertEqual(client.get("/api/v1/websites/dashboard").status_code, 401)
