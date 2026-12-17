"""Mocked unit tests for Track B2.3: job model, curated registry, and secure KIE client."""

import copy
from datetime import datetime, timezone
import json
import logging
from typing import Any
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
from pydantic import ValidationError
from pymongo.errors import DuplicateKeyError

from app.core.config import Settings
from app.core.exceptions import AppException
from app.database.mongodb import PLANNED_COLLECTIONS
from app.models.generation_job import ensure_generation_job_indexes
from app.schemas.image_generation import GenerationJobCreate, GenerationJobStatus
from app.services.generation_job_repository import GenerationJobRepository
from app.services.kie_client import KieClient, normalize_kie_state
from app.services.kie_model_registry import KieModelRegistry


class InMemoryAsyncCursor:
    """Minimal async cursor supporting sort/skip/limit/to_list for repository tests."""

    def __init__(self, docs: list[dict[str, Any]]) -> None:
        self._docs = docs

    def sort(self, field: str, direction: int) -> "InMemoryAsyncCursor":
        self._docs = sorted(
            self._docs,
            key=lambda d: d.get(field) or datetime.min.replace(tzinfo=timezone.utc),
            reverse=(direction < 0),
        )
        return self

    def skip(self, count: int) -> "InMemoryAsyncCursor":
        self._docs = self._docs[count:]
        return self

    def limit(self, count: int) -> "InMemoryAsyncCursor":
        self._docs = self._docs[:count]
        return self

    async def to_list(self, length: int = 50) -> list[dict[str, Any]]:
        return [copy.deepcopy(d) for d in self._docs[:length]]


class InMemoryJobCollection:
    """Simulates asset_generation_jobs unique/partial indexes and atomic updates."""

    def __init__(self) -> None:
        self.docs: list[dict[str, Any]] = []

    @staticmethod
    def _matches(doc: dict[str, Any], query: dict[str, Any]) -> bool:
        for k, v in query.items():
            if isinstance(v, dict) and "$gte" in v:
                val = doc.get(k)
                if val is None or val < v["$gte"]:
                    return False
            elif doc.get(k) != v:
                return False
        return True

    async def insert_one(self, document: dict[str, Any]) -> None:
        for existing in self.docs:
            if existing["job_id"] == document["job_id"]:
                raise DuplicateKeyError("Duplicate job_id")
            if (
                existing["business_id"] == document["business_id"]
                and existing["idempotency_key"] == document["idempotency_key"]
            ):
                raise DuplicateKeyError("Duplicate business idempotency_key")
            if (
                isinstance(document.get("provider_task_id"), str)
                and existing.get("provider_task_id") == document["provider_task_id"]
            ):
                raise DuplicateKeyError("Duplicate provider_task_id")
            if (
                isinstance(document.get("website_id"), str)
                and isinstance(document.get("image_role"), str)
                and existing.get("website_id") == document["website_id"]
                and existing.get("image_role") == document["image_role"]
            ):
                raise DuplicateKeyError("Duplicate website image_role")
        self.docs.append(copy.deepcopy(document))

    async def find_one(self, query: dict[str, Any]) -> dict[str, Any] | None:
        for doc in self.docs:
            if self._matches(doc, query):
                return copy.deepcopy(doc)
        return None

    async def count_documents(self, query: dict[str, Any]) -> int:
        return sum(1 for doc in self.docs if self._matches(doc, query))

    def find(self, query: dict[str, Any]) -> InMemoryAsyncCursor:
        matched = [copy.deepcopy(doc) for doc in self.docs if self._matches(doc, query)]
        return InMemoryAsyncCursor(matched)

    async def find_one_and_update(
        self,
        filter_doc: dict[str, Any],
        update_doc: dict[str, Any],
        **_kwargs: Any,
    ) -> dict[str, Any] | None:
        set_values = update_doc.get("$set", {})
        new_task_id = set_values.get("provider_task_id")
        for idx, doc in enumerate(self.docs):
            if self._matches(doc, filter_doc):
                if isinstance(new_task_id, str):
                    for other_idx, other in enumerate(self.docs):
                        if other_idx != idx and other.get("provider_task_id") == new_task_id:
                            raise DuplicateKeyError("Duplicate provider_task_id")
                doc.update(copy.deepcopy(set_values))
                return copy.deepcopy(doc)
        return None


