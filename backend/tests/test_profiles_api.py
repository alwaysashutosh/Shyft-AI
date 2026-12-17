"""Consolidated integration and unit tests for Phase 4 Business Profile Extraction."""

import asyncio
from datetime import datetime, timezone
import unittest
from unittest.mock import AsyncMock, MagicMock

import certifi
from fastapi.testclient import TestClient
from pymongo import MongoClient

from app.api.v1.endpoints.profiles import get_profile_extractor_service
from app.core.config import get_settings
from app.database.mongodb import mongodb_manager
from app.main import app
from app.models.business import BUSINESSES_COLLECTION
from app.models.business_profile import BUSINESS_PROFILES_COLLECTION
from app.models.conversation import CONVERSATIONS_COLLECTION
from app.schemas.business import (
    BusinessCategory,
    BusinessContact,
    BusinessGoal,
    BusinessLocation,
    BusinessResponse,
    OnboardingStatus,
)
from app.schemas.business_profile import (
    FactSource,
    GeminiExtractedOffering,
    GeminiProfileExtraction,
    VerificationStatus,
)
from app.services.gemini_service import GeminiService, GeminiUnavailableError
from app.services.profile_extractor import ProfileExtractorService
from app.services.profile_merger import ProfileMerger
from app.services.profile_normalizer import ProfileNormalizer
from tests.auth_test_utils import (
    cleanup_test_users_async,
    register_and_authenticate_client,
)


def _business_payload(name: str, category: str, phone: str = "+91 98765 43210") -> dict:
    return {
        "business_name": name,
        "category": category,
        "description": f"{name} is a well-loved local business serving customers in Pune.",
        "location": {"country": "India", "city": "Pune", "address": "Lane 4, Koregaon Park"},
        "primary_goal": "get_more_customers",
        "contact": {
            "phone": phone,
            "email": "owner@example.in",
            "website": None,
        },
    }


