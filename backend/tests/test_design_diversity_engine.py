"""Consolidated tests for Track B1: Design Diversity Engine & Backward Compatibility."""

import asyncio
from datetime import datetime, timezone
import unittest
from unittest.mock import AsyncMock, MagicMock

import certifi
from fastapi.testclient import TestClient
from pydantic import ValidationError
from pymongo import MongoClient

from app.api.v1.endpoints.profiles import get_profile_extractor_service
from app.api.v1.endpoints.websites import get_website_generator_service
from app.core.config import get_settings
from app.database.mongodb import mongodb_manager
from app.main import app
from app.models.business import BUSINESSES_COLLECTION
from app.models.business_profile import BUSINESS_PROFILES_COLLECTION
from app.models.conversation import CONVERSATIONS_COLLECTION
from app.models.publishing import (
    PUBLISHED_SITES_COLLECTION,
    WEBSITE_PUBLICATIONS_COLLECTION,
)
from app.models.website import WEBSITES_COLLECTION, serialize_website_document
from app.schemas.publishing import PublicSiteResponse
from app.schemas.website import (
    DesignDirection,
    GeminiPlannedPage,
    GeminiPlannedSection,
    GeminiWebsiteBundle,
    HeroComposition,
    MotionProfile,
    NavigationConfig,
    PageType,
    SectionLayoutConfig,
    SectionType,
    ThemeConfig,
    ThemeFontSizes,
    ThemePalette,
    ThemePreset,
    ThemeTypography,
    TypographyPairingId,
    WebsitePage,
    WebsiteSection,
)
from app.services.design_system import (
    DESIGN_DIRECTIONS,
    SECTION_ALLOWED_VARIANTS,
    TYPOGRAPHY_PAIRINGS,
    DesignDecisionEngine,
)
from app.services.gemini_service import GeminiService
from app.services.profile_extractor import ProfileExtractorService
from app.services.website_generator import WebsiteGeneratorService
from app.services.website_validator import WebsiteValidator
from tests.auth_test_utils import (
    cleanup_test_users_async,
    register_and_authenticate_client,
)