def _enabled_settings(**overrides: Any) -> Settings:
    defaults: dict[str, Any] = {
        "_env_file": None,
        "KIE_AI_API_KEY": "kie-test-secret-token-xyz",
        "KIE_WEBHOOK_HMAC_KEY": "hmac-test-secret-999",
        "KIE_API_BASE_URL": "https://api.kie.ai",
        "KIE_REQUEST_TIMEOUT_SECONDS": 5.0,
        "KIE_MAX_RETRIES": 2,
        "KIE_GENERATION_ENABLED": True,
    }
    defaults.update(overrides)
    return Settings(**defaults)


class TestGenerationJobRepositoryAndModel(unittest.IsolatedAsyncioTestCase):
    """Covers job persistence, business isolation, idempotency, pagination, states, and indexes."""

    async def test_index_definitions_and_planned_collection(self) -> None:
        self.assertIn("asset_generation_jobs", PLANNED_COLLECTIONS)
        mock_col = MagicMock()
        mock_col.create_index = AsyncMock()
        await ensure_generation_job_indexes(mock_col)

        calls = mock_col.create_index.await_args_list
        self.assertEqual(len(calls), 5)
        self.assertEqual(calls[0].args[0], "job_id")
        self.assertTrue(calls[0].kwargs.get("unique"))
        self.assertEqual(calls[1].args[0], [("business_id", 1), ("idempotency_key", 1)])
        self.assertTrue(calls[1].kwargs.get("unique"))
        self.assertEqual(calls[2].args[0], [("business_id", 1), ("created_at", -1)])
        self.assertEqual(calls[3].args[0], "provider_task_id")
        self.assertEqual(
            calls[3].kwargs.get("partialFilterExpression"),
            {"provider_task_id": {"$type": "string"}},
        )
        self.assertEqual(calls[4].args[0], [("website_id", 1), ("image_role", 1)])
        self.assertTrue(calls[4].kwargs.get("unique"))
        self.assertEqual(
            calls[4].kwargs.get("partialFilterExpression"),
            {"website_id": {"$type": "string"}, "image_role": {"$type": "string"}},
        )

    async def test_create_business_scoped_retrieval_and_metadata_sanitization(self) -> None:
        repo = GenerationJobRepository(collection=InMemoryJobCollection())
        job = await repo.create_job(
            GenerationJobCreate(
                business_id="biz_alpha",
                website_id="web_1",
                idempotency_key="idem-001",
                model_id="seedream/5-pro-text-to-image",
                prompt="Warm bakery artisan sourdough loaf on oak counter",
                aspect_ratio="16:9",
                estimated_credits=7.0,
                metadata={
                    "quality": "Basic",
                    "api_key": "should-be-stripped",
                    "temp_url": "https://secret.example.com/temp.png",
                },
            )
        )
        self.assertTrue(job.job_id.startswith("job_"))
        self.assertEqual(job.status, GenerationJobStatus.DRAFT_ESTIMATED)
        self.assertEqual(job.result_asset_ids, [])
        self.assertEqual(job.created_at.tzinfo, timezone.utc)
        self.assertEqual(job.metadata, {"quality": "Basic"})

        fetched = await repo.get_job_by_id(job.job_id, business_id="biz_alpha")
        self.assertEqual(fetched.job_id, job.job_id)

        with self.assertRaises(AppException) as wrong_biz:
            await repo.get_job_by_id(job.job_id, business_id="biz_other")
        self.assertEqual(wrong_biz.exception.status_code, 404)
        self.assertEqual(wrong_biz.exception.code, "JOB_NOT_FOUND")

    async def test_idempotency_uniqueness_and_cross_business_isolation(self) -> None:
        repo = GenerationJobRepository(collection=InMemoryJobCollection())
        payload_a = GenerationJobCreate(
            business_id="biz_alpha",
            idempotency_key="shared-key-1",
            model_id="google/nano-banana",
            prompt="Minimalist dental reception lounge interior",
        )
        first = await repo.create_job(payload_a)

        with self.assertRaises(AppException) as dup:
            await repo.create_job(payload_a)
        self.assertEqual(dup.exception.status_code, 409)
        self.assertEqual(dup.exception.code, "IDEMPOTENCY_CONFLICT")

        replayed = await repo.create_job(payload_a, return_existing_on_conflict=True)
        self.assertEqual(replayed.job_id, first.job_id)

        other_biz = await repo.create_job(
            GenerationJobCreate(
                business_id="biz_beta",
                idempotency_key="shared-key-1",
                model_id="google/nano-banana",
                prompt="Minimalist dental reception lounge interior",
            )
        )
        self.assertNotEqual(other_biz.job_id, first.job_id)

    async def test_pagination_ordering_and_status_filter(self) -> None:
        col = InMemoryJobCollection()
        repo = GenerationJobRepository(collection=col)

        for idx in range(5):
            await repo.create_job(
                GenerationJobCreate(
                    business_id="biz_page",
                    idempotency_key=f"page-key-{idx}",
                    model_id="google/nano-banana",
                    prompt=f"Business scene photo #{idx}",
                    status=(
                        GenerationJobStatus.QUEUED
                        if idx % 2 == 0
                        else GenerationJobStatus.DRAFT_ESTIMATED
                    ),
                )
            )
            col.docs[-1]["created_at"] = datetime(2026, 12, 17, 10, idx, tzinfo=timezone.utc)

        page1 = await repo.list_business_jobs("biz_page", limit=2, offset=0)
        self.assertEqual(page1.total, 5)
        self.assertEqual(len(page1.jobs), 2)
        self.assertTrue(page1.has_more)
        self.assertEqual(page1.jobs[0].idempotency_key, "page-key-4")

        page3 = await repo.list_business_jobs("biz_page", limit=2, offset=4)
        self.assertEqual(len(page3.jobs), 1)
        self.assertFalse(page3.has_more)

        filtered = await repo.list_business_jobs(
            "biz_page", limit=10, offset=0, status=GenerationJobStatus.QUEUED
        )
        self.assertEqual(filtered.total, 3)

    async def test_state_validation_and_transitions(self) -> None:
        with self.assertRaises(ValidationError):
            GenerationJobCreate(
                business_id="biz_state",
                idempotency_key="bad-state",
                model_id="google/nano-banana",
                prompt="Valid prompt",
                status="arbitrary_status",  # type: ignore[arg-type]
            )

        repo = GenerationJobRepository(collection=InMemoryJobCollection())
        job = await repo.create_job(
            GenerationJobCreate(
                business_id="biz_state",
                idempotency_key="flow-1",
                model_id="seedream/5-pro-text-to-image",
                prompt="Hero studio photography",
                status=GenerationJobStatus.DRAFT_ESTIMATED,
            )
        )

        # Illegal jump from draft_estimated -> succeeded
        with self.assertRaises(AppException) as bad_jump:
            await repo.update_job_state(
                job.job_id,
                business_id="biz_state",
                new_status=GenerationJobStatus.SUCCEEDED,
            )
        self.assertEqual(bad_jump.exception.code, "INVALID_JOB_STATE_TRANSITION")

        # Valid lifecycle path
        job = await repo.update_job_state(
            job.job_id, business_id="biz_state", new_status=GenerationJobStatus.QUEUED
        )
        job = await repo.update_job_state(
            job.job_id,
            business_id="biz_state",
            new_status=GenerationJobStatus.SUBMITTED,
            provider_task_id="task_kie_001",
        )
        self.assertIsNotNone(job.submitted_at)
        job = await repo.update_job_state(
            job.job_id, business_id="biz_state", new_status=GenerationJobStatus.WAITING
        )
        job = await repo.update_job_state(
            job.job_id, business_id="biz_state", new_status=GenerationJobStatus.GENERATING
        )
        job = await repo.update_job_state(
            job.job_id, business_id="biz_state", new_status=GenerationJobStatus.INGESTING
        )
        job = await repo.update_job_state(
            job.job_id,
            business_id="biz_state",
            new_status=GenerationJobStatus.SUCCEEDED,
            result_asset_ids=["ast_123"],
            actual_credits=7.0,
        )
        self.assertIsNotNone(job.completed_at)
        self.assertEqual(job.result_asset_ids, ["ast_123"])

        # Terminal state cannot transition further
        with self.assertRaises(AppException) as after_terminal:
            await repo.update_job_state(
                job.job_id, business_id="biz_state", new_status=GenerationJobStatus.FAILED
            )
        self.assertEqual(after_terminal.exception.code, "INVALID_JOB_STATE_TRANSITION")


