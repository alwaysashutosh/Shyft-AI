"""Consolidated tests for Phase 5 AI Website Generation Engine."""

import asyncio
from datetime import datetime, timezone
import json
import unittest
from unittest.mock import AsyncMock, MagicMock

import certifi
from fastapi.testclient import TestClient
from pymongo import MongoClient

from app.api.v1.endpoints.websites import get_website_generator_service
from app.core.config import get_settings
from app.database.mongodb import mongodb_manager
from app.main import app
from app.models.business import BUSINESSES_COLLECTION
from app.models.business_profile import BUSINESS_PROFILES_COLLECTION
from app.models.conversation import CONVERSATIONS_COLLECTION
from app.models.website import WEBSITES_COLLECTION
from app.schemas.website import (
    GeminiFaqItem,
    GeminiOfferingCopy,
    GeminiPageSeo,
    GeminiPlannedPage,
    GeminiPlannedSection,
    GeminiWebsiteBundle,
    PageType,
    SectionType,
    ThemePreset,
)
from app.services.gemini_service import GeminiService, GeminiUnavailableError
from app.services.profile_extractor import ProfileExtractorService
from app.services.website_generator import WebsiteGeneratorService
from tests.auth_test_utils import (
    cleanup_test_users_async,
    register_and_authenticate_client,
)


