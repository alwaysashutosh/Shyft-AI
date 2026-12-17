"""Secure asynchronous client for KIE AI image generation endpoints."""

import asyncio
from dataclasses import dataclass
import json
import logging
import re
from typing import Any, Optional
from urllib.parse import urlparse

import httpx

from app.core.config import Settings, get_settings
from app.core.exceptions import AppException
from app.models.generation_job import sanitize_error_message
from app.schemas.image_generation import GenerationJobStatus
from app.services.kie_model_registry import KieModelRegistry

logger = logging.getLogger("shyft_studio.kie_client")

_AUTH_HEADER_RE = re.compile(r"(Authorization\s*[:=]\s*)(.+)", re.IGNORECASE)


@dataclass(frozen=True)
class KieCreateTaskResult:
    """Normalized provider response returned after task submission."""

    provider_task_id: str
    normalized_status: GenerationJobStatus
    provider_status_raw: str


@dataclass(frozen=True)
class KieTaskStatusResult:
    """Normalized provider response returned from recordInfo polling."""

    provider_task_id: str
    normalized_status: GenerationJobStatus
    provider_state_raw: str
    result_urls: tuple[str, ...] = ()
    provider_error_code: Optional[str] = None
    provider_error_message: Optional[str] = None


def normalize_kie_state(raw_state: Optional[str]) -> GenerationJobStatus:
    """Map KIE task state strings into controlled Shyft GenerationJobStatus values."""
    cleaned = (raw_state or "").strip().lower()
    if cleaned in {"waiting", "queuing", "queued", "pending"}:
        return GenerationJobStatus.WAITING
    if cleaned in {"generating", "processing", "running"}:
        return GenerationJobStatus.GENERATING
    if cleaned in {"success", "succeeded", "completed"}:
        return GenerationJobStatus.SUCCEEDED
    if cleaned in {"fail", "failed", "error"}:
        return GenerationJobStatus.FAILED
    if cleaned in {"expired", "timeout", "timed_out"}:
        return GenerationJobStatus.EXPIRED
    return GenerationJobStatus.WAITING