class TestDesignDiversityEngine(unittest.TestCase):
    """Covers schema enums, typography pairings, same-category diversity, AI validation, and legacy compatibility."""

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
                        PUBLISHED_SITES_COLLECTION,
                        WEBSITE_PUBLICATIONS_COLLECTION,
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

    def _seed_business_and_confirm_profile(
        self,
        client: TestClient,
        *,
        name: str,
        category: str,
        description: str,
        goal: str,
        collected_information: dict,
    ) -> str:
        if "Authorization" not in client.headers:
            register_and_authenticate_client(client, self.created_user_ids)
        res = client.post(
            "/api/v1/businesses",
            json={
                "business_name": name,
                "category": category,
                "description": description,
                "location": {"country": "India", "city": "Bengaluru", "address": "12th Main Indiranagar"},
                "primary_goal": goal,
                "contact": {"phone": "+91 98765 11223", "email": "hello@example.in", "website": None},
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
                    "_id": f"conv_b1_{biz_id}",
                    "conversation_id": f"conv_b1_{biz_id}",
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
                            "content": str(v),
                            "question_id": f"q_{k}",
                            "field": k,
                            "timestamp": now.isoformat(),
                        }
                        for k, v in collected_information.items()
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

        ext_res = client.post(f"/api/v1/profiles/extract/{biz_id}")
        self.assertEqual(ext_res.status_code, 200, ext_res.text)
        patch_res = client.patch(f"/api/v1/profiles/{biz_id}", json={"confirm_profile": True})
        self.assertEqual(patch_res.status_code, 200, patch_res.text)
        return biz_id

    # ------------------------------------------------------------------
    # Unit & schema validation tests (zero DB/Gemini cost)
    # ------------------------------------------------------------------

    def test_design_enums_and_registries_complete(self) -> None:
        self.assertEqual(len(DesignDirection), 8)
        self.assertEqual(len(HeroComposition), 5)
        self.assertEqual(len(MotionProfile), 4)
        self.assertGreaterEqual(len(TYPOGRAPHY_PAIRINGS), 7)

        for direction in DesignDirection:
            spec = DESIGN_DIRECTIONS[direction]
            self.assertEqual(spec.direction, direction)
            self.assertTrue(spec.visual_hierarchy)
            self.assertTrue(spec.image_treatment)
            self.assertTrue(spec.appropriate_categories)
            self.assertIn(spec.default_pairing, TYPOGRAPHY_PAIRINGS)

        for pairing in TYPOGRAPHY_PAIRINGS.values():
            self.assertTrue(pairing.heading_weights)
            self.assertTrue(pairing.body_weights)
            self.assertTrue(pairing.heading_fallback)
            self.assertTrue(pairing.body_fallback)
            self.assertTrue(pairing.suitable_directions)

    def test_section_layout_variant_schema_and_validator_guards(self) -> None:
        # Reject unknown arbitrary layout variant at Pydantic validation layer
        with self.assertRaises(ValidationError):
            SectionLayoutConfig(variant="arbitrary_css_grid")

        # Compatible variants pass
        for sec_type, variants in SECTION_ALLOWED_VARIANTS.items():
            for var in variants:
                cfg = SectionLayoutConfig(variant=var)
                self.assertEqual(cfg.variant, var)

    def test_legacy_draft_and_published_snapshot_backward_compatibility(self) -> None:
        now = datetime.now(timezone.utc)
        # Legacy Phase 5/8 MongoDB doc lacking design_direction, hero_composition, motion_profile, design_summary
        legacy_doc = {
            "_id": "web_legacy_001_v1",
            "website_id": "web_legacy_001",
            "business_id": "biz_legacy_001",
            "profile_id": "prof_legacy_001",
            "profile_version": 1,
            "profile_version_id": "prof_legacy_001_v1",
            "website_name": "Legacy Bakery",
            "website_description": "Artisan bakery running since Phase 5.",
            "generation_status": "generated",
            "version": 1,
            "is_latest": True,
            "pages": [
                {
                    "page_id": "page_home",
                    "title": "Home",
                    "slug": "/",
                    "page_type": "home",
                    "navigation_label": "Home",
                    "seo_title": "Legacy Bakery",
                    "seo_description": "Artisan bakery",
                    "sections": [
                        {
                            "section_id": "sec_hero_0",
                            "type": "hero",
                            "title": "Legacy Bakery",
                            "visibility": True,
                            "ordering": 0,
                            "layout": {"variant": "centered", "columns": 1, "alignment": "center", "padding": "spacious"},
                            "style": {"surface": "default", "emphasis": "high", "show_divider": False},
                            "content": {"headline": "Fresh Bread"},
                        }
                    ],
                }
            ],
            "theme": {
                "preset": "warm_welcoming",
                "preset_label": "Warm & Welcoming",
                "palette": {
                    "primary": "#8C4A2F",
                    "secondary": "#F7EFE6",
                    "accent": "#B86B43",
                    "background": "#FCF9F4",
                    "surface": "#FFFFFF",
                    "text_primary": "#231D18",
                    "text_secondary": "#665C53",
                    "text_on_primary": "#FCF9F4",
                    "border": "#EAE0D5",
                },
                "typography": {
                    "heading_font": "Fraunces",
                    "body_font": "Plus Jakarta Sans",
                    "scale": "editorial",
                    "font_sizes": {"h1": "2.75rem", "h2": "2rem", "h3": "1.375rem", "body": "1rem", "small": "0.875rem"},
                },
                "spacing_scale": "comfortable",
                "border_radius": "lg",
                "button_style": "pill",
                "card_style": "bordered",
                "layout_width": "standard",
                "responsive": {"mobile_columns": 1, "tablet_columns": 2, "desktop_columns": 3, "header_style": "sticky"},
            },
            "navigation": {
                "logo_text": "Legacy Bakery",
                "logo_asset_url": None,
                "items": [{"label": "Home", "slug": "/", "page_id": "page_home"}],
                "cta_label": "Contact",
                "cta_destination": "/",
                "footer_links": [{"label": "Home", "slug": "/", "page_id": "page_home"}],
                "footer_tagline": "Bengaluru",
            },
            "generation_metadata": {
                "generation_method": "gemini",
                "category": "restaurant_cafe",
                "theme_preset": "warm_welcoming",
                "page_count": 1,
                "section_count": 1,
            },
            "created_at": now,
            "updated_at": now,
        }

        hydrated = serialize_website_document(legacy_doc)
        self.assertEqual(hydrated.website_id, "web_legacy_001")
        self.assertIsNotNone(hydrated.generation_metadata.design_summary)
        self.assertEqual(
            hydrated.generation_metadata.design_summary.design_direction,
            DesignDirection.WARM_ARTISAN,
        )
        self.assertEqual(
            hydrated.generation_metadata.design_summary.motion_profile,
            MotionProfile.RESTRAINED,
        )

        # Published snapshot compatibility
        pub_snapshot = PublicSiteResponse(
            slug="legacy-bakery",
            website_name=hydrated.website_name,
            website_description=hydrated.website_description,
            published_version=1,
            published_at=now,
            pages=hydrated.pages,
            theme=hydrated.theme,
            navigation=hydrated.navigation,
            seo={
                "website_name": "Legacy Bakery",
                "website_description": "Artisan bakery",
                "page_title": "Home",
                "seo_title": "Legacy Bakery",
                "seo_description": "Artisan bakery",
            },
        )
        self.assertEqual(pub_snapshot.slug, "legacy-bakery")

    # ------------------------------------------------------------------
    # Same-category diversity, AI validation & non-destructive regen tests
    # ------------------------------------------------------------------

    def test_same_category_diversity_across_multiple_restaurants_and_clinics(self) -> None:
        mock_gemini = MagicMock(spec=GeminiService)
        mock_gemini.is_configured = False
        profile_service = ProfileExtractorService(gemini_service=mock_gemini)
        service = WebsiteGeneratorService(
            gemini_service=mock_gemini,
            profile_service=profile_service,
        )
        app.dependency_overrides[get_profile_extractor_service] = lambda: profile_service
        app.dependency_overrides[get_website_generator_service] = lambda: service

        with TestClient(app) as client:
            # Restaurant A: Cozy heritage sourdough bakery
            b_artisan = self._seed_business_and_confirm_profile(
                client,
                name="Verbena Bakehouse",
                category="restaurant_cafe",
                description="Warm neighborhood sourdough bakery with handmade heirloom country loaves.",
                goal="get_more_customers",
                collected_information={
                    "cuisine_and_specialties": "Heritage sourdough and handmade pastries",
                    "signature_items": "Country Sourdough, Butter Croissant",
                    "target_customers": "Neighborhood families",
                    "unique_selling_point": "24-hour natural fermentation",
                    "dining_and_delivery": "Dine-in, Takeaway",
                },
            )
            # Restaurant B: Sleek urban single-estate espresso roastery
            b_minimal = self._seed_business_and_confirm_profile(
                client,
                name="Kuro Espresso Bar",
                category="restaurant_cafe",
                description="Minimal specialty coffee roastery and pour-over tasting bar.",
                goal="showcase_offerings",
                collected_information={
                    "cuisine_and_specialties": "Single-origin specialty coffee and pour-over",
                    "signature_items": "Hand Pour-Over, Cold Brew Tonic, Espresso Flight, Cortado",
                    "target_customers": "Designers and urban commuters",
                    "unique_selling_point": "Direct-trade light roast micro-lots",
                    "dining_and_delivery": "Minimal espresso counter",
                },
            )
            # Restaurant C: Vibrant gelato & dessert parlour
            b_playful = self._seed_business_and_confirm_profile(
                client,
                name="Scoop Pop Gelateria",
                category="restaurant_cafe",
                description="Playful vibrant dessert shop serving small-batch artisanal gelato and waffles.",
                goal="get_more_customers",
                collected_information={
                    "cuisine_and_specialties": "Fresh gelato, vibrant sundaes, and waffles",
                    "signature_items": "Mango Gelato, Belgian Waffle, Berry Sorbet, Choco Cone",
                    "target_customers": "Families, students, and weekend crowds",
                    "unique_selling_point": "Fruit churned fresh every morning",
                    "dining_and_delivery": "Walk-in, Party boxes",
                },
            )

            w_artisan = client.post("/api/v1/websites/generate", json={"business_id": b_artisan}).json()
            w_minimal = client.post("/api/v1/websites/generate", json={"business_id": b_minimal}).json()
            w_playful = client.post("/api/v1/websites/generate", json={"business_id": b_playful}).json()

            directions = {
                w_artisan["theme"]["design_direction"],
                w_minimal["theme"]["design_direction"],
                w_playful["theme"]["design_direction"],
            }
            self.assertEqual(len(directions), 3, f"Expected 3 distinct directions inside restaurant_cafe, got {directions}")
            self.assertEqual(w_artisan["theme"]["design_direction"], DesignDirection.WARM_ARTISAN.value)
            self.assertEqual(w_minimal["theme"]["design_direction"], DesignDirection.MINIMAL_MODERN.value)
            self.assertEqual(w_playful["theme"]["design_direction"], DesignDirection.PLAYFUL_COLORFUL.value)

            # Structural diversity: hero composition & pairings also diverge
            self.assertNotEqual(
                w_artisan["theme"]["hero_composition"],
                w_playful["theme"]["hero_composition"],
            )
            self.assertNotEqual(
                w_artisan["theme"]["typography"]["pairing_id"],
                w_minimal["theme"]["typography"]["pairing_id"],
            )

            # Healthcare category: Pediatric playful vs Calm gentle dental vs Multispeciality hospital corporate
            c_calm = self._seed_business_and_confirm_profile(
                client,
                name="Arogya Gentle Dental",
                category="healthcare_clinic",
                description="Calm preventive family dental clinic with digital low-radiation imaging.",
                goal="receive_bookings",
                collected_information={
                    "medical_specialties": "Preventive dentistry and orthodontics",
                    "services_offered": "Checkup, Gentle Scaling, Clear Aligners",
                    "patient_audience": "Adults and seniors",
                    "unique_selling_point": "Digital low-radiation imaging and calm visits",
                    "appointment_process": "Book online or call clinic reception",
                },
            )
            c_hospital = self._seed_business_and_confirm_profile(
                client,
                name="Zentra Multispeciality Hospital",
                category="healthcare_clinic",
                description="Diagnostic and surgical hospital providing accredited inpatient and outpatient care.",
                goal="receive_bookings",
                collected_information={
                    "medical_specialties": "Diagnostics, General Surgery, Cardiology",
                    "services_offered": "24x7 Diagnostics, Surgical Wing, Cardiology",
                    "patient_audience": "Patients across Bengaluru",
                    "unique_selling_point": "Accredited multi-speciality diagnostics and surgical wing",
                    "appointment_process": "Central hospital reception desk",
                },
            )

            wc_calm = client.post("/api/v1/websites/generate", json={"business_id": c_calm}).json()
            wc_hosp = client.post("/api/v1/websites/generate", json={"business_id": c_hospital}).json()

            self.assertEqual(wc_calm["theme"]["design_direction"], DesignDirection.CLINICAL_CALM.value)
            self.assertEqual(wc_hosp["theme"]["design_direction"], DesignDirection.PROFESSIONAL_CORPORATE.value)
            self.assertEqual(wc_hosp["theme"]["motion_profile"], MotionProfile.NONE.value)
            self.assertEqual(wc_calm["theme"]["motion_profile"], MotionProfile.RESTRAINED.value)

    def test_gemini_structured_design_decisions_validation_and_regeneration_preservation(self) -> None:
        mock_gemini = MagicMock(spec=GeminiService)
        mock_gemini.is_configured = True
        mock_gemini.generate_structured_json = AsyncMock(
            return_value=GeminiWebsiteBundle(
                design_direction=DesignDirection.EDITORIAL_LUXURY,
                hero_composition=HeroComposition.ASYMMETRIC_SHOWCASE,
                typography_pairing_id=TypographyPairingId.LUXURY_DISPLAY,
                motion_profile=MotionProfile.EDITORIAL,
                design_reasoning="Matched bespoke interior architecture practice to Editorial Luxury with Playfair Display + DM Sans.",
                recommended_theme_preset=ThemePreset.ELEGANT_PREMIUM,
                pages=[
                    GeminiPlannedPage(
                        page_type=PageType.HOME,
                        title="Studio",
                        slug="/",
                        navigation_label="Home",
                        sections=[
                            GeminiPlannedSection(
                                type=SectionType.HERO,
                                title="Kora Architecture",
                                purpose="Hero",
                                layout_variant="asymmetric_showcase",
                            ),
                            GeminiPlannedSection(
                                type=SectionType.SERVICES,
                                title="Disciplines",
                                purpose="Services",
                                layout_variant="editorial_list",
                            ),
                            GeminiPlannedSection(
                                type=SectionType.ABOUT,
                                title="Our Practice",
                                purpose="About",
                                layout_variant="editorial_story",
                            ),
                            GeminiPlannedSection(
                                type=SectionType.CTA,
                                title="Inquire",
                                purpose="CTA",
                                layout_variant="split_card",
                            ),
                            # Invalid layout_variant on footer must be clamped safely to "compact"
                            GeminiPlannedSection(
                                type=SectionType.FOOTER,
                                title="Footer",
                                purpose="Footer",
                                layout_variant="bento",
                            ),
                        ],
                    )
                ],
                hero_heading="Residential spaces anchored in natural material",
                hero_description="Turnkey architecture and bespoke interiors crafted across Bengaluru.",
                primary_cta_label="Request Consultation",
                about_heading="Material honesty in every proportion",
                about_story="We plan natural light, stone, and timber joinery with full site stewardship.",
                differentiator_highlights=["Natural limestone and timber", "Turnkey site execution"],
                offering_descriptions=[],
                faqs=[],
                cta_heading="Discuss your home",
                cta_description="Schedule an introductory studio review.",
                contact_intro="Write or call our studio team.",
                footer_tagline="Bengaluru Architecture Studio",
            )
        )
        det_profile_gemini = MagicMock(spec=GeminiService)
        det_profile_gemini.is_configured = False
        profile_service = ProfileExtractorService(gemini_service=det_profile_gemini)
        service = WebsiteGeneratorService(
            gemini_service=mock_gemini,
            profile_service=profile_service,
        )
        app.dependency_overrides[get_profile_extractor_service] = lambda: profile_service
        app.dependency_overrides[get_website_generator_service] = lambda: service

        with TestClient(app) as client:
            biz_id = self._seed_business_and_confirm_profile(
                client,
                name="Kora Architecture",
                category="consultancy_agency",
                description="Bespoke residential architecture and luxury interior studio.",
                goal="receive_inquiries",
                collected_information={
                    "areas_of_expertise": "Residential architecture and interiors",
                    "services_offered": "Spatial Planning, Custom Millwork",
                    "target_clients": "Homeowners",
                    "business_differentiation": "Turnkey site stewardship and natural timber joinery",
                    "consultation_process": "Introductory call",
                },
            )

            g1 = client.post("/api/v1/websites/generate", json={"business_id": biz_id}).json()
            self.assertEqual(g1["theme"]["design_direction"], DesignDirection.EDITORIAL_LUXURY.value)
            self.assertEqual(g1["theme"]["hero_composition"], HeroComposition.ASYMMETRIC_SHOWCASE.value)
            self.assertEqual(g1["theme"]["typography"]["pairing_id"], TypographyPairingId.LUXURY_DISPLAY.value)
            self.assertEqual(g1["theme"]["typography"]["heading_font"], "Playfair Display")
            self.assertEqual(g1["theme"]["motion_profile"], MotionProfile.EDITORIAL.value)

            home_secs = {s["type"]: s for s in g1["pages"][0]["sections"]}
            self.assertEqual(home_secs["services"]["layout"]["variant"], "editorial_list")
            self.assertEqual(home_secs["about"]["layout"]["variant"], "editorial_story")
            self.assertEqual(home_secs["cta"]["layout"]["variant"], "split_card")
            # Invalid "bento" on footer was normalized safely back to "compact"
            self.assertEqual(home_secs["footer"]["layout"]["variant"], "compact")

            # Owner edits theme slightly (changes primary hex) and saves Draft v2, then regenerates content without design overrides:
            patch_theme = dict(g1["theme"])
            patch_theme["palette"] = dict(patch_theme["palette"], primary="#3A2E28")
            p_res = client.patch(
                f"/api/v1/websites/{g1['website_id']}",
                json={
                    "expected_version": 1,
                    "pages": g1["pages"],
                    "theme": patch_theme,
                    "navigation": g1["navigation"],
                    "save_source": "manual_save",
                },
            )
            self.assertEqual(p_res.status_code, 200, p_res.text)

            # Switch Gemini recommendation to playful_colorful; regenerating WITHOUT preferences must preserve owner's selected design & palette!
            mock_gemini.generate_structured_json.return_value.design_direction = DesignDirection.PLAYFUL_COLORFUL
            mock_gemini.generate_structured_json.return_value.hero_composition = HeroComposition.CENTERED_STATEMENT
            regen = client.post(f"/api/v1/websites/{g1['website_id']}/regenerate").json()
            self.assertEqual(regen["version"], 3)
            self.assertEqual(regen["theme"]["design_direction"], DesignDirection.EDITORIAL_LUXURY.value)
            self.assertEqual(regen["theme"]["palette"]["primary"], "#3A2E28")
            self.assertTrue(regen["generation_metadata"]["design_summary"]["preserved_from_previous_draft"])

        # Verify arbitrary font injection is blocked by WebsiteValidator (outside active TestClient session)
        unsafe_theme = ThemeConfig(**g1["theme"])
        unsafe_theme.typography.pairing_id = None
        unsafe_theme.typography.heading_font = "MaliciousFont; url(javascript:alert(1))"

        async def _run_val():
            await mongodb_manager.connect(get_settings())
            try:
                prof = await service._profile_service.get_profile(biz_id)
            finally:
                await mongodb_manager.close()
            return WebsiteValidator.validate_and_sanitize(
                pages=[WebsitePage(**p) for p in g1["pages"]],
                theme=unsafe_theme,
                navigation=NavigationConfig(**g1["navigation"]),
                profile_res=prof,
            )

        _, sanitized_theme, _ = asyncio.run(_run_val())
        self.assertNotIn("MaliciousFont", sanitized_theme.typography.heading_font)


if __name__ == "__main__":
    unittest.main()