class TestWebsitesAPI(unittest.TestCase):
    """Covers multi-category planning, factual safety, theme tokens, versioning, and errors."""

    def setUp(self) -> None:
        self.created_business_ids: list[str] = []
        self.created_user_ids: list[str] = []
        app.dependency_overrides.clear()

    def tearDown(self) -> None:
        app.dependency_overrides.clear()
        if not self.created_business_ids and not self.created_user_ids:
            return

        async def _cleanup() -> None:
            settings = get_settings()
            if not settings.is_mongodb_configured:
                return
            await mongodb_manager.connect(settings)
            try:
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

    def _seed_confirmed_profile(
        self,
        client: TestClient,
        *,
        name: str,
        category: str,
        collected_information: dict,
        confirm: bool = True,
        goal: str = "get_more_customers",
        phone: str = "+91 98765 43210",
        user_messages: list[str] | None = None,
    ) -> tuple[str, str]:
        if "Authorization" not in client.headers:
            register_and_authenticate_client(client, self.created_user_ids)
        res = client.post(
            "/api/v1/businesses",
            json={
                "business_name": name,
                "category": category,
                "description": f"{name} serves local customers with care and quality in Pune.",
                "location": {"country": "India", "city": "Pune", "address": "Lane 5, Koregaon Park"},
                "primary_goal": goal,
                "contact": {"phone": phone, "email": "owner@example.in", "website": None},
            },
        )
        self.assertEqual(res.status_code, 201, res.text)
        biz_id = res.json()["business_id"]
        self.created_business_ids.append(biz_id)

        now = datetime.now(timezone.utc)
        settings = get_settings()
        client_kwargs = {"tlsCAFile": certifi.where()} if settings.MONGODB_URI.startswith("mongodb+srv://") else {}
        with MongoClient(settings.MONGODB_URI, **client_kwargs) as sync_client:
            sync_client[settings.DATABASE_NAME][CONVERSATIONS_COLLECTION].insert_one(
                {
                    "_id": f"conv_web_{biz_id}",
                    "conversation_id": f"conv_web_{biz_id}",
                    "business_id": biz_id,
                    "business_name": name,
                    "business_category": category,
                    "status": "completed",
                    "current_question": None,
                    "collected_information": collected_information,
                    "covered_topics": list(collected_information.keys()),
                    "follow_up_counts": {},
                    "messages": [
                        {
                            "role": "user",
                            "content": msg,
                            "question_id": f"q_{idx}",
                            "field": None,
                            "timestamp": now.isoformat(),
                        }
                        for idx, msg in enumerate(user_messages or [str(v) for v in collected_information.values()])
                    ],
                    "progress": {
                        "completed_fields": list(collected_information.keys()),
                        "completed_topics": [],
                        "missing_fields": [],
                        "missing_topics": [],
                        "optional_remaining_fields": [],
                        "current_stage": "Completed",
                        "questions_asked": len(collected_information),
                        "max_questions": 8,
                        "percentage": 100,
                    },
                    "completion_message": "Done",
                    "created_at": now,
                    "updated_at": now,
                    "completed_at": now,
                }
            )

        # Extract profile via deterministic fallback (isolated from real Gemini)
        ext_res = client.post(f"/api/v1/profiles/extract/{biz_id}")
        self.assertEqual(ext_res.status_code, 200, ext_res.text)
        profile_doc = ext_res.json()

        if confirm and profile_doc["is_ready_for_generation"]:
            patch_res = client.patch(
                f"/api/v1/profiles/{biz_id}",
                json={"confirm_profile": True},
            )
            self.assertEqual(patch_res.status_code, 200, patch_res.text)
            profile_doc = patch_res.json()

        return biz_id, f"{profile_doc['profile_id']}_v{profile_doc['version']}"

    def _use_deterministic_generator(self) -> None:
        mock_gemini = MagicMock(spec=GeminiService)
        mock_gemini.is_configured = False
        service = WebsiteGeneratorService(
            gemini_service=mock_gemini,
            profile_service=ProfileExtractorService(gemini_service=mock_gemini),
        )
        app.dependency_overrides[get_website_generator_service] = lambda: service

    def test_all_seven_categories_generate_tailored_specifications(self) -> None:
        self._use_deterministic_generator()

        samples = [
            (
                "Spice Garden",
                "restaurant_cafe",
                {
                    "cuisine_and_specialties": "Maharashtrian thalis",
                    "signature_items": "Puran Poli Thali, Solkadhi",
                    "target_customers": "Families",
                    "unique_selling_point": "Fresh stone-ground spices",
                    "dining_and_delivery": "Dine-in, Local delivery",
                    "opening_hours": "11 AM - 10 PM daily",
                },
                "/menu",
                SectionType.MENU.value,
            ),
            (
                "Glow Studio",
                "salon_beauty",
                {
                    "services_offered": "Haircuts, Bridal Makeup",
                    "target_audience": "Women, Bridal",
                    "appointment_process": "Call or WhatsApp",
                    "salon_experience": "Private bridal suite",
                    "pricing_information": "Starting prices shown",
                },
                "/services",
                SectionType.SERVICES.value,
            ),
            (
                "Arogya Clinic",
                "healthcare_clinic",
                {
                    "medical_specialties": "Dentistry",
                    "services_offered": "Checkup, Root Canal",
                    "doctor_information": "Dr. Meera Kulkarni, MDS",
                    "patient_audience": "Families",
                    "unique_selling_point": "Pain-free gentle care",
                    "appointment_process": "Call reception",
                },
                "/doctors",
                SectionType.TEAM.value,
            ),
            (
                "Kala Crafts",
                "retail_shop",
                {
                    "product_categories": "Handloom sarees",
                    "main_products": "Paithani Saree",
                    "target_customers": "Festive buyers",
                    "shopping_or_inquiry_process": "WhatsApp order",
                    "unique_selling_point": "Direct from weavers",
                },
                "/products",
                SectionType.PRODUCTS.value,
            ),
            (
                "Kora Advisors",
                "consultancy_agency",
                {
                    "areas_of_expertise": "Tax & GST Advisory",
                    "services_offered": "GST Filing, Compliance Audits",
                    "target_clients": "Small businesses and retailers",
                    "business_differentiation": "Dedicated CA partner per client",
                    "consultation_process": "Book an introductory call",
                },
                "/services",
                SectionType.SERVICES.value,
            ),
            (
                "BrightMinds Academy",
                "education_coaching",
                {
                    "courses_and_subjects": "Mathematics, Physics",
                    "target_students": "Class 10 to 12 students",
                    "teaching_format": "Small in-person batches",
                    "enrollment_process": "Book a free demo class",
                    "main_differentiator": "Weekly concept tests and mentoring",
                },
                "/courses",
                SectionType.SERVICES.value,
            ),
            (
                "FixIt Services",
                "other",
                {
                    "business_offering": "Plumbing, Electrical maintenance",
                    "target_audience": "Housing societies",
                    "unique_selling_point": "Transparent itemized estimates",
                    "business_workflow": "Call for a quote",
                },
                "/about",
                SectionType.ABOUT.value,
            ),
        ]

        with TestClient(app) as client:
            for name, cat, collected, expected_slug, expected_section_type in samples:
                biz_id, profile_ver_id = self._seed_confirmed_profile(
                    client,
                    name=name,
                    category=cat,
                    collected_information=collected,
                )

                gen_res = client.post("/api/v1/websites/generate", json={"business_id": biz_id})
                self.assertEqual(gen_res.status_code, 200, gen_res.text)
                web = gen_res.json()

                self.assertTrue(web["website_id"].startswith("web_"))
                self.assertEqual(web["profile_version_id"], profile_ver_id)
                self.assertEqual(web["generation_status"], "generated")
                self.assertEqual(web["version"], 1)

                slugs = [p["slug"] for p in web["pages"]]
                self.assertIn("/", slugs)
                self.assertIn(expected_slug, slugs)

                all_types = {s["type"] for p in web["pages"] for s in p["sections"]}
                self.assertIn(expected_section_type, all_types)
                self.assertNotIn(SectionType.TESTIMONIALS.value, all_types)
                self.assertNotIn(SectionType.GALLERY.value, all_types)

                # Theme tokens valid hex
                self.assertRegex(web["theme"]["palette"]["primary"], r"^#[0-9A-Fa-f]{6}$")
                self.assertRegex(web["theme"]["palette"]["background"], r"^#[0-9A-Fa-f]{6}$")

    def test_unready_unconfirmed_and_conflicted_profiles_block_generation(self) -> None:
        self._use_deterministic_generator()

        with TestClient(app) as client:
            # 1. Incomplete profile -> 409 PROFILE_NOT_READY
            incomplete_biz, _ = self._seed_confirmed_profile(
                client,
                name="Incomplete Shop",
                category="retail_shop",
                collected_information={"product_categories": "Books"},
                confirm=False,
            )
            r1 = client.post("/api/v1/websites/generate", json={"business_id": incomplete_biz})
            self.assertEqual(r1.status_code, 409)
            self.assertEqual(r1.json()["error"]["code"], "PROFILE_NOT_READY")

            # 2. Unresolved conflict -> 409 PROFILE_NOT_READY
            conflicted_biz, _ = self._seed_confirmed_profile(
                client,
                name="Conflict Clinic",
                category="healthcare_clinic",
                phone="9876543210",
                collected_information={
                    "medical_specialties": "General Medicine",
                    "services_offered": "Consultations",
                    "patient_audience": "Families",
                    "unique_selling_point": "Quick care",
                    "appointment_process": "Call 9123456780",
                },
                user_messages=["General Medicine", "Call 9123456780"],
                confirm=False,
            )
            r2 = client.post("/api/v1/websites/generate", json={"business_id": conflicted_biz})
            self.assertEqual(r2.status_code, 409)
            self.assertEqual(r2.json()["error"]["code"], "PROFILE_NOT_READY")

            # 3. Ready but unconfirmed -> 409 PROFILE_NOT_CONFIRMED
            unconfirmed_biz, _ = self._seed_confirmed_profile(
                client,
                name="Unconfirmed Cafe",
                category="restaurant_cafe",
                collected_information={
                    "cuisine_and_specialties": "South Indian",
                    "signature_items": "Masala Dosa",
                    "target_customers": "Families",
                    "unique_selling_point": "Stone-ground batter",
                    "dining_and_delivery": "Dine-in",
                },
                confirm=False,
            )
            r3 = client.post("/api/v1/websites/generate", json={"business_id": unconfirmed_biz})
            self.assertEqual(r3.status_code, 409)
            self.assertEqual(r3.json()["error"]["code"], "PROFILE_NOT_CONFIRMED")

    def test_hallucination_guard_xss_stripping_and_disallowed_sections(self) -> None:
        mock_gemini = MagicMock(spec=GeminiService)
        mock_gemini.is_configured = True
        mock_gemini.generate_structured_json = AsyncMock(
            return_value=GeminiWebsiteBundle(
                recommended_theme_preset=ThemePreset.ELEGANT_PREMIUM,
                pages=[
                    GeminiPlannedPage(
                        page_type=PageType.HOME,
                        title="Home",
                        slug="/",
                        navigation_label="Home",
                        sections=[
                            GeminiPlannedSection(type=SectionType.HERO, title="Welcome", purpose="Hero"),
                            # Disallowed unsupported sections must be stripped by WebsitePlanner
                            GeminiPlannedSection(type=SectionType.TESTIMONIALS, title="Reviews", purpose="Fake"),
                            GeminiPlannedSection(type=SectionType.GALLERY, title="Photos", purpose="Fake"),
                            GeminiPlannedSection(type=SectionType.TEAM, title="Doctors", purpose="No team info"),
                            GeminiPlannedSection(type=SectionType.PRICING, title="Rates", purpose="No pricing"),
                            GeminiPlannedSection(type=SectionType.SERVICES, title="Services", purpose="Offerings"),
                        ],
                    )
                ],
                hero_heading="Award-winning 5-star Salon <script>alert(1)</script>",
                hero_description="Call 9999999999 or visit https://fake-salon.com for ₹999 offers!",
                primary_cta_label="Book Now",
                about_heading="Established in 1995 with 25 years of experience",
                about_story="Email fake@salon.com for details.",
                differentiator_highlights=["Calm environment"],
                offering_descriptions=[
                    GeminiOfferingCopy(name="Haircuts", short_description="Tailored cuts for ₹500"),
                ],
                faqs=[
                    GeminiFaqItem(
                        question="What are your hours?",
                        answer="We are open 9 AM to 9 PM daily or call 8888888888.",
                    )
                ],
                cta_heading="Visit Us",
                cta_description="Book today!",
                contact_intro="Write to hidden@other.com",
                footer_tagline="Serving Pune",
                page_seo=[
                    GeminiPageSeo(
                        slug="/",
                        seo_title="Award-winning #1 Salon",
                        seo_description="5-star rated beauty salon",
                    )
                ],
            )
        )
        service = WebsiteGeneratorService(
            gemini_service=mock_gemini,
            profile_service=ProfileExtractorService(gemini_service=mock_gemini),
        )
        app.dependency_overrides[get_website_generator_service] = lambda: service

        with TestClient(app) as client:
            biz_id, _ = self._seed_confirmed_profile(
                client,
                name="Serene Cuts",
                category="salon_beauty",
                collected_information={
                    "services_offered": "Haircuts",
                    "target_audience": "Unisex",
                    "appointment_process": "Call or WhatsApp",
                    "salon_experience": "Calm environment",
                },
            )

            res = client.post("/api/v1/websites/generate", json={"business_id": biz_id})
            self.assertEqual(res.status_code, 200, res.text)
            web = res.json()
            serialized = json.dumps(web)

            # Unsupported sections were rejected
            all_types = {s["type"] for p in web["pages"] for s in p["sections"]}
            self.assertNotIn(SectionType.TESTIMONIALS.value, all_types)
            self.assertNotIn(SectionType.GALLERY.value, all_types)
            self.assertNotIn(SectionType.TEAM.value, all_types)
            self.assertNotIn(SectionType.PRICING.value, all_types)

            # XSS & hallucinated phones/emails/urls/prices/awards/years were blocked
            for forbidden in (
                "<script",
                "9999999999",
                "8888888888",
                "fake@salon.com",
                "hidden@other.com",
                "https://fake-salon.com",
                "₹999",
                "₹500",
                "Award-winning",
                "Established in 1995",
            ):
                self.assertNotIn(forbidden, serialized)

    def test_gemini_failure_fallback_idempotency_and_regeneration_versioning(self) -> None:
        mock_gemini = MagicMock(spec=GeminiService)
        mock_gemini.is_configured = True
        mock_gemini.generate_structured_json = AsyncMock(
            side_effect=GeminiUnavailableError("Malformed JSON after retries")
        )
        service = WebsiteGeneratorService(
            gemini_service=mock_gemini,
            profile_service=ProfileExtractorService(gemini_service=mock_gemini),
        )
        app.dependency_overrides[get_website_generator_service] = lambda: service

        with TestClient(app) as client:
            biz_id, profile_v1_id = self._seed_confirmed_profile(
                client,
                name="Lotus Yoga",
                category="other",
                collected_information={
                    "business_offering": "Hatha Yoga, Meditation",
                    "target_audience": "Working professionals",
                    "unique_selling_point": "Small 8-person batches",
                    "business_workflow": "Call to join a trial",
                },
            )

            # First /generate -> v1 with deterministic fallback
            g1 = client.post("/api/v1/websites/generate", json={"business_id": biz_id})
            self.assertEqual(g1.status_code, 200, g1.text)
            w1 = g1.json()
            self.assertEqual(w1["version"], 1)
            self.assertEqual(w1["generation_metadata"]["generation_method"], "deterministic_fallback")
            self.assertEqual(w1["profile_version_id"], profile_v1_id)

            # Repeated /generate for same profile version -> returns existing v1 (idempotent)
            g2 = client.post("/api/v1/websites/generate", json={"business_id": biz_id})
            self.assertEqual(g2.status_code, 200)
            self.assertEqual(g2.json()["website_id"], w1["website_id"])
            self.assertEqual(g2.json()["version"], 1)

            # Regenerate with new theme preference -> creates v2 preserving v1
            regen = client.post(
                f"/api/v1/websites/{w1['website_id']}/regenerate",
                json={"preferences": {"preferred_theme_preset": "natural_organic"}},
            )
            self.assertEqual(regen.status_code, 200, regen.text)
            w2 = regen.json()
            self.assertEqual(w2["website_id"], w1["website_id"])
            self.assertEqual(w2["version"], 2)
            self.assertEqual(w2["theme"]["preset"], "natural_organic")

            # v1 still retrievable
            get_v1 = client.get(f"/api/v1/websites/{w1['website_id']}?version=1")
            self.assertEqual(get_v1.status_code, 200)
            self.assertEqual(get_v1.json()["version"], 1)

            # Business list returns latest v2 and both versions
            list_res = client.get(f"/api/v1/websites/business/{biz_id}")
            self.assertEqual(list_res.status_code, 200)
            self.assertEqual(list_res.json()["latest_website"]["version"], 2)
            self.assertEqual(len(list_res.json()["versions"]), 2)

    def test_real_gemini_website_generation_when_api_key_configured(self) -> None:
        settings = get_settings()
        if not settings.is_gemini_configured:
            self.skipTest("GEMINI_API_KEY is not configured in backend/.env")

        with TestClient(app) as client:
            biz_id, _ = self._seed_confirmed_profile(
                client,
                name="Verbena Bakery",
                category="restaurant_cafe",
                collected_information={
                    "cuisine_and_specialties": "Sourdough bakery and cafe",
                    "signature_items": "Country Sourdough, Almond Croissant",
                    "target_customers": "Neighborhood families",
                    "unique_selling_point": "Slow 24-hour fermentation",
                    "dining_and_delivery": "Dine-in, Takeaway",
                },
            )
            res = client.post("/api/v1/websites/generate", json={"business_id": biz_id})
            self.assertEqual(res.status_code, 200, res.text)
            self.assertEqual(res.json()["generation_metadata"]["generation_method"], "gemini")


if __name__ == "__main__":
    unittest.main()
