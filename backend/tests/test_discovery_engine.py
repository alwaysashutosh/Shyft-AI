"""Consolidated integration and unit tests for the Phase 3 AI Discovery Engine."""

import asyncio
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from fastapi.testclient import TestClient

from app.api.v1.endpoints.discovery import get_discovery_engine
from app.core.config import get_settings
from app.database.mongodb import mongodb_manager
from app.main import app
from app.models.business import BUSINESSES_COLLECTION
from app.models.conversation import CONVERSATIONS_COLLECTION
from app.schemas.business import BusinessCategory
from app.schemas.discovery import GeminiDiscoveryDecision, QuestionType
from app.services.discovery_engine import DiscoveryEngine
from app.services.discovery_plans import CategoryDiscoveryPlan, DiscoveryTopicSpec
from app.services.gemini_service import GeminiService, GeminiUnavailableError
from app.services.question_generator import QuestionGenerator
from tests.auth_test_utils import (
    cleanup_test_users_async,
    register_and_authenticate_client,
)


def _business_payload(name: str, category: str, goal: str = "get_more_customers") -> dict:
    return {
        "business_name": name,
        "category": category,
        "description": f"{name} is a dedicated local business serving customers in Pune.",
        "location": {"country": "India", "city": "Pune", "address": "MG Road"},
        "primary_goal": goal,
        "contact": {
            "phone": "+91 98765 43210",
            "email": "owner@example.in",
            "website": None,
        },
    }


