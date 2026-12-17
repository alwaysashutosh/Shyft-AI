"""Comprehensive tests for authentication, JWT revocation, multi-user isolation, and demo usage limits."""

import unittest
from uuid import uuid4

import certifi
from fastapi.testclient import TestClient
from pymongo import MongoClient

from app.core.config import get_settings
from app.main import app
from app.models.business import BUSINESSES_COLLECTION
from app.models.business_profile import BUSINESS_PROFILES_COLLECTION
from app.models.conversation import CONVERSATIONS_COLLECTION
from app.models.publishing import (
    PUBLISHED_SITES_COLLECTION,
    WEBSITE_PUBLICATIONS_COLLECTION,
)
from app.models.user import REVOKED_TOKENS_COLLECTION, USERS_COLLECTION
from app.models.website import WEBSITES_COLLECTION
from tests.auth_test_utils import register_and_authenticate_client


class TestAuthAndMultiUserIsolation(unittest.TestCase):
    """Covers registration, login, logout revocation, account updates, 401/403 guards, and usage."""

    @classmethod
    def setUpClass(cls) -> None:
        settings = get_settings()
        if not settings.is_mongodb_configured:
            raise unittest.SkipTest("MONGODB_URI is not configured in backend/.env")

    def setUp(self) -> None:
        self.created_user_ids: list[str] = []
        self.created_business_ids: list[str] = []
        app.dependency_overrides.clear()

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

    def test_auth_lifecycle_and_unauthenticated_401_guards(self) -> None:
        with TestClient(app) as client:
            # Protected endpoints must reject unauthenticated calls with 401
            for method, path in (
                ("GET", "/api/v1/auth/me"),
                ("GET", "/api/v1/auth/usage"),
                ("GET", "/api/v1/businesses"),
                ("GET", "/api/v1/websites/dashboard"),
                ("GET", "/api/v1/assets/generation/models"),
            ):
                res = client.request(method, path)
                self.assertEqual(res.status_code, 401, f"{method} {path}: {res.text}")
                self.assertEqual(res.json()["error"]["code"], "AUTHENTICATION_REQUIRED")

            # Weak password rejected
            weak = client.post(
                "/api/v1/auth/register",
                json={
                    "full_name": "Meera Nair",
                    "email": f"meera-{uuid4().hex[:8]}@example.in",
                    "password": "short",
                },
            )
            self.assertEqual(weak.status_code, 422)

            # Register valid user
            email = f"meera-{uuid4().hex[:8]}@example.in"
            reg = client.post(
                "/api/v1/auth/register",
                json={
                    "full_name": "Meera Nair",
                    "email": email,
                    "password": "Password123",
                    "company_role": "Bakery Founder",
                },
            )
            self.assertEqual(reg.status_code, 201, reg.text)
            reg_body = reg.json()
            self.created_user_ids.append(reg_body["user"]["user_id"])
            self.assertNotIn("password_hash", reg.text)

            # Duplicate email -> 409
            dup = client.post(
                "/api/v1/auth/register",
                json={
                    "full_name": "Duplicate Meera",
                    "email": email,
                    "password": "Password123",
                },
            )
            self.assertEqual(dup.status_code, 409)

            # Wrong password -> 401
            bad_login = client.post(
                "/api/v1/auth/login",
                json={"email": email, "password": "WrongPassword1"},
            )
            self.assertEqual(bad_login.status_code, 401)

            # Valid login
            login = client.post(
                "/api/v1/auth/login",
                json={"email": email, "password": "Password123"},
            )
            self.assertEqual(login.status_code, 200, login.text)
            token = login.json()["access_token"]
            headers = {"Authorization": f"Bearer {token}"}

            # Account profile & usage check
            me = client.get("/api/v1/auth/me", headers=headers)
            self.assertEqual(me.status_code, 200)
            self.assertEqual(me.json()["full_name"], "Meera Nair")

            updated = client.patch(
                "/api/v1/auth/me",
                headers=headers,
                json={"full_name": "Meera K. Nair", "company_role": "Owner & Baker"},
            )
            self.assertEqual(updated.status_code, 200)
            self.assertEqual(updated.json()["full_name"], "Meera K. Nair")

            usage = client.get("/api/v1/auth/usage", headers=headers)
            self.assertEqual(usage.status_code, 200)
            self.assertEqual(usage.json()["plan_id"], "starter_demo")
            self.assertEqual(usage.json()["max_ai_images_per_website"], 2)
            self.assertFalse(usage.json()["kie_generation_enabled"])

            # Logout revokes current token immediately
            out = client.post("/api/v1/auth/logout", headers=headers)
            self.assertEqual(out.status_code, 200)

            after_logout = client.get("/api/v1/auth/me", headers=headers)
            self.assertEqual(after_logout.status_code, 401)
            self.assertEqual(after_logout.json()["error"]["code"], "TOKEN_REVOKED")

    def test_cross_user_isolation_across_business_discovery_website_and_publishing(self) -> None:
        with TestClient(app) as client:
            auth_a = register_and_authenticate_client(
                client, self.created_user_ids, full_name="Owner Alpha"
            )
            headers_a = {"Authorization": f"Bearer {auth_a['access_token']}"}
            client.headers.pop("Authorization", None)

            auth_b = register_and_authenticate_client(
                client, self.created_user_ids, full_name="Owner Beta"
            )
            headers_b = {"Authorization": f"Bearer {auth_b['access_token']}"}
            client.headers.pop("Authorization", None)

            # Owner A creates a business and starts discovery
            biz_a_res = client.post(
                "/api/v1/businesses",
                headers=headers_a,
                json={
                    "business_name": "Alpha Dental Studio",
                    "category": "healthcare_clinic",
                    "description": "Calm family dental studio providing gentle checkups and care in Bengaluru.",
                    "location": {"country": "India", "city": "Bengaluru", "address": "Indiranagar"},
                    "primary_goal": "receive_bookings",
                    "contact": {"phone": "+91 98765 11223", "email": "alpha@dental.in"},
                },
            )
            self.assertEqual(biz_a_res.status_code, 201, biz_a_res.text)
            biz_a_id = biz_a_res.json()["business_id"]
            self.created_business_ids.append(biz_a_id)

            disc_res = client.post(
                "/api/v1/discovery/start",
                headers=headers_a,
                json={"business_id": biz_a_id},
            )
            self.assertEqual(disc_res.status_code, 200, disc_res.text)
            conv_id = disc_res.json()["conversation_id"]

            # Owner B MUST be blocked from accessing Owner A's business, discovery, profile, assets, and dashboard!
            for method, url, payload in (
                ("GET", f"/api/v1/businesses/{biz_a_id}", None),
                ("GET", f"/api/v1/businesses/{biz_a_id}/websites", None),
                ("POST", "/api/v1/discovery/start", {"business_id": biz_a_id}),
                ("GET", f"/api/v1/discovery/{conv_id}", None),
                ("POST", f"/api/v1/profiles/extract/{biz_a_id}", None),
                ("GET", f"/api/v1/websites/business/{biz_a_id}", None),
                ("GET", f"/api/v1/assets/business/{biz_a_id}", None),
            ):
                blocked = client.request(method, url, headers=headers_b, json=payload)
                self.assertEqual(blocked.status_code, 403, f"Expected 403 on {method} {url}: {blocked.text}")
                self.assertEqual(blocked.json()["error"]["code"], "RESOURCE_OWNERSHIP_MISMATCH")

            # Owner B's dashboard & businesses list MUST NOT include Owner A's business
            dash_b = client.get("/api/v1/websites/dashboard", headers=headers_b)
            self.assertEqual(dash_b.status_code, 200)
            self.assertEqual(dash_b.json()["businesses"], [])
            self.assertEqual(dash_b.json()["websites"], [])
