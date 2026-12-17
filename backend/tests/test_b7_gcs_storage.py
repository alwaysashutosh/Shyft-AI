"""Unit tests for B7 GCS asset storage abstraction and HTTP asset delivery."""

import io
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from fastapi import UploadFile
from fastapi.testclient import TestClient
from pydantic import ValidationError
from pymongo.errors import PyMongoError
from starlette.datastructures import Headers

from app.core.config import Settings
from app.core.exceptions import AppException
from app.main import app
from app.services.asset_service import AssetService
from app.services.business_service import BusinessService
from app.services.storage_backend import (
    AssetStorageNotFoundError,
    AssetStorageSecurityError,
    GCSAssetStorage,
)
from tests.test_b2_4_generation_pipeline import _sample_business

VALID_PNG_BYTES = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
    b"\x08\x06\x00\x00\x00\x1f\x15c4\x00\x00\x00\x0bIDATx\x9cc\x00\x01\x00"
    b"\x00\x05\x00\x01\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82"
)


class _FakeBlob:
    def __init__(self, store: dict[str, tuple[bytes, str]], object_name: str) -> None:
        self._store = store
        self._object_name = object_name

    def upload_from_string(self, data: bytes, content_type: str = "application/octet-stream") -> None:
        self._store[self._object_name] = (bytes(data), content_type)

    def exists(self) -> bool:
        return self._object_name in self._store

    def download_as_bytes(self) -> bytes:
        if self._object_name not in self._store:
            raise AssetStorageNotFoundError("Missing blob")
        return self._store[self._object_name][0]

    def delete(self) -> None:
        self._store.pop(self._object_name, None)


class _FakeBucket:
    def __init__(self, store: dict[str, tuple[bytes, str]]) -> None:
        self._store = store

    def blob(self, object_name: str) -> _FakeBlob:
        return _FakeBlob(self._store, object_name)


class _FakeGCSClient:
    def __init__(self) -> None:
        self.store: dict[str, tuple[bytes, str]] = {}

    def bucket(self, _bucket_name: str) -> _FakeBucket:
        return _FakeBucket(self.store)


class TestB7GCSConfigAndStorage(unittest.TestCase):
    """Verify Settings validation and GCSAssetStorage contract."""

    def test_settings_requires_bucket_when_gcs_selected(self) -> None:
        with self.assertRaises(ValidationError):
            Settings(_env_file=None, ASSET_STORAGE_PROVIDER="gcs", GCS_BUCKET_NAME="")

        valid = Settings(
            _env_file=None,
            ASSET_STORAGE_PROVIDER="gcs",
            GCS_BUCKET_NAME="shyft-studio-assets-test",
            GCS_ASSET_PREFIX="/assets/",
        )
        self.assertTrue(valid.is_gcs_configured)
        self.assertEqual(valid.GCS_ASSET_PREFIX, "assets")

    def test_gcs_storage_roundtrip_and_traversal_guards(self) -> None:
        client = _FakeGCSClient()
        storage = GCSAssetStorage("shyft-test-bucket", prefix="assets", client=client)
        self.assertEqual(storage.provider_name, "gcs")

        stored = storage.save_bytes("ast_sample123.png", VALID_PNG_BYTES, content_type="image/png")
        self.assertEqual(stored.storage_provider, "gcs")
        self.assertEqual(stored.storage_key, "ast_sample123.png")
        self.assertIn("assets/ast_sample123.png", client.store)

        self.assertTrue(storage.exists("ast_sample123.png"))
        self.assertTrue(storage.exists("assets/ast_sample123.png"))
        self.assertEqual(storage.read_bytes("ast_sample123.png"), VALID_PNG_BYTES)

        for bad_key in ("../secret.png", "/etc/passwd", "C:\\foo.png", "bad\x00.png", ""):
            with self.assertRaises(AssetStorageSecurityError):
                storage.read_bytes(bad_key)

        self.assertTrue(storage.delete("ast_sample123.png"))
        self.assertFalse(storage.delete("ast_sample123.png"))
        with self.assertRaises(AssetStorageNotFoundError):
            storage.read_bytes("ast_sample123.png")


class TestB7GCSAssetServiceAndDelivery(unittest.IsolatedAsyncioTestCase):
    """Verify AssetService upload, rollback, and public HTTP streaming over GCS."""

    async def asyncTearDown(self) -> None:
        AssetService.set_storage(None)

    async def test_upload_rollback_and_public_streaming(self) -> None:
        fake_client = _FakeGCSClient()
        gcs_storage = GCSAssetStorage("shyft-test-bucket", prefix="assets", client=fake_client)
        AssetService.set_storage(gcs_storage)

        saved_docs: dict[str, dict] = {}
        mock_collection = MagicMock()

        async def _insert_one(doc: dict) -> None:
            saved_docs[doc["asset_id"]] = doc

        async def _find_one(query: dict) -> dict | None:
            return saved_docs.get(query.get("asset_id"))

        mock_collection.insert_one = AsyncMock(side_effect=_insert_one)
        mock_collection.find_one = AsyncMock(side_effect=_find_one)

        upload = UploadFile(
            file=io.BytesIO(VALID_PNG_BYTES),
            filename="hero.png",
            headers=Headers({"content-type": "image/png"}),
        )

        with (
            patch.object(BusinessService, "get_business_by_id", AsyncMock(return_value=_sample_business())),
            patch.object(AssetService, "_get_collection", return_value=mock_collection),
        ):
            created = await AssetService.upload_image(
                file=upload,
                business_id="biz_test_001",
                website_id="web_test_001",
            )
            self.assertEqual(created.storage_provider, "gcs")
            self.assertTrue(gcs_storage.exists(created.storage_key or ""))

            # Test public GET /api/v1/assets/{asset_id} streaming from GCS
            client = TestClient(app)
            resp = client.get(f"/api/v1/assets/{created.asset_id}")
            self.assertEqual(resp.status_code, 200)
            self.assertEqual(resp.headers["content-type"], "image/png")
            self.assertEqual(resp.headers.get("cache-control"), "public, max-age=86400")
            self.assertEqual(resp.content, VALID_PNG_BYTES)

            # Missing object returns 404 ASSET_FILE_MISSING
            gcs_storage.delete(created.storage_key or "")
            missing_resp = client.get(f"/api/v1/assets/{created.asset_id}")
            self.assertEqual(missing_resp.status_code, 404)

        # Rollback on DB insert failure leaves bucket empty
        failing_collection = MagicMock()
        failing_collection.insert_one = AsyncMock(side_effect=PyMongoError("db down"))
        upload_fail = UploadFile(
            file=io.BytesIO(VALID_PNG_BYTES),
            filename="fail.png",
            headers=Headers({"content-type": "image/png"}),
        )
        with (
            patch.object(BusinessService, "get_business_by_id", AsyncMock(return_value=_sample_business())),
            patch.object(AssetService, "_get_collection", return_value=failing_collection),
        ):
            with self.assertRaises(AppException) as ctx:
                await AssetService.upload_image(file=upload_fail, business_id="biz_test_001")
            self.assertEqual(ctx.exception.code, "DATABASE_WRITE_FAILED")
            self.assertEqual(fake_client.store, {})