class TestCuratedKieModelRegistry(unittest.TestCase):
    """Verify curated model metadata, disabled model guards, and indicative pricing rules."""

    def test_registry_metadata_and_indicative_estimate(self) -> None:
        models = KieModelRegistry.list_models(include_disabled=True)
        model_ids = {m.model_id for m in models}
        self.assertIn("seedream/5-pro-text-to-image", model_ids)
        self.assertIn("seedream/5-pro-image-to-image", model_ids)
        self.assertIn("google/nano-banana", model_ids)
        self.assertIn("gpt-image-2", model_ids)
        self.assertIn("gpt-image-1.5", model_ids)
        self.assertIn("flux-2/pro-image-to-image", model_ids)

        serialized = json.dumps([m.model_dump() for m in models])
        self.assertNotIn("Bearer", serialized)
        self.assertNotIn("KIE_AI_API_KEY", serialized)

        estimate = KieModelRegistry.estimate_credits(
            "seedream/5-pro-text-to-image", quality="High"
        )
        self.assertTrue(estimate.is_estimate)
        self.assertEqual(estimate.estimated_credits, 14.0)
        self.assertEqual(estimate.pricing_confidence, "indicative_verified")
        self.assertIn("not a live verified", estimate.pricing_disclaimer.lower())

    def test_disabled_unknown_and_unpriced_models_are_rejected(self) -> None:
        with self.assertRaises(AppException) as unknown:
            KieModelRegistry.validate_model_for_generation("made-up/model")
        self.assertEqual(unknown.exception.code, "UNKNOWN_GENERATION_MODEL")

        for disabled_id in ("gpt-image-2", "gpt-image-1.5"):
            with self.assertRaises(AppException) as disabled:
                KieModelRegistry.validate_model_for_generation(disabled_id)
            self.assertEqual(disabled.exception.code, "MODEL_DISABLED")

        with self.assertRaises(AppException) as unpriced:
            KieModelRegistry.validate_model_for_generation("flux-2/pro-image-to-image")
        self.assertEqual(unpriced.exception.code, "PRICING_UNAVAILABLE")

        flux_meta = KieModelRegistry.get_model("flux-2/pro-image-to-image")
        self.assertFalse(flux_meta.pricing_available)
        self.assertFalse(flux_meta.enabled)


