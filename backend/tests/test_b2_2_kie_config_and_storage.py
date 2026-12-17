"""Unit and regression tests for Track B2.2: KIE config, storage abstraction, and asset compatibility."""

from datetime import datetime, timezone
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from fastapi import UploadFile
from fastapi.testclient import TestClient
from pydantic import ValidationError
from pymongo.errors import PyMongoError
from starlette.datastructures import Headers

from app.core.config import Settings
from app.core.dependencies import get_current_user
from app.core.exceptions import AppException
from app.main import app
from app.models.asset import build_asset_document, serialize_asset_document
from app.services.asset_service import MAX_IMAGE_BYTES, AssetService
from app.services.business_service import BusinessService
from app.services.storage_backend import (
    AssetStorageNotFoundError,
    AssetStorageSecurityError,
    LocalDiskAssetStorage,
)
from tests.auth_test_utils import sample_test_user
from tests.test_b2_4_generation_pipeline import _sample_business

VALID_PNG_BYTES = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
    b"\x08\x06\x00\x00\x00\x1f\x15c4\x00\x00\x00\x0bIDATx\x9cc\x00\x01\x00"
    b"\x00\x05\x00\x01\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82"
)
VALID_JPEG_BYTES = b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00\xff\xd9"
VALID_WEBP_BYTES = b"RIFF\x14\x00\x00\x00WEBPVP8 \x08\x00\x00\x00\x00\x00\x00\x00"


def _make_upload_file(filename: str, data: bytes, content_type: str) -> UploadFile:
    return UploadFile(
        file=io.BytesIO(data),
        filename=filename,
        headers=Headers({"content-type": content_type}),
    )


class TestKieSettingsConfiguration(unittest.TestCase):
    """Validate optional KIE settings, defaults, and secret non-exposure."""

    def test_settings_missing_kie_key_loads_safely_and_disabled(self) -> None:
        settings = Settings(_env_file=None, KIE_AI_API_KEY="", KIE_WEBHOOK_HMAC_KEY="")
        self.assertFalse(settings.is_kie_configured)
        self.assertFalse(settings.KIE_GENERATION_ENABLED)
        self.assertFalse(settings.is_kie_generation_enabled)
        self.assertEqual(settings.KIE_API_BASE_URL, "https://api.kie.ai")
        self.assertEqual(settings.KIE_REQUEST_TIMEOUT_SECONDS, 30.0)
        self.assertEqual(settings.KIE_MAX_RETRIES, 2)
        self.assertEqual(settings.ASSET_STORAGE_PROVIDER, "local")

    def test_settings_configured_kie_key_still_disabled_by_default(self) -> None:
        secret = "kie-secret-should-never-leak-12345"
        hmac_secret = "hmac-secret-should-never-leak-67890"
        settings = Settings(
            _env_file=None,
            KIE_AI_API_KEY=secret,
            KIE_WEBHOOK_HMAC_KEY=hmac_secret,
        )
        self.assertTrue(settings.is_kie_configured)
        self.assertFalse(settings.KIE_GENERATION_ENABLED)
        self.assertFalse(settings.is_kie_generation_enabled)

        dumped = json.dumps(settings.model_dump())
        dumped_json = settings.model_dump_json()
        self.assertNotIn(secret, dumped)
        self.assertNotIn(secret, dumped_json)
        self.assertNotIn(secret, repr(settings))
        self.assertNotIn(secret, str(settings))
        self.assertNotIn(hmac_secret, dumped_json)
        self.assertNotIn(hmac_secret, repr(settings))

    def test_settings_enabled_flag_requires_key(self) -> None:
        disabled_without_key = Settings(
            _env_file=None, KIE_GENERATION_ENABLED=True, KIE_AI_API_KEY=""
        )
        self.assertFalse(disabled_without_key.is_kie_generation_enabled)

        enabled_with_key = Settings(
            _env_file=None, KIE_GENERATION_ENABLED=True, KIE_AI_API_KEY="valid-key"
        )
        self.assertTrue(enabled_with_key.is_kie_generation_enabled)

    def test_settings_rejects_unsafe_kie_base_url(self) -> None:
        with self.assertRaises(ValidationError):
            Settings(_env_file=None, KIE_API_BASE_URL="http://insecure.example.com")

        loopback = Settings(_env_file=None, KIE_API_BASE_URL="http://127.0.0.1:9000/")
        self.assertEqual(loopback.KIE_API_BASE_URL, "http://127.0.0.1:9000")

    def test_health_endpoint_does_not_expose_kie_secrets(self) -> None:
        with TestClient(app) as client:
            res = client.get("/api/v1/health")
            self.assertEqual(res.status_code, 200)
            body = res.text
            self.assertNotIn("KIE_AI_API_KEY", body)
            self.assertNotIn("KIE_WEBHOOK_HMAC_KEY", body)