class TestDiscoveryEngine(unittest.TestCase):
    """Covers category-specific discovery, Gemini mocking, fallback, persistence, and limits."""

    def setUp(self) -> None:
        self.created_business_ids: list[str] = []
        self.created_conversation_ids: list[str] = []
        self.created_user_ids: list[str] = []
        app.dependency_overrides.clear()

    def tearDown(self) -> None:
        app.dependency_overrides.clear()
        if not self.created_business_ids and not self.created_conversation_ids and not self.created_user_ids:
            return

        async def _cleanup() -> None:
            settings = get_settings()
            if not settings.is_mongodb_configured:
                return
            await mongodb_manager.connect(settings)
            try:
                if self.created_conversation_ids:
                    await mongodb_manager.get_collection(
                        CONVERSATIONS_COLLECTION
                    ).delete_many({"_id": {"$in": self.created_conversation_ids}})
                if self.created_business_ids:
                    await mongodb_manager.get_collection(
                        BUSINESSES_COLLECTION
                    ).delete_many({"business_id": {"$in": self.created_business_ids}})
                await cleanup_test_users_async(mongodb_manager, self.created_user_ids)
            finally:
                await mongodb_manager.close()

        asyncio.run(_cleanup())

    def _create_business(self, client: TestClient, name: str, category: str, goal: str = "get_more_customers") -> str:
        if "Authorization" not in client.headers:
            register_and_authenticate_client(client, self.created_user_ids)
        res = client.post("/api/v1/businesses", json=_business_payload(name, category, goal))
        self.assertEqual(res.status_code, 201, res.text)
        biz_id = res.json()["business_id"]
        self.created_business_ids.append(biz_id)
        return biz_id

    def test_category_specific_plans_differ_and_do_not_repeat_onboarding(self) -> None:
        onboarding_fields = {"business_name", "category", "description", "location", "primary_goal", "phone", "email"}
        mock_gemini = MagicMock(spec=GeminiService)
        mock_gemini.is_configured = False
        app.dependency_overrides[get_discovery_engine] = lambda: DiscoveryEngine(
            QuestionGenerator(gemini_service=mock_gemini)
        )

        categories_and_expected_first_fields = [
            ("restaurant_cafe", "cuisine_and_specialties"),
            ("salon_beauty", "services_offered"),
            ("healthcare_clinic", "medical_specialties"),
            ("other", "business_offering"),
        ]

        seen_first_questions: set[str] = set()
        with TestClient(app) as client:
            for category, expected_field in categories_and_expected_first_fields:
                biz_id = self._create_business(client, f"Test {category}", category)
                start_res = client.post("/api/v1/discovery/start", json={"business_id": biz_id})
                self.assertEqual(start_res.status_code, 200, start_res.text)
                session = start_res.json()
                self.created_conversation_ids.append(session["conversation_id"])

                first_q = session["current_question"]
                self.assertIsNotNone(first_q)
                self.assertEqual(first_q["field"], expected_field)
                self.assertNotIn(first_q["field"], onboarding_fields)
                seen_first_questions.add(first_q["assistant_message"])

        self.assertEqual(len(seen_first_questions), len(categories_and_expected_first_fields))

    def test_mocked_gemini_full_restaurant_flow_followup_resume_and_completion(self) -> None:
        seen_prompts: list[str] = []

        async def fake_generate(*, system_prompt, user_prompt, response_schema, temperature=0.35):
            seen_prompts.append(user_prompt)
            # First turn already started in deterministic or Gemini mode; inspect allowed fields
            if "Follow-Up Requested On Field: cuisine_and_specialties" in user_prompt:
                return GeminiDiscoveryDecision(
                    assistant_message="Could you mention which regional style or dishes you specialize in?",
                    question_id="q_follow",
                    field="cuisine_and_specialties",
                    question_type=QuestionType.TEXT,
                    suggested_answers=[],
                    is_required=True,
                    discovery_complete=False,
                    reason="Clarify vague cuisine response",
                )
            for field, msg, q_type, chips in [
                ("cuisine_and_specialties", "What cuisine does Spice Garden focus on?", QuestionType.TEXT, []),
                ("signature_items", "Based on your cuisine, which signature dishes do guests love most?", QuestionType.TEXT, []),
                ("target_customers", "Who visits Spice Garden most often?", QuestionType.MULTI_CHOICE, ["Families", "Professionals"]),
                ("unique_selling_point", "What sets Spice Garden apart in Pune?", QuestionType.TEXT, []),
                ("dining_and_delivery", "How can guests enjoy your food?", QuestionType.MULTI_CHOICE, ["Dine-in", "Delivery"]),
            ]:
                if f"- {field} (" in user_prompt:
                    return GeminiDiscoveryDecision(
                        assistant_message=msg,
                        question_id=f"q_{field}",
                        field=field,
                        question_type=q_type,
                        suggested_answers=chips,
                        is_required=True,
                        discovery_complete=False,
                        reason=f"Collect {field}",
                    )
            raise AssertionError(f"Unexpected prompt state: {user_prompt}")

        mock_gemini = MagicMock(spec=GeminiService)
        mock_gemini.is_configured = True
        mock_gemini.generate_structured_json = AsyncMock(side_effect=fake_generate)

        app.dependency_overrides[get_discovery_engine] = lambda: DiscoveryEngine(
            QuestionGenerator(gemini_service=mock_gemini)
        )

        with TestClient(app) as client:
            biz_id = self._create_business(client, "Spice Garden", "restaurant_cafe")

            # Start discovery
            start_res = client.post("/api/v1/discovery/start", json={"business_id": biz_id})
            self.assertEqual(start_res.status_code, 200, start_res.text)
            session = start_res.json()
            conv_id = session["conversation_id"]
            self.created_conversation_ids.append(conv_id)

            # Resume via /start simulates refresh before answering
            resume_res = client.post("/api/v1/discovery/start", json={"business_id": biz_id})
            self.assertEqual(resume_res.status_code, 200)
            self.assertEqual(resume_res.json()["conversation_id"], conv_id)

            # Submit vague answer ("ok") to trigger contextual follow-up
            q1 = session["current_question"]
            vague_res = client.post(
                "/api/v1/discovery/answer",
                json={"conversation_id": conv_id, "question_id": q1["question_id"], "answer": "ok"},
            )
            self.assertEqual(vague_res.status_code, 200, vague_res.text)
            after_vague = vague_res.json()
            self.assertTrue(after_vague["current_question"]["is_follow_up"])
            self.assertEqual(after_vague["current_question"]["field"], "cuisine_and_specialties")

            # Duplicate submission of q1 must be rejected with 409
            dup_res = client.post(
                "/api/v1/discovery/answer",
                json={"conversation_id": conv_id, "question_id": q1["question_id"], "answer": "Indian"},
            )
            self.assertEqual(dup_res.status_code, 409)
            self.assertEqual(dup_res.json()["error"]["code"], "STALE_OR_DUPLICATE_QUESTION")

            # Answer follow-up + remaining mandatory topics
            answers_by_field = {
                "cuisine_and_specialties": "Maharashtrian and North Indian home-style thalis",
                "signature_items": "Puran Poli Thali, Mutton Bhakri, Solkadhi",
                "target_customers": "Families, Professionals",
                "unique_selling_point": "Freshly ground spices and zero-preservative daily recipes",
                "dining_and_delivery": "Dine-in, Delivery",
            }

            current_session = after_vague
            while current_session["status"] == "in_progress":
                q = current_session["current_question"]
                ans_text = answers_by_field[q["field"]]
                ans_res = client.post(
                    "/api/v1/discovery/answer",
                    json={"conversation_id": conv_id, "question_id": q["question_id"], "answer": ans_text},
                )
                self.assertEqual(ans_res.status_code, 200, ans_res.text)
                current_session = ans_res.json()

            self.assertEqual(current_session["status"], "completed")
            self.assertEqual(current_session["progress"]["percentage"], 100)
            self.assertEqual(current_session["progress"]["missing_fields"], [])
            self.assertIsNone(current_session["current_question"])
            self.assertEqual(
                current_session["collected_information"]["signature_items"],
                answers_by_field["signature_items"],
            )

            # Verify GET conversation and GET progress endpoints match completed state
            get_res = client.get(f"/api/v1/discovery/{conv_id}")
            self.assertEqual(get_res.status_code, 200)
            self.assertEqual(get_res.json()["status"], "completed")

            prog_res = client.get(f"/api/v1/discovery/{conv_id}/progress")
            self.assertEqual(prog_res.status_code, 200)
            self.assertEqual(prog_res.json()["progress"]["percentage"], 100)

            # Verify previous answers were included in subsequent Gemini prompt context
            self.assertTrue(
                any("Maharashtrian and North Indian home-style thalis" in p for p in seen_prompts)
            )

    def test_gemini_failure_and_disallowed_field_trigger_safe_fallback(self) -> None:
        mock_gemini = MagicMock(spec=GeminiService)
        mock_gemini.is_configured = True
        # First call fails with GeminiUnavailableError; second call returns disallowed field
        mock_gemini.generate_structured_json = AsyncMock(
            side_effect=[
                GeminiUnavailableError("Simulated timeout"),
                GeminiDiscoveryDecision(
                    assistant_message="Ignored bad field",
                    question_id="bad",
                    field="non_existent_hacked_field",
                    question_type=QuestionType.TEXT,
                    suggested_answers=[],
                ),
            ]
        )

        app.dependency_overrides[get_discovery_engine] = lambda: DiscoveryEngine(
            QuestionGenerator(gemini_service=mock_gemini)
        )

        with TestClient(app) as client:
            biz_id = self._create_business(client, "Glow Salon", "salon_beauty")
            start_res = client.post("/api/v1/discovery/start", json={"business_id": biz_id})
            self.assertEqual(start_res.status_code, 200, start_res.text)
            session = start_res.json()
            self.created_conversation_ids.append(session["conversation_id"])

            # Fallback selected first mandatory salon topic cleanly
            self.assertEqual(session["current_question"]["field"], "services_offered")

            ans_res = client.post(
                "/api/v1/discovery/answer",
                json={
                    "conversation_id": session["conversation_id"],
                    "question_id": session["current_question"]["question_id"],
                    "answer": "Haircuts, bridal makeup, and keratin treatments",
                },
            )
            self.assertEqual(ans_res.status_code, 200, ans_res.text)
            next_session = ans_res.json()
            # Even though Gemini returned disallowed field, fallback chose valid next topic
            self.assertIn(
                next_session["current_question"]["field"],
                {"target_audience", "appointment_process", "salon_experience"},
            )
            self.assertEqual(
                next_session["collected_information"]["services_offered"],
                "Haircuts, bridal makeup, and keratin treatments",
            )

    def test_max_question_limit_completes_with_explicit_missing_fields(self) -> None:
        tiny_plan = CategoryDiscoveryPlan(
            category=BusinessCategory.OTHER,
            max_questions=2,
            topics=(
                DiscoveryTopicSpec(
                    field="business_offering",
                    label="Core Offerings",
                    stage="Offerings",
                    required=True,
                    question_type=QuestionType.TEXT,
                    default_question="What does {business_name} offer?",
                ),
                DiscoveryTopicSpec(
                    field="target_audience",
                    label="Target Customers",
                    stage="Audience",
                    required=True,
                    question_type=QuestionType.TEXT,
                    default_question="Who are your customers?",
                ),
                DiscoveryTopicSpec(
                    field="unique_selling_point",
                    label="Differentiator",
                    stage="Value",
                    required=True,
                    question_type=QuestionType.TEXT,
                    default_question="What sets you apart?",
                ),
            ),
        )

        mock_gemini = MagicMock(spec=GeminiService)
        mock_gemini.is_configured = False
        app.dependency_overrides[get_discovery_engine] = lambda: DiscoveryEngine(
            QuestionGenerator(gemini_service=mock_gemini)
        )

        with patch("app.services.discovery_context.get_discovery_plan", return_value=tiny_plan):
            with TestClient(app) as client:
                biz_id = self._create_business(client, "Limit Craft", "other")
                start_res = client.post("/api/v1/discovery/start", json={"business_id": biz_id})
                self.assertEqual(start_res.status_code, 200)
                s1 = start_res.json()
                self.created_conversation_ids.append(s1["conversation_id"])

                r1 = client.post(
                    "/api/v1/discovery/answer",
                    json={
                        "conversation_id": s1["conversation_id"],
                        "question_id": s1["current_question"]["question_id"],
                        "answer": "Custom handmade leather bags",
                    },
                )
                self.assertEqual(r1.status_code, 200)
                s2 = r1.json()
                self.assertEqual(s2["status"], "in_progress")

                # Answering Q2 reaches max_questions=2 -> completes with 1 explicit missing field
                r2 = client.post(
                    "/api/v1/discovery/answer",
                    json={
                        "conversation_id": s2["conversation_id"],
                        "question_id": s2["current_question"]["question_id"],
                        "answer": "Boutique shoppers and corporate gifting buyers",
                    },
                )
                self.assertEqual(r2.status_code, 200)
                s3 = r2.json()
                self.assertEqual(s3["status"], "completed")
                self.assertEqual(s3["progress"]["missing_fields"], ["unique_selling_point"])

    def test_real_gemini_integration_when_api_key_configured(self) -> None:
        settings = get_settings()
        if not settings.is_gemini_configured:
            self.skipTest("GEMINI_API_KEY is not configured in backend/.env")

        with TestClient(app) as client:
            biz_id = self._create_business(client, "Arogya Dental Care", "healthcare_clinic")
            start_res = client.post("/api/v1/discovery/start", json={"business_id": biz_id})
            self.assertEqual(start_res.status_code, 200, start_res.text)
            session = start_res.json()
            self.created_conversation_ids.append(session["conversation_id"])
            self.assertIsNotNone(session["current_question"])
            self.assertTrue(len(session["current_question"]["assistant_message"]) > 10)


if __name__ == "__main__":
    unittest.main()