class TestProfilesAPI(unittest.TestCase):
    """Verify profile extraction, provenance, conflict handling, versioning, and completeness."""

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
                    await mongodb_manager.get_collection(BUSINESS_PROFILES_COLLECTION).delete_many(
                        {"business_id": {"$in": self.created_business_ids}}
                    )
                    await mongodb_manager.get_collection(CONVERSATIONS_COLLECTION).delete_many(
                        {"business_id": {"$in": self.created_business_ids}}
                    )
                    await mongodb_manager.get_collection(BUSINESSES_COLLECTION).delete_many(
                        {"business_id": {"$in": self.created_business_ids}}
                    )
                await cleanup_test_users_async(mongodb_manager, self.created_user_ids)
            finally:
                await mongodb_manager.close()

        asyncio.run(_cleanup())

    def _seed_business_and_discovery(
        self,
        client: TestClient,
        *,
        name: str,
        category: str,
        collected_information: dict,
        user_messages: list[str] | None = None,
        status: str = "completed",
        phone: str = "+91 98765 43210",
    ) -> str:
        if "Authorization" not in client.headers:
            register_and_authenticate_client(client, self.created_user_ids)
        res = client.post(
            "/api/v1/businesses",
            json=_business_payload(name, category, phone=phone),
        )
        self.assertEqual(res.status_code, 201, res.text)
        biz_id = res.json()["business_id"]
        self.created_business_ids.append(biz_id)

        now = datetime.now(timezone.utc)
        messages = [
            {
                "role": "user",
                "content": text,
                "question_id": f"q_{idx}",
                "field": None,
                "timestamp": now.isoformat(),
            }
            for idx, text in enumerate(user_messages or [str(v) for v in collected_information.values()])
        ]

        settings = get_settings()
        client_kwargs = {}
        if settings.MONGODB_URI.startswith("mongodb+srv://"):
            client_kwargs["tlsCAFile"] = certifi.where()

        with MongoClient(settings.MONGODB_URI, **client_kwargs) as sync_client:
            sync_client[settings.DATABASE_NAME][CONVERSATIONS_COLLECTION].insert_one(
                {
                    "_id": f"conv_test_{biz_id}",
                    "conversation_id": f"conv_test_{biz_id}",
                    "business_id": biz_id,
                    "business_name": name,
                    "business_category": category,
                    "status": status,
                    "current_question": None,
                    "collected_information": collected_information,
                    "covered_topics": list(collected_information.keys()),
                    "follow_up_counts": {},
                    "messages": messages,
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
        return biz_id

    def test_category_extractions_and_optional_fields_do_not_block_readiness(self) -> None:
        mock_gemini = MagicMock(spec=GeminiService)
        mock_gemini.is_configured = False
        app.dependency_overrides[get_profile_extractor_service] = lambda: ProfileExtractorService(
            gemini_service=mock_gemini
        )

        category_samples = [
            (
                "Spice Garden",
                "restaurant_cafe",
                {
                    "cuisine_and_specialties": "Maharashtrian and North Indian thalis",
                    "signature_items": "Puran Poli Thali, Mutton Bhakri, Solkadhi",
                    "target_customers": "Families, Working professionals",
                    "unique_selling_point": "Freshly ground spices with zero preservatives",
                    "dining_and_delivery": "Dine-in seating, Local delivery",
                },
                ("cuisine", "dining_options"),
            ),
            (
                "Glow Studio",
                "salon_beauty",
                {
                    "services_offered": "Haircuts, Bridal makeup, Keratin treatment",
                    "target_audience": "Women, Bridal occasions",
                    "appointment_process": "Call or WhatsApp",
                    "salon_experience": "Calm studio with certified stylists",
                },
                ("beauty_services", "appointment_process"),
            ),
            (
                "Arogya Clinic",
                "healthcare_clinic",
                {
                    "medical_specialties": "General Dentistry, Root Canal Care",
                    "services_offered": "Dental checkup, Scaling, Root canal",
                    "doctor_information": "Dr. Meera Kulkarni, 12 years experience",
                    "patient_audience": "Families & general patients, Senior citizens",
                    "unique_selling_point": "Gentle pain-free dental procedures with transparent care",
                    "appointment_process": "Request a time slot on the website",
                },
                ("medical_specialties", "appointment_process"),
            ),
            (
                "Kala Crafts",
                "retail_shop",
                {
                    "product_categories": "Handloom sarees, Brass decor",
                    "main_products": "Paithani Saree, Handcrafted Diya Set",
                    "target_customers": "Home shoppers and festive buyers",
                    "shopping_or_inquiry_process": "WhatsApp or phone order",
                    "unique_selling_point": "Direct from Maharashtra weavers",
                },
                ("product_categories", "shopping_and_inquiry_methods"),
            ),
            (
                "FixIt Home Care",
                "other",
                {
                    "business_offering": "Plumbing, Electrical repairs",
                    "target_audience": "Apartment residents and societies",
                    "unique_selling_point": "Same-day arrival with transparent rates",
                    "business_workflow": "Call or WhatsApp for a quote",
                },
                ("core_offerings",),
            ),
        ]

        with TestClient(app) as client:
            for name, cat, collected, required_ind_keys in category_samples:
                biz_id = self._seed_business_and_discovery(
                    client,
                    name=name,
                    category=cat,
                    collected_information=collected,
                )

                ext_res = client.post(f"/api/v1/profiles/extract/{biz_id}")
                self.assertEqual(ext_res.status_code, 200, ext_res.text)
                body = ext_res.json()

                self.assertEqual(body["version"], 1)
                self.assertTrue(body["is_ready_for_generation"], body)
                self.assertEqual(body["completeness"]["missing_required_fields"], [])
                # Optional fields like tagline/opening_hours may be missing without blocking readiness
                self.assertGreater(len(body["completeness"]["missing_optional_fields"]), 0)

                # Provenance check
                self.assertEqual(body["profile"]["identity"]["business_name"]["source"], "onboarding")
                self.assertEqual(
                    body["profile"]["audience"]["target_customer_groups"]["source"],
                    "discovery_answer",
                )
                for key in required_ind_keys:
                    self.assertIn(key, body["profile"]["industry_specific"])

                # Completeness endpoint check
                comp_res = client.get(f"/api/v1/profiles/{biz_id}/completeness")
                self.assertEqual(comp_res.status_code, 200)
                self.assertTrue(comp_res.json()["is_ready_for_generation"])

    def test_no_hallucinated_offerings_or_facts_and_mocked_gemini_grounding(self) -> None:
        mock_gemini = MagicMock(spec=GeminiService)
        mock_gemini.is_configured = True
        mock_gemini.generate_structured_json = AsyncMock(
            return_value=GeminiProfileExtraction(
                tagline="Artisan Bakes Every Day",  # NOT in owner text -> should NOT pass grounding
                year_established=1998,  # NOT in owner text -> should be stripped
                offerings=[
                    GeminiExtractedOffering(
                        name="Sourdough Loaf",  # Grounded in owner text
                        offering_type="product",
                        description="Daily fermented sourdough",
                    ),
                    GeminiExtractedOffering(
                        name="Invented Truffle Cake",  # NOT in owner text -> must be rejected!
                        offering_type="product",
                        pricing="$99",
                    ),
                ],
                customer_needs=["Fresh daily bread"],
                brand_positioning="Neighborhood artisan bakery",
            )
        )
        app.dependency_overrides[get_profile_extractor_service] = lambda: ProfileExtractorService(
            gemini_service=mock_gemini
        )

        with TestClient(app) as client:
            biz_id = self._seed_business_and_discovery(
                client,
                name="Crust & Crumb",
                category="restaurant_cafe",
                collected_information={
                    "cuisine_and_specialties": "Artisan bakery",
                    "signature_items": "Sourdough Loaf, Almond Croissant",
                    "target_customers": "Local families",
                    "unique_selling_point": "Slow 24-hour fermentation",
                    "dining_and_delivery": "Takeaway, Dine-in",
                },
            )

            res = client.post(f"/api/v1/profiles/extract/{biz_id}")
            self.assertEqual(res.status_code, 200, res.text)
            data = res.json()

            self.assertEqual(data["source_metadata"]["extraction_method"], "gemini")
            self.assertIsNone(data["profile"]["identity"]["year_established"])
            self.assertIsNone(data["profile"]["identity"]["tagline"])

            product_names = [p["name"] for p in data["profile"]["offerings"]["products"]]
            self.assertIn("Sourdough Loaf", product_names)
            self.assertNotIn("Invented Truffle Cake", product_names)

            # Inferred brand_positioning is clearly labeled inferred & unverified
            self.assertEqual(
                data["profile"]["unique_selling_proposition"]["brand_positioning"]["source"],
                "inferred",
            )
            self.assertEqual(
                data["profile"]["unique_selling_proposition"]["brand_positioning"]["verification_status"],
                "unverified",
            )

    def test_conflict_detection_blocks_readiness_and_owner_resolution_creates_new_version(self) -> None:
        mock_gemini = MagicMock(spec=GeminiService)
        mock_gemini.is_configured = True
        mock_gemini.generate_structured_json = AsyncMock(
            side_effect=GeminiUnavailableError("Simulated failure")
        )
        app.dependency_overrides[get_profile_extractor_service] = lambda: ProfileExtractorService(
            gemini_service=mock_gemini
        )

        with TestClient(app) as client:
            biz_id = self._seed_business_and_discovery(
                client,
                name="Metro Diagnostics",
                category="healthcare_clinic",
                phone="9876543210",
                collected_information={
                    "medical_specialties": "Pathology & Blood Tests",
                    "services_offered": "Full Body Checkup, Thyroid Panel",
                    "appointment_process": "Call us on 9123456780 for home sample pickup",
                },
                user_messages=[
                    "Pathology & Blood Tests",
                    "Full Body Checkup, Thyroid Panel",
                    "Call us on 9123456780 for home sample pickup",
                ],
            )

            # Extract v1 -> fallback works, conflict detected on phone, missing_required includes USP & target_customers
            ext_res = client.post(f"/api/v1/profiles/extract/{biz_id}")
            self.assertEqual(ext_res.status_code, 200, ext_res.text)
            v1 = ext_res.json()

            self.assertEqual(v1["version"], 1)
            self.assertEqual(v1["source_metadata"]["extraction_method"], "deterministic_fallback")
            self.assertFalse(v1["is_ready_for_generation"])
            self.assertEqual(v1["profile"]["contact"]["phone"]["value"], "9876543210")
            self.assertEqual(v1["profile"]["contact"]["phone"]["verification_status"], "conflicted")
            self.assertEqual(len(v1["conflicts"]), 1)
            conflict = v1["conflicts"][0]
            self.assertEqual(conflict["field_path"], "contact.phone")
            self.assertEqual(conflict["discovery_value"], "9123456780")
            self.assertEqual(conflict["status"], "unresolved")

            # Resolve conflict + fill missing required fields via PATCH -> creates v2
            patch_res = client.patch(
                f"/api/v1/profiles/{biz_id}",
                json={
                    "conflict_resolutions": [
                        {
                            "conflict_id": conflict["conflict_id"],
                            "resolution_choice": "discovery",
                        }
                    ],
                    "target_customer_groups": ["Families", "Senior citizens"],
                    "main_differentiators": ["Same-day digital reports and home collection"],
                    "confirm_profile": True,
                },
            )
            self.assertEqual(patch_res.status_code, 200, patch_res.text)
            v2 = patch_res.json()

            self.assertEqual(v2["version"], 2)
            self.assertTrue(v2["is_ready_for_generation"])
            self.assertTrue(v2["is_confirmed"])
            self.assertEqual(v2["profile"]["contact"]["phone"]["value"], "9123456780")
            self.assertEqual(
                v2["profile"]["contact"]["phone"]["verification_status"],
                "owner_confirmed",
            )
            self.assertEqual(v2["conflicts"][0]["status"], "resolved")

            # Confirm v1 is still preserved in MongoDB alongside v2
            get_v1 = client.get(f"/api/v1/profiles/{biz_id}?version=1")
            self.assertEqual(get_v1.status_code, 200)
            self.assertEqual(get_v1.json()["version"], 1)
            self.assertEqual(get_v1.json()["profile"]["contact"]["phone"]["value"], "9876543210")

            get_latest = client.get(f"/api/v1/profiles/{biz_id}")
            self.assertEqual(get_latest.status_code, 200)
            self.assertEqual(get_latest.json()["version"], 2)

    def test_real_gemini_profile_extraction_when_api_key_configured(self) -> None:
        settings = get_settings()
        if not settings.is_gemini_configured:
            self.skipTest("GEMINI_API_KEY is not configured in backend/.env")

        with TestClient(app) as client:
            biz_id = self._seed_business_and_discovery(
                client,
                name="Lotus Yoga Studio",
                category="other",
                collected_information={
                    "business_offering": "Morning Hatha Yoga, Prenatal Yoga",
                    "target_audience": "Working professionals and expecting mothers",
                    "unique_selling_point": "Small 8-person batches with certified teachers",
                    "business_workflow": "Book a trial session online or call",
                },
            )
            res = client.post(f"/api/v1/profiles/extract/{biz_id}")
            self.assertEqual(res.status_code, 200, res.text)
            self.assertEqual(res.json()["source_metadata"]["extraction_method"], "gemini")


class TestOfferingNormalizationBounds(unittest.TestCase):
    """Regression unit tests ensuring long categories and offering names never fail OfferingItem validation."""

    def test_long_cuisine_category_and_offering_name_are_safely_bounded(self) -> None:
        long_cuisine = (
            "Artisanal Neapolitan wood-fired sourdough pizzas, handmade pasta, "
            "seasonal antipasti, single-origin espresso, and decadent pastry classics"
        )
        long_item_name = "Ultra-long signature platter " + ("with house-made sauces " * 10)

        items = ProfileNormalizer.normalize_offerings(
            [long_item_name, "Espresso"],
            source=FactSource.DISCOVERY_ANSWER,
            verification_status=VerificationStatus.VERIFIED,
            default_category=long_cuisine,
        )
        self.assertEqual(len(items), 2)
        for item in items:
            self.assertLessEqual(len(item.name), 160)
            self.assertIsNotNone(item.category)
            self.assertLessEqual(len(item.category or ""), 100)

        list_cat_items = ProfileNormalizer.normalize_offerings(
            ["Masala Dosa"],
            source=FactSource.DISCOVERY_ANSWER,
            verification_status=VerificationStatus.VERIFIED,
            default_category=["South Indian", "Filter Coffee", "Artisanal Breakfast Specialties & Savory Snacks"],
        )
        self.assertEqual(len(list_cat_items), 1)
        self.assertLessEqual(len(list_cat_items[0].category or ""), 100)

    def test_profile_merger_handles_long_restaurant_cuisine_and_specialties(self) -> None:
        now = datetime.now(timezone.utc)
        business = BusinessResponse(
            business_id="biz_norm_1",
            owner_user_id="usr_1",
            business_name="Verve Bistro",
            category=BusinessCategory.RESTAURANT_CAFE,
            description="Contemporary neighborhood bistro serving wood-fired dishes and coffee.",
            location=BusinessLocation(country="India", city="Bengaluru", address="Indiranagar"),
            primary_goal=BusinessGoal.GET_MORE_CUSTOMERS,
            contact=BusinessContact(phone="+91 98765 43210", email="hello@verve.in", website=None),
            onboarding_status=OnboardingStatus.COMPLETED,
            created_at=now,
            updated_at=now,
        )
        long_cuisine = (
            "Mediterranean & Continental cuisine featuring stone-baked sourdough flatbreads, "
            "slow-roasted herbs, seasonal salads, and specialty coffee"
        )
        profile, _conflicts = ProfileMerger.merge(
            business=business,
            collected_information={
                "cuisine_and_specialties": long_cuisine,
                "signature_items": "Wood-Fired Margherita, Truffle Mushroom Flatbread",
            },
            messages=[
                {"role": "user", "content": long_cuisine},
                {"role": "user", "content": "Wood-Fired Margherita, Truffle Mushroom Flatbread"},
            ],
            gemini_extraction=None,
        )
        self.assertEqual(len(profile.offerings.products), 2)
        for product in profile.offerings.products:
            self.assertLessEqual(len(product.category or ""), 100)


if __name__ == "__main__":
    unittest.main()
