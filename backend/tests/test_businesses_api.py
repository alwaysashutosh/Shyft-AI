"""Integration tests for Phase 2 business onboarding API endpoints."""

import asyncio
import unittest

from fastapi.testclient import TestClient

from app.database.mongodb import mongodb_manager
from app.main import app
from app.models.business import BUSINESSES_COLLECTION
from tests.auth_test_utils import (
    cleanup_test_users_async,
    register_and_authenticate_client,
)


class TestBusinessesAPI(unittest.TestCase):
    """Verify business creation, retrieval, validation, and MongoDB persistence."""

    def setUp(self) -> None:
        self.created_ids: list[str] = []
        self.created_user_ids: list[str] = []

    def tearDown(self) -> None:
        if not self.created_ids and not self.created_user_ids:
            return

        async def _cleanup() -> None:
            from app.core.config import get_settings

            settings = get_settings()
            if not settings.is_mongodb_configured:
                return
            await mongodb_manager.connect(settings)
            try:
                if self.created_ids:
                    collection = mongodb_manager.get_collection(BUSINESSES_COLLECTION)
                    await collection.delete_many({"business_id": {"$in": self.created_ids}})
                await cleanup_test_users_async(mongodb_manager, self.created_user_ids)
            finally:
                await mongodb_manager.close()

        asyncio.run(_cleanup())

    def test_create_and_retrieve_business_persists_in_mongodb(self) -> None:
        payload = {
            "business_name": "Verbena Test Bakery",
            "category": "restaurant_cafe",
            "description": "Family-owned neighborhood bakery serving sourdough bread and custom cakes.",
            "location": {
                "country": "India",
                "city": "Pune",
                "address": "Lane 6, Koregaon Park",
            },
            "primary_goal": "get_more_customers",
            "contact": {
                "phone": "+91 98765 43210",
                "email": "hello@verbenatest.in",
                "website": "https://verbenatest.in",
            },
        }

        with TestClient(app) as client:
            register_and_authenticate_client(client, self.created_user_ids)
            health_res = client.get("/api/v1/health/database")
            self.assertEqual(health_res.status_code, 200, health_res.text)

            create_res = client.post("/api/v1/businesses", json=payload)
            self.assertEqual(create_res.status_code, 201, create_res.text)
            created = create_res.json()

            self.assertTrue(created["business_id"].startswith("biz_"))
            self.created_ids.append(created["business_id"])
            self.assertNotIn("_id", created)
            self.assertEqual(created["business_name"], payload["business_name"])
            self.assertEqual(created["category"], "restaurant_cafe")
            self.assertEqual(created["location"]["country"], "India")
            self.assertEqual(created["onboarding_status"], "completed")
            self.assertIn("created_at", created)
            self.assertIn("updated_at", created)

            get_res = client.get(f"/api/v1/businesses/{created['business_id']}")
            self.assertEqual(get_res.status_code, 200, get_res.text)
            fetched = get_res.json()
            self.assertEqual(fetched["business_id"], created["business_id"])
            self.assertEqual(fetched["contact"]["email"], "hello@verbenatest.in")

    def test_get_nonexistent_business_returns_404(self) -> None:
        with TestClient(app) as client:
            register_and_authenticate_client(client, self.created_user_ids)
            res = client.get("/api/v1/businesses/biz_doesnotexist")
            self.assertEqual(res.status_code, 404)
            body = res.json()
            self.assertEqual(body["error"]["code"], "BUSINESS_NOT_FOUND")

    def test_invalid_business_payload_returns_422_json(self) -> None:
        invalid_payload = {
            "business_name": "A",
            "category": "invalid_category",
            "description": "Too short",
            "location": {"country": "India", "city": "Pune"},
            "primary_goal": "get_more_customers",
            "contact": {
                "phone": "123",
                "email": "not-an-email",
                "website": "ftp://bad-scheme.com",
            },
        }

        with TestClient(app) as client:
            register_and_authenticate_client(client, self.created_user_ids)
            res = client.post("/api/v1/businesses", json=invalid_payload)
            self.assertEqual(res.status_code, 422)
            body = res.json()
            self.assertEqual(body["error"]["code"], "VALIDATION_ERROR")
            self.assertIsInstance(body["error"]["details"], list)


if __name__ == "__main__":
    unittest.main()