class KieClient:
    """Async HTTP client wrapping api.kie.ai with secret redaction and bounded retries."""

    def __init__(
        self,
        *,
        settings: Optional[Settings] = None,
        transport: Optional[httpx.AsyncBaseTransport] = None,
        allowed_callback_origin: Optional[str] = None,
        base_backoff_seconds: float = 0.75,
        max_backoff_seconds: float = 8.0,
    ) -> None:
        self._settings = settings or get_settings()
        self._transport = transport
        self._allowed_callback_origin = (
            allowed_callback_origin.strip().rstrip("/") if allowed_callback_origin else None
        )
        self._base_backoff_seconds = max(0.0, base_backoff_seconds)
        self._max_backoff_seconds = max(0.1, max_backoff_seconds)

    def _secret_values(self) -> tuple[str, ...]:
        secrets: list[str] = []
        for candidate in (
            self._settings.KIE_AI_API_KEY.get_secret_value(),
            self._settings.KIE_WEBHOOK_HMAC_KEY.get_secret_value(),
        ):
            stripped = candidate.strip()
            if stripped:
                secrets.append(stripped)
        return tuple(secrets)

    def _redact(self, value: Optional[str]) -> str:
        if not value:
            return ""
        redacted = sanitize_error_message(value) or ""
        redacted = _AUTH_HEADER_RE.sub(r"\1[REDACTED]", redacted)
        for secret in self._secret_values():
            redacted = redacted.replace(secret, "[REDACTED]")
        return redacted

    def _require_ready(self) -> str:
        """Fail fast with zero network traffic when KIE is disabled or unconfigured."""
        if not self._settings.KIE_GENERATION_ENABLED:
            raise AppException(
                message="AI image generation is currently disabled.",
                status_code=503,
                code="KIE_GENERATION_DISABLED",
            )
        api_key = self._settings.KIE_AI_API_KEY.get_secret_value().strip()
        if not api_key:
            raise AppException(
                message="AI image generation provider is not configured.",
                status_code=503,
                code="KIE_NOT_CONFIGURED",
            )
        return api_key

    def _validate_callback_url(self, callback_url: Optional[str]) -> Optional[str]:
        if callback_url is None:
            return None
        cleaned = callback_url.strip()
        if not cleaned:
            return None
        if not self._allowed_callback_origin:
            raise AppException(
                message="Callback URLs are not enabled for image generation requests.",
                status_code=422,
                code="INVALID_CALLBACK_URL",
            )
        parsed = urlparse(cleaned)
        origin = f"{parsed.scheme}://{parsed.netloc}".lower()
        if parsed.scheme != "https" or origin != self._allowed_callback_origin.lower():
            raise AppException(
                message="Callback URL does not match the configured trusted origin.",
                status_code=422,
                code="INVALID_CALLBACK_URL",
            )
        return cleaned

    def _compute_backoff(
        self,
        attempt: int,
        retry_after_header: Optional[str] = None,
    ) -> float:
        if retry_after_header:
            try:
                parsed_delay = float(retry_after_header.strip())
                if parsed_delay >= 0:
                    return min(parsed_delay, self._max_backoff_seconds)
            except ValueError:
                pass
        return min(self._base_backoff_seconds * (2 ** attempt), self._max_backoff_seconds)

    def _build_http_client(self, api_key: str) -> httpx.AsyncClient:
        client_kwargs: dict[str, Any] = {
            "base_url": self._settings.KIE_API_BASE_URL,
            "timeout": httpx.Timeout(self._settings.KIE_REQUEST_TIMEOUT_SECONDS),
            "headers": {
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            "follow_redirects": False,
        }
        if self._transport is not None:
            client_kwargs["transport"] = self._transport
        return httpx.AsyncClient(**client_kwargs)

    @staticmethod
    def _raise_for_status_code(
        code: int,
        *,
        retry_after: Optional[str] = None,
    ) -> None:
        if code in {401, 403}:
            raise AppException(
                message="Image generation provider authentication failed.",
                status_code=502,
                code="KIE_AUTH_FAILED",
            )
        if code == 402:
            raise AppException(
                message="Image generation provider credit balance is insufficient.",
                status_code=402,
                code="KIE_INSUFFICIENT_CREDITS",
            )
        if code == 404:
            raise AppException(
                message="Image generation task was not found on provider.",
                status_code=404,
                code="KIE_TASK_NOT_FOUND",
            )
        if code in {400, 422}:
            raise AppException(
                message="Image generation provider rejected the request parameters.",
                status_code=422,
                code="KIE_VALIDATION_ERROR",
            )
        if code == 429:
            safe_retry = None
            if retry_after:
                try:
                    parsed = float(retry_after.strip())
                    if parsed >= 0:
                        safe_retry = str(parsed)
                except ValueError:
                    safe_retry = None
            details = {"transient": True, "retry_after_seconds": safe_retry} if safe_retry else {"transient": True}
            raise AppException(
                message="Image generation provider rate limit reached. Please try again shortly.",
                status_code=429,
                code="KIE_RATE_LIMITED",
                details=details,
            )
        if code in {500, 502, 503, 504}:
            raise AppException(
                message="Image generation provider is temporarily unavailable.",
                status_code=502,
                code="KIE_UPSTREAM_ERROR",
                details={"transient": True},
            )
        raise AppException(
            message="Image generation provider returned an unexpected error.",
            status_code=502,
            code="KIE_UPSTREAM_ERROR",
        )

    def _parse_json_envelope(self, response: httpx.Response) -> dict[str, Any]:
        """Parse KIE JSON envelope and enforce both HTTP status and body.code checks."""
        retry_after = response.headers.get("Retry-After")
        if response.status_code >= 400:
            self._raise_for_status_code(response.status_code, retry_after=retry_after)

        try:
            body = response.json()
        except ValueError as exc:
            logger.warning("KIE returned non-JSON payload (HTTP %s).", response.status_code)
            raise AppException(
                message="Received an invalid response from image generation provider.",
                status_code=502,
                code="KIE_INVALID_RESPONSE",
            ) from exc

        if not isinstance(body, dict):
            raise AppException(
                message="Received an unexpected response format from image generation provider.",
                status_code=502,
                code="KIE_INVALID_RESPONSE",
            )

        app_code = body.get("code")
        if isinstance(app_code, int) and app_code != 200:
            logger.warning("KIE application error code=%s on HTTP %s.", app_code, response.status_code)
            self._raise_for_status_code(app_code, retry_after=retry_after)

        return body

    @staticmethod
    def _extract_safe_result_urls(
        data: dict[str, Any],
        *,
        require_valid_json_on_success: bool,
    ) -> tuple[str, ...]:
        """Safely decode resultJson without trusting arbitrary nested structures."""
        raw_result_json = data.get("resultJson")
        parsed_result: Any = None

        if isinstance(raw_result_json, str) and raw_result_json.strip():
            try:
                parsed_result = json.loads(raw_result_json)
            except json.JSONDecodeError as exc:
                if require_valid_json_on_success:
                    raise AppException(
                        message="Image generation provider returned malformed result data.",
                        status_code=502,
                        code="KIE_INVALID_RESPONSE",
                    ) from exc
                return ()
        elif isinstance(raw_result_json, dict):
            parsed_result = raw_result_json

        candidate_urls: list[Any] = []
        if isinstance(parsed_result, dict) and isinstance(parsed_result.get("resultUrls"), list):
            candidate_urls.extend(parsed_result["resultUrls"])
        elif isinstance(data.get("output"), dict) and isinstance(data["output"].get("image_url"), str):
            candidate_urls.append(data["output"]["image_url"])

        safe_urls: list[str] = []
        for item in candidate_urls:
            if not isinstance(item, str):
                continue
            trimmed = item.strip()
            parsed_url = urlparse(trimmed)
            if parsed_url.scheme == "https" and bool(parsed_url.netloc):
                safe_urls.append(trimmed)

        return tuple(safe_urls)

    async def create_task(
        self,
        *,
        model_id: str,
        prompt: str,
        aspect_ratio: Optional[str] = None,
        quality: Optional[str] = None,
        output_format: Optional[str] = None,
        input_urls: Optional[list[str]] = None,
        negative_prompt: Optional[str] = None,
        callback_url: Optional[str] = None,
    ) -> KieCreateTaskResult:
        """Submit an image generation task to POST /api/v1/jobs/createTask.

        Never retries on ambiguous timeouts or 5xx responses to avoid duplicate paid tasks.
        """
        api_key = self._require_ready()

        cleaned_prompt = (prompt or "").strip()
        if len(cleaned_prompt) < 3:
            raise AppException(
                message="Image prompt must be at least 3 characters.",
                status_code=422,
                code="INVALID_GENERATION_PARAMETERS",
            )

        input_count = len(input_urls) if input_urls else 0
        spec = KieModelRegistry.validate_model_for_generation(
            model_id,
            aspect_ratio=aspect_ratio,
            quality=quality,
            output_format=output_format,
            input_image_count=input_count,
        )
        if len(cleaned_prompt) > spec.max_prompt_length:
            raise AppException(
                message=f"Image prompt exceeds maximum length of {spec.max_prompt_length} characters.",
                status_code=422,
                code="INVALID_GENERATION_PARAMETERS",
            )

        safe_callback_url = self._validate_callback_url(callback_url)

        task_input: dict[str, Any] = {"prompt": cleaned_prompt}
        resolved_ratio = aspect_ratio or spec.default_aspect_ratio
        if resolved_ratio:
            task_input["aspect_ratio"] = resolved_ratio
        resolved_quality = quality or spec.default_quality
        if resolved_quality and spec.supported_qualities:
            task_input["quality"] = resolved_quality
        resolved_format = output_format or spec.default_output_format
        if resolved_format and spec.supported_output_formats:
            task_input["output_format"] = resolved_format
        if negative_prompt and negative_prompt.strip():
            task_input["negative_prompt"] = negative_prompt.strip()
        if input_urls:
            task_input["input_urls"] = list(input_urls)

        payload: dict[str, Any] = {
            "model": spec.model_id,
            "input": task_input,
        }
        if safe_callback_url:
            payload["callBackUrl"] = safe_callback_url

        max_attempts = 1 + self._settings.KIE_MAX_RETRIES
        async with self._build_http_client(api_key) as client:
            for attempt in range(max_attempts):
                try:
                    response = await client.post("/api/v1/jobs/createTask", json=payload)
                except httpx.ConnectError as exc:
                    logger.warning("KIE connect error on createTask (attempt %s): %s", attempt + 1, exc.__class__.__name__)
                    if attempt + 1 < max_attempts:
                        await asyncio.sleep(self._compute_backoff(attempt))
                        continue
                    raise AppException(
                        message="Unable to connect to image generation provider.",
                        status_code=503,
                        code="KIE_CONNECTION_ERROR",
                    ) from exc
                except httpx.TimeoutException as exc:
                    # Never retry createTask after an ambiguous timeout — provider may have charged & queued it.
                    logger.warning("KIE ambiguous timeout on createTask: %s", exc.__class__.__name__)
                    raise AppException(
                        message="Image generation submission timed out before confirmation; please check status before retrying.",
                        status_code=504,
                        code="KIE_TIMEOUT_AMBIGUOUS",
                    ) from exc
                except httpx.RequestError as exc:
                    logger.warning("KIE transport error on createTask: %s", exc.__class__.__name__)
                    raise AppException(
                        message="Image generation submission failed due to a network error.",
                        status_code=502,
                        code="KIE_CONNECTION_ERROR",
                    ) from exc

                try:
                    body = self._parse_json_envelope(response)
                except AppException as exc:
                    # Pre-queue 429 rejection does not enter KIE queue; safe to retry within bounds.
                    if exc.code == "KIE_RATE_LIMITED" and attempt + 1 < max_attempts:
                        retry_after = (exc.details or {}).get("retry_after_seconds")
                        await asyncio.sleep(self._compute_backoff(attempt, retry_after))
                        continue
                    raise

                data = body.get("data")
                task_id = data.get("taskId") if isinstance(data, dict) else None
                if not isinstance(task_id, str) or not task_id.strip():
                    raise AppException(
                        message="Image generation provider did not return a valid task identifier.",
                        status_code=502,
                        code="KIE_MISSING_TASK_ID",
                    )

                return KieCreateTaskResult(
                    provider_task_id=task_id.strip(),
                    normalized_status=GenerationJobStatus.SUBMITTED,
                    provider_status_raw=str(body.get("msg") or "success"),
                )

        raise AppException(
            message="Image generation provider rate limit reached.",
            status_code=429,
            code="KIE_RATE_LIMITED",
        )

    async def get_task_status(self, provider_task_id: str) -> KieTaskStatusResult:
        """Poll GET /api/v1/jobs/recordInfo?taskId=... and normalize state and outputs."""
        api_key = self._require_ready()

        cleaned_task_id = (provider_task_id or "").strip()
        if not cleaned_task_id:
            raise AppException(
                message="Provider task identifier is required.",
                status_code=422,
                code="KIE_INVALID_TASK_ID",
            )

        max_attempts = 1 + self._settings.KIE_MAX_RETRIES
        async with self._build_http_client(api_key) as client:
            for attempt in range(max_attempts):
                try:
                    response = await client.get(
                        "/api/v1/jobs/recordInfo",
                        params={"taskId": cleaned_task_id},
                    )
                except httpx.TimeoutException as exc:
                    logger.warning("KIE timeout polling recordInfo (attempt %s).", attempt + 1)
                    if attempt + 1 < max_attempts:
                        await asyncio.sleep(self._compute_backoff(attempt))
                        continue
                    raise AppException(
                        message="Timed out while checking image generation status.",
                        status_code=504,
                        code="KIE_TIMEOUT",
                    ) from exc
                except httpx.RequestError as exc:
                    logger.warning("KIE connection error polling recordInfo: %s", exc.__class__.__name__)
                    if attempt + 1 < max_attempts:
                        await asyncio.sleep(self._compute_backoff(attempt))
                        continue
                    raise AppException(
                        message="Unable to reach image generation provider.",
                        status_code=503,
                        code="KIE_CONNECTION_ERROR",
                    ) from exc

                try:
                    body = self._parse_json_envelope(response)
                except AppException as exc:
                    is_transient = bool((exc.details or {}).get("transient"))
                    if is_transient and attempt + 1 < max_attempts:
                        retry_after = (exc.details or {}).get("retry_after_seconds")
                        await asyncio.sleep(self._compute_backoff(attempt, retry_after))
                        continue
                    raise

                data = body.get("data")
                if not isinstance(data, dict):
                    raise AppException(
                        message="Image generation provider returned malformed task details.",
                        status_code=502,
                        code="KIE_INVALID_RESPONSE",
                    )

                raw_state = data.get("state") or data.get("status")
                if not isinstance(raw_state, str) or not raw_state.strip():
                    raise AppException(
                        message="Image generation provider omitted task state.",
                        status_code=502,
                        code="KIE_INVALID_RESPONSE",
                    )

                normalized_status = normalize_kie_state(raw_state)
                result_urls = self._extract_safe_result_urls(
                    data,
                    require_valid_json_on_success=(normalized_status == GenerationJobStatus.SUCCEEDED),
                )

                raw_fail_code = data.get("failCode")
                raw_fail_msg = data.get("failMsg")
                return KieTaskStatusResult(
                    provider_task_id=str(data.get("taskId") or cleaned_task_id),
                    normalized_status=normalized_status,
                    provider_state_raw=raw_state.strip(),
                    result_urls=result_urls,
                    provider_error_code=str(raw_fail_code).strip() if raw_fail_code else None,
                    provider_error_message=self._redact(raw_fail_msg) if raw_fail_msg else None,
                )

        raise AppException(
            message="Unable to retrieve image generation status.",
            status_code=502,
            code="KIE_UPSTREAM_ERROR",
        )
