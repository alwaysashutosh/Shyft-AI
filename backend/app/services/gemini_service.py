"""Reusable Google Gen AI SDK service with structured JSON output and bounded retries."""

import asyncio
import logging
from typing import TypeVar

from google import genai
from google.genai import types
from pydantic import BaseModel, ValidationError

from app.core.config import Settings, get_settings

logger = logging.getLogger("shyft_studio.gemini")

SchemaT = TypeVar("SchemaT", bound=BaseModel)


class GeminiUnavailableError(Exception):
    """Internal error raised when Gemini is unconfigured, timed out, or fails validation."""


class GeminiService:
    """Wrapper around Google Gen AI SDK supporting structured JSON outputs."""

    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()
        self._client: genai.Client | None = None

    @property
    def is_configured(self) -> bool:
        """Return True when a Gemini API key is configured."""
        return self._settings.is_gemini_configured

    def _get_client(self) -> genai.Client:
        if not self.is_configured:
            raise GeminiUnavailableError("Gemini API key is not configured.")
        if self._client is None:
            timeout_ms = int(self._settings.GEMINI_TIMEOUT_SECONDS * 1000)
            self._client = genai.Client(
                api_key=self._settings.GEMINI_API_KEY,
                http_options=types.HttpOptions(timeout=timeout_ms),
            )
        return self._client

    async def generate_structured_json(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        response_schema: type[SchemaT],
        temperature: float = 0.35,
    ) -> SchemaT:
        """Call Gemini with structured JSON schema enforcement and bounded retries."""
        client = self._get_client()
        max_attempts = max(1, self._settings.GEMINI_MAX_RETRIES)
        last_error: Exception | None = None

        config = types.GenerateContentConfig(
            system_instruction=system_prompt,
            temperature=temperature,
            response_mime_type="application/json",
            response_schema=response_schema,
        )

        for attempt in range(1, max_attempts + 1):
            try:
                response = await asyncio.wait_for(
                    client.aio.models.generate_content(
                        model=self._settings.GEMINI_MODEL,
                        contents=user_prompt,
                        config=config,
                    ),
                    timeout=self._settings.GEMINI_TIMEOUT_SECONDS,
                )

                parsed = getattr(response, "parsed", None)
                if isinstance(parsed, response_schema):
                    return parsed
                if parsed is not None:
                    return response_schema.model_validate(parsed)

                raw_text = (getattr(response, "text", None) or "").strip()
                if not raw_text:
                    raise ValueError("Empty response received from Gemini.")

                return response_schema.model_validate_json(raw_text)
            except (asyncio.TimeoutError, ValidationError, ValueError, Exception) as exc:
                last_error = exc
                logger.warning(
                    "Gemini attempt %d/%d failed (%s).",
                    attempt,
                    max_attempts,
                    exc.__class__.__name__,
                )
                if attempt < max_attempts:
                    await asyncio.sleep(0.4 * attempt)

        raise GeminiUnavailableError(
            f"Gemini structured generation failed after {max_attempts} attempt(s): "
            f"{last_error.__class__.__name__ if last_error else 'UnknownError'}"
        )