class TestLocalDiskAssetStorage(unittest.TestCase):
    """Validate save, read, exists, delete, and path traversal protection."""

    def test_save_read_exists_and_delete(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            storage = LocalDiskAssetStorage(Path(tmp_dir))
            stored = storage.save_bytes(
                "ast_test123.png",
                VALID_PNG_BYTES,
                content_type="image/png",
            )
            self.assertEqual(stored.storage_provider, "local")
            self.assertEqual(stored.storage_key, "ast_test123.png")
            self.assertEqual(stored.size_bytes, len(VALID_PNG_BYTES))
            self.assertTrue(storage.exists("ast_test123.png"))

            resolved = storage.resolve_path("ast_test123.png")
            self.assertEqual(resolved.read_bytes(), VALID_PNG_BYTES)
            self.assertEqual(storage.read_bytes("ast_test123.png"), VALID_PNG_BYTES)

            self.assertTrue(storage.delete("ast_test123.png"))
            self.assertFalse(storage.exists("ast_test123.png"))
            self.assertFalse(storage.delete("ast_test123.png"))

            with self.assertRaises(AssetStorageNotFoundError):
                storage.resolve_path("ast_missing.png")

    def test_path_traversal_attempts_are_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            storage = LocalDiskAssetStorage(Path(tmp_dir))
            bad_keys = [
                "../escape.png",
                "..\\escape.png",
                "sub/../../escape.png",
                "/etc/passwd",
                "C:\\temp\\evil.png",
                ".",
                "",
                "bad\x00.png",
            ]
            for key in bad_keys:
                with self.subTest(key=key):
                    with self.assertRaises(AssetStorageSecurityError):
                        storage.save_bytes(key, VALID_PNG_BYTES)
                    with self.assertRaises(AssetStorageSecurityError):
                        storage.resolve_path(key)
                    with self.assertRaises(AssetStorageSecurityError):
                        storage.read_bytes(key)
                    with self.assertRaises(AssetStorageSecurityError):
                        storage.exists(key)
                    with self.assertRaises(AssetStorageSecurityError):
                        storage.delete(key)


class TestAssetMetadataCompatibility(unittest.TestCase):
    """Verify backward-compatible serialization for legacy and extended asset docs."""

    def test_legacy_asset_document_serializes_with_safe_defaults(self) -> None:
        now = datetime.now(timezone.utc)
        legacy_doc = {
            "_id": "ast_legacy001",
            "asset_id": "ast_legacy001",
            "business_id": "biz_123",
            "website_id": None,
            "filename": "storefront.jpg",
            "storage_filename": "ast_legacy001.jpg",
            "content_type": "image/jpeg",
            "size_bytes": 2048,
            "url": "/api/v1/assets/ast_legacy001",
            "created_at": now,
        }
        serialized = serialize_asset_document(legacy_doc)
        self.assertEqual(serialized.asset_id, "ast_legacy001")
        self.assertEqual(serialized.source, "upload")
        self.assertEqual(serialized.storage_provider, "local")
        self.assertEqual(serialized.storage_key, "ast_legacy001.jpg")
        self.assertIsNone(serialized.generation_job_id)
        self.assertIsNone(serialized.generation_metadata)

    def test_sensitive_fields_are_stripped_from_generation_metadata(self) -> None:
        doc = build_asset_document(
            asset_id="ast_kie001",
            business_id="biz_123",
            website_id="web_123",
            filename="hero.png",
            storage_filename="ast_kie001.png",
            content_type="image/png",
            size_bytes=4096,
            url="/api/v1/assets/ast_kie001",
            source="kie_ai",
            storage_provider="local",
            storage_key="ast_kie001.png",
            generation_job_id="job_abc123",
            generation_metadata={
                "model": "seedream/5-pro-text-to-image",
                "aspect_ratio": "16:9",
                "temp_result_url": "https://cdn.example.com/temp.png",
                "api_key": "secret",
                "auth_token": "secret",
            },
        )
        serialized = serialize_asset_document(doc)
        self.assertEqual(serialized.source, "kie_ai")
        self.assertEqual(serialized.generation_job_id, "job_abc123")
        self.assertEqual(
            serialized.generation_metadata,
            {"model": "seedream/5-pro-text-to-image", "aspect_ratio": "16:9"},
        )


class TestAssetServiceStorageIntegration(unittest.IsolatedAsyncioTestCase):
    """Verify AssetService validation, rollback cleanup, missing files, and endpoints."""

    def tearDown(self) -> None:
        app.dependency_overrides.clear()
        AssetService.set_storage(None)

    async def test_upload_validates_formats_sizes_and_persists_with_local_storage(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            storage = LocalDiskAssetStorage(Path(tmp_dir))
            AssetService.set_storage(storage)

            inserted_docs: list[dict] = []
            mock_collection = MagicMock()

            async def _insert_one(doc: dict) -> None:
                inserted_docs.append(doc)

            async def _find_one(query: dict) -> dict | None:
                for doc in inserted_docs:
                    if doc["asset_id"] == query["asset_id"]:
                        return doc
                return None

            mock_collection.insert_one = AsyncMock(side_effect=_insert_one)
            mock_collection.find_one = AsyncMock(side_effect=_find_one)

            with (
                patch.object(BusinessService, "get_business_by_id", AsyncMock(return_value={})),
                patch.object(AssetService, "_get_collection", return_value=mock_collection),
            ):
                # 1. PNG / JPEG / WEBP uploads succeed
                for name, raw, mime in (
                    ("photo.png", VALID_PNG_BYTES, "image/png"),
                    ("photo.jpg", VALID_JPEG_BYTES, "image/jpeg"),
                    ("photo.webp", VALID_WEBP_BYTES, "image/webp"),
                ):
                    asset = await AssetService.upload_image(
                        file=_make_upload_file(name, raw, mime),
                        business_id="biz_abc",
                        website_id="web_abc",
                    )
                    self.assertTrue(asset.url.startswith("/api/v1/assets/ast_"))
                    self.assertEqual(asset.source, "upload")
                    self.assertEqual(asset.storage_provider, "local")
                    resolved_path, resolved_mime, _ = await AssetService.get_asset_file(asset.asset_id)
                    self.assertEqual(resolved_mime, mime)
                    self.assertEqual(resolved_path.read_bytes(), raw)

                # 2. Unsupported MIME type
                with self.assertRaises(AppException) as ctx_svg:
                    await AssetService.upload_image(
                        file=_make_upload_file("icon.svg", b"<svg></svg>", "image/svg+xml"),
                        business_id="biz_abc",
                    )
                self.assertEqual(ctx_svg.exception.code, "UNSUPPORTED_FILE_TYPE")

                # 3. Magic-byte mismatch
                with self.assertRaises(AppException) as ctx_magic:
                    await AssetService.upload_image(
                        file=_make_upload_file("evil.png", b"<script>alert(1)</script>", "image/png"),
                        business_id="biz_abc",
                    )
                self.assertEqual(ctx_magic.exception.code, "INVALID_IMAGE_CONTENT")

                # 4. File size > 5 MB
                oversized = VALID_PNG_BYTES + (b"\x00" * MAX_IMAGE_BYTES)
                with self.assertRaises(AppException) as ctx_size:
                    await AssetService.upload_image(
                        file=_make_upload_file("huge.png", oversized, "image/png"),
                        business_id="biz_abc",
                    )
                self.assertEqual(ctx_size.exception.status_code, 413)
                self.assertEqual(ctx_size.exception.code, "FILE_TOO_LARGE")

    async def test_database_insert_failure_cleans_up_stored_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            storage = LocalDiskAssetStorage(Path(tmp_dir))
            AssetService.set_storage(storage)

            mock_collection = MagicMock()
            mock_collection.insert_one = AsyncMock(side_effect=PyMongoError("write failed"))

            with (
                patch.object(BusinessService, "get_business_by_id", AsyncMock(return_value={})),
                patch.object(AssetService, "_get_collection", return_value=mock_collection),
            ):
                with self.assertRaises(AppException) as ctx:
                    await AssetService.upload_image(
                        file=_make_upload_file("rollback.png", VALID_PNG_BYTES, "image/png"),
                        business_id="biz_abc",
                    )
                self.assertEqual(ctx.exception.status_code, 503)
                self.assertEqual(ctx.exception.code, "DATABASE_WRITE_FAILED")
                self.assertEqual(list(Path(tmp_dir).iterdir()), [])

    async def test_missing_or_traversal_asset_record_returns_404(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            storage = LocalDiskAssetStorage(Path(tmp_dir))
            AssetService.set_storage(storage)

            mock_collection = MagicMock()
            mock_collection.find_one = AsyncMock(
                side_effect=[
                    None,
                    {
                        "asset_id": "ast_missing_file",
                        "business_id": "biz_1",
                        "filename": "gone.png",
                        "storage_filename": "ast_missing_file.png",
                        "content_type": "image/png",
                    },
                    {
                        "asset_id": "ast_evil_path",
                        "business_id": "biz_1",
                        "filename": "evil.png",
                        "storage_filename": "../../etc/passwd",
                        "content_type": "image/png",
                    },
                ]
            )

            with patch.object(AssetService, "_get_collection", return_value=mock_collection):
                with self.assertRaises(AppException) as missing_doc:
                    await AssetService.get_asset_file("ast_nope")
                self.assertEqual(missing_doc.exception.code, "ASSET_NOT_FOUND")

                with self.assertRaises(AppException) as missing_file:
                    await AssetService.get_asset_file("ast_missing_file")
                self.assertEqual(missing_file.exception.code, "ASSET_FILE_MISSING")

                with self.assertRaises(AppException) as traversal_file:
                    await AssetService.get_asset_file("ast_evil_path")
                self.assertEqual(traversal_file.exception.code, "ASSET_FILE_MISSING")


class TestAssetAPIEndpointsRegression(unittest.TestCase):
    """Verify FastAPI /api/v1/assets upload, list, and binary retrieval with temp storage."""

    def tearDown(self) -> None:
        app.dependency_overrides.clear()
        AssetService.set_storage(None)

    def test_upload_list_and_get_endpoints(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            AssetService.set_storage(LocalDiskAssetStorage(Path(tmp_dir)))
            stored_docs: list[dict] = []

            mock_collection = MagicMock()

            async def _insert_one(doc: dict) -> None:
                stored_docs.append(doc)

            async def _find_one(query: dict) -> dict | None:
                for d in stored_docs:
                    if d["asset_id"] == query["asset_id"]:
                        return d
                return None

            mock_cursor = MagicMock()
            mock_cursor.sort.return_value = mock_cursor
            mock_cursor.to_list = AsyncMock(side_effect=lambda length=50: list(stored_docs))

            mock_collection.insert_one = AsyncMock(side_effect=_insert_one)
            mock_collection.find_one = AsyncMock(side_effect=_find_one)
            mock_collection.find = MagicMock(return_value=mock_cursor)

            app.dependency_overrides[get_current_user] = lambda: sample_test_user("usr_test_owner")
            with (
                patch.object(
                    BusinessService,
                    "get_business_by_id",
                    AsyncMock(return_value=_sample_business("biz_demo", owner_user_id="usr_test_owner")),
                ),
                patch.object(AssetService, "_get_collection", return_value=mock_collection),
                TestClient(app) as client,
            ):
                up_res = client.post(
                    "/api/v1/assets/upload",
                    data={"business_id": "biz_demo", "website_id": "web_demo"},
                    files={"file": ("cafe.png", VALID_PNG_BYTES, "image/png")},
                )
                self.assertEqual(up_res.status_code, 201, up_res.text)
                asset = up_res.json()
                self.assertEqual(asset["url"], f"/api/v1/assets/{asset['asset_id']}")
                self.assertEqual(asset["source"], "upload")
                self.assertEqual(asset["storage_provider"], "local")

                list_res = client.get("/api/v1/assets/business/biz_demo")
                self.assertEqual(list_res.status_code, 200, list_res.text)
                self.assertEqual(len(list_res.json()["assets"]), 1)

                get_res = client.get(asset["url"])
                self.assertEqual(get_res.status_code, 200)
                self.assertEqual(get_res.headers["content-type"], "image/png")
                self.assertEqual(get_res.content, VALID_PNG_BYTES)


if __name__ == "__main__":
    unittest.main()