class TestSecureKieClient(unittest.IsolatedAsyncioTestCase):
    """Verify KIE HTTP behavior, retries, error codes, state normalization, and secret redaction."""

    async def test_disabled_or_missing_key_makes_zero_network_requests(self) -> None:
        calls = 0

        def _handler(_request: httpx.Request) -> httpx.Response:
            nonlocal calls
            calls += 1
            return httpx.Response(200, json={"code": 200})

        transport = httpx.MockTransport(_handler)

        # 1. Disabled by default even with key
        client_disabled = KieClient(
            settings=_enabled_settings(KIE_GENERATION_ENABLED=False),
            transport=transport,
        )
        with self.assertRaises(AppException) as ctx_disabled:
            await client_disabled.create_task(
                model_id="google/nano-banana", prompt="Artisan cafe table"
            )
        self.assertEqual(ctx_disabled.exception.code, "KIE_GENERATION_DISABLED")

        with self.assertRaises(AppException) as ctx_disabled_poll:
            await client_disabled.get_task_status("task_1")
        self.assertEqual(ctx_disabled_poll.exception.code, "KIE_GENERATION_DISABLED")

        # 2. Enabled flag but missing key
        client_unconfigured = KieClient(
            settings=_enabled_settings(KIE_AI_API_KEY="", KIE_GENERATION_ENABLED=True),
            transport=transport,
        )
        with self.assertRaises(AppException) as ctx_nokey:
            await client_unconfigured.create_task(
                model_id="google/nano-banana", prompt="Artisan cafe table"
            )
        self.assertEqual(ctx_nokey.exception.code, "KIE_NOT_CONFIGURED")
        self.assertEqual(calls, 0)

    async def test_successful_create_task_and_arbitrary_callback_rejection(self) -> None:
        seen_requests: list[tuple[str, str, dict[str, Any]]] = []

        def _handler(request: httpx.Request) -> httpx.Response:
            self.assertEqual(request.headers.get("Authorization"), "Bearer kie-test-secret-token-xyz")
            body = json.loads(request.content.decode("utf-8"))
            seen_requests.append((request.method, str(request.url), body))
            return httpx.Response(
                200,
                json={"code": 200, "msg": "success", "data": {"taskId": "task_abc123"}},
            )

        client = KieClient(
            settings=_enabled_settings(),
            transport=httpx.MockTransport(_handler),
        )

        with self.assertRaises(AppException) as bad_cb:
            await client.create_task(
                model_id="seedream/5-pro-text-to-image",
                prompt="Modern clinic reception",
                callback_url="https://attacker.example.com/hook",
            )
        self.assertEqual(bad_cb.exception.code, "INVALID_CALLBACK_URL")
        self.assertEqual(len(seen_requests), 0)

        res = await client.create_task(
            model_id="seedream/5-pro-text-to-image",
            prompt="Modern clinic reception",
            aspect_ratio="16:9",
            quality="Basic",
            output_format="PNG",
        )
        self.assertEqual(res.provider_task_id, "task_abc123")
        self.assertEqual(res.normalized_status, GenerationJobStatus.SUBMITTED)
        self.assertEqual(seen_requests[0][0], "POST")
        self.assertTrue(seen_requests[0][1].endswith("/api/v1/jobs/createTask"))

    async def test_status_polling_normalization_and_safe_result_parsing(self) -> None:
        self.assertEqual(normalize_kie_state("waiting"), GenerationJobStatus.WAITING)
        self.assertEqual(normalize_kie_state("queuing"), GenerationJobStatus.WAITING)
        self.assertEqual(normalize_kie_state("generating"), GenerationJobStatus.GENERATING)
        self.assertEqual(normalize_kie_state("success"), GenerationJobStatus.SUCCEEDED)
        self.assertEqual(normalize_kie_state("fail"), GenerationJobStatus.FAILED)
        self.assertEqual(normalize_kie_state("expired"), GenerationJobStatus.EXPIRED)

        def _handler(_request: httpx.Request) -> httpx.Response:
            return httpx.Response(
                200,
                json={
                    "code": 200,
                    "data": {
                        "taskId": "task_ok_1",
                        "state": "success",
                        "resultJson": json.dumps(
                            {
                                "resultUrls": [
                                    "https://cdn.kie.ai/out/valid.png",
                                    "javascript:alert(1)",
                                    "http://insecure.example.com/no.png",
                                ]
                            }
                        ),
                    },
                },
            )

        client = KieClient(settings=_enabled_settings(), transport=httpx.MockTransport(_handler))
        status_res = await client.get_task_status("task_ok_1")
        self.assertEqual(status_res.normalized_status, GenerationJobStatus.SUCCEEDED)
        self.assertEqual(status_res.result_urls, ("https://cdn.kie.ai/out/valid.png",))

    async def test_application_level_errors_inside_http_200_and_http_errors(self) -> None:
        cases = [
            (200, {"code": 401, "msg": "bad key Bearer kie-test-secret-token-xyz"}, "KIE_AUTH_FAILED", 502),
            (200, {"code": 402, "msg": "insufficient credits"}, "KIE_INSUFFICIENT_CREDITS", 402),
            (200, {"code": 422, "msg": "bad params"}, "KIE_VALIDATION_ERROR", 422),
            (200, {"code": 200, "data": {}}, "KIE_MISSING_TASK_ID", 502),
            (401, {"msg": "unauthorized"}, "KIE_AUTH_FAILED", 502),
            (402, {"msg": "no credits"}, "KIE_INSUFFICIENT_CREDITS", 402),
            (422, {"msg": "unprocessable"}, "KIE_VALIDATION_ERROR", 422),
        ]

        for http_status, payload, expected_code, expected_status in cases:
            with self.subTest(http_status=http_status, payload=payload):
                attempts = 0

                def _handler(_request: httpx.Request, s=http_status, p=payload) -> httpx.Response:
                    nonlocal attempts
                    attempts += 1
                    return httpx.Response(s, json=p)

                client = KieClient(
                    settings=_enabled_settings(KIE_MAX_RETRIES=2),
                    transport=httpx.MockTransport(_handler),
                    base_backoff_seconds=0.0,
                )
                with self.assertRaises(AppException) as ctx:
                    await client.create_task(
                        model_id="google/nano-banana",
                        prompt="Cozy restaurant interior",
                    )
                self.assertEqual(ctx.exception.code, expected_code)
                self.assertEqual(ctx.exception.status_code, expected_status)
                self.assertEqual(attempts, 1)  # Permanent errors never retry
                self.assertNotIn("kie-test-secret-token-xyz", ctx.exception.message)

    async def test_invalid_json_responses(self) -> None:
        client_bad_env = KieClient(
            settings=_enabled_settings(KIE_MAX_RETRIES=2),
            transport=httpx.MockTransport(lambda _req: httpx.Response(200, text="<html>oops</html>")),
        )
        with self.assertRaises(AppException) as env_ctx:
            await client_bad_env.get_task_status("task_bad_json")
        self.assertEqual(env_ctx.exception.code, "KIE_INVALID_RESPONSE")

        client_bad_result = KieClient(
            settings=_enabled_settings(),
            transport=httpx.MockTransport(
                lambda _req: httpx.Response(
                    200,
                    json={
                        "code": 200,
                        "data": {"taskId": "task_1", "state": "success", "resultJson": "{not-json"},
                    },
                )
            ),
        )
        with self.assertRaises(AppException) as res_ctx:
            await client_bad_result.get_task_status("task_1")
        self.assertEqual(res_ctx.exception.code, "KIE_INVALID_RESPONSE")

    async def test_retry_boundaries_and_rate_limiting(self) -> None:
        with patch("app.services.kie_client.asyncio.sleep", new_callable=AsyncMock) as mock_sleep:
            # 1. Ambiguous ReadTimeout on createTask MUST NOT retry (only 1 attempt)
            create_timeout_attempts = 0

            def _create_timeout(_req: httpx.Request) -> httpx.Response:
                nonlocal create_timeout_attempts
                create_timeout_attempts += 1
                raise httpx.ReadTimeout("timed out after sending body")

            client_timeout = KieClient(
                settings=_enabled_settings(KIE_MAX_RETRIES=3),
                transport=httpx.MockTransport(_create_timeout),
            )
            with self.assertRaises(AppException) as ctx_timeout:
                await client_timeout.create_task(
                    model_id="google/nano-banana", prompt="Cafe espresso bar"
                )
            self.assertEqual(ctx_timeout.exception.code, "KIE_TIMEOUT_AMBIGUOUS")
            self.assertEqual(create_timeout_attempts, 1)

            # 2. HTTP 500 on createTask MUST NOT retry
            create_500_attempts = 0

            def _create_500(_req: httpx.Request) -> httpx.Response:
                nonlocal create_500_attempts
                create_500_attempts += 1
                return httpx.Response(500, json={"msg": "server error"})

            client_500 = KieClient(
                settings=_enabled_settings(KIE_MAX_RETRIES=3),
                transport=httpx.MockTransport(_create_500),
            )
            with self.assertRaises(AppException) as ctx_500:
                await client_500.create_task(
                    model_id="google/nano-banana", prompt="Cafe espresso bar"
                )
            self.assertEqual(ctx_500.exception.code, "KIE_UPSTREAM_ERROR")
            self.assertEqual(create_500_attempts, 1)

            # 3. Pre-queue 429 on createTask retries with Retry-After then succeeds
            rate_attempts = 0

            def _rate_then_ok(_req: httpx.Request) -> httpx.Response:
                nonlocal rate_attempts
                rate_attempts += 1
                if rate_attempts < 2:
                    return httpx.Response(429, headers={"Retry-After": "1.5"}, json={"code": 429})
                return httpx.Response(
                    200,
                    json={"code": 200, "data": {"taskId": "task_after_429"}},
                )

            client_429 = KieClient(
                settings=_enabled_settings(KIE_MAX_RETRIES=2),
                transport=httpx.MockTransport(_rate_then_ok),
            )
            ok_after_429 = await client_429.create_task(
                model_id="google/nano-banana", prompt="Cafe espresso bar"
            )
            self.assertEqual(ok_after_429.provider_task_id, "task_after_429")
            self.assertEqual(rate_attempts, 2)
            mock_sleep.assert_awaited()

            # 4. get_task_status retries transient Timeout/ConnectError/500 and recovers
            poll_attempts = 0

            def _poll_flaky(_req: httpx.Request) -> httpx.Response:
                nonlocal poll_attempts
                poll_attempts += 1
                if poll_attempts == 1:
                    raise httpx.ConnectError("transient network drop")
                if poll_attempts == 2:
                    return httpx.Response(503, json={"msg": "busy"})
                return httpx.Response(
                    200,
                    json={
                        "code": 200,
                        "data": {"taskId": "task_ok", "state": "generating"},
                    },
                )

            client_poll = KieClient(
                settings=_enabled_settings(KIE_MAX_RETRIES=2),
                transport=httpx.MockTransport(_poll_flaky),
                base_backoff_seconds=0.1,
            )
            polled = await client_poll.get_task_status("task_ok")
            self.assertEqual(poll_attempts, 3)
            self.assertEqual(polled.normalized_status, GenerationJobStatus.GENERATING)

    async def test_secret_redaction_in_logs_and_provider_failures(self) -> None:
        secret = "kie-super-secret-value-777"

        def _fail_handler(_req: httpx.Request) -> httpx.Response:
            return httpx.Response(
                200,
                json={
                    "code": 200,
                    "data": {
                        "taskId": "task_fail_1",
                        "state": "fail",
                        "failCode": "MOD_ERR",
                        "failMsg": f"Upstream failed with Bearer {secret} and token {secret}",
                    },
                },
            )

        client = KieClient(
            settings=_enabled_settings(KIE_AI_API_KEY=secret),
            transport=httpx.MockTransport(_fail_handler),
        )
        with self.assertLogs("shyft_studio.kie_client", level=logging.DEBUG) as _:
            logging.getLogger("shyft_studio.kie_client").debug("Polling task_fail_1")
            res = await client.get_task_status("task_fail_1")

        self.assertEqual(res.normalized_status, GenerationJobStatus.FAILED)
        self.assertEqual(res.provider_error_code, "MOD_ERR")
        self.assertIsNotNone(res.provider_error_message)
        self.assertNotIn(secret, res.provider_error_message or "")

        # Also ensure auth failures never log API key
        client_401 = KieClient(
            settings=_enabled_settings(KIE_AI_API_KEY=secret),
            transport=httpx.MockTransport(
                lambda _req: httpx.Response(200, json={"code": 401, "msg": f"Invalid {secret}"})
            ),
        )
        with self.assertLogs("shyft_studio.kie_client", level=logging.WARNING) as logs:
            with self.assertRaises(AppException) as err:
                await client_401.get_task_status("task_401")
        self.assertEqual(err.exception.code, "KIE_AUTH_FAILED")
        joined_logs = "\n".join(logs.output)
        self.assertNotIn(secret, joined_logs)
        self.assertNotIn(secret, err.exception.message)


if __name__ == "__main__":
    unittest.main()
