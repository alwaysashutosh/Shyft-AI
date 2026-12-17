"""Core configuration settings for the Shyft Studio backend."""

from functools import lru_cache
from typing import Any, List, Literal
from urllib.parse import urlparse

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    APP_NAME: str = "Shyft Studio API"
    APP_VERSION: str = "0.1.0"
    ENVIRONMENT: str = Field(default="development")
    LOG_LEVEL: str = Field(default="INFO")
    API_V1_PREFIX: str = "/api/v1"

    # Database
    MONGODB_URI: str = Field(default="")
    DATABASE_NAME: str = Field(default="shyft_studio")
    MONGODB_SERVER_SELECTION_TIMEOUT_MS: int = Field(default=3000, ge=500, le=30000)

    # AI Integration
    GEMINI_API_KEY: str = Field(default="")
    GEMINI_MODEL: str = Field(default="gemini-2.5-flash")
    GEMINI_TIMEOUT_SECONDS: float = Field(default=15.0, ge=2.0, le=60.0)
    GEMINI_MAX_RETRIES: int = Field(default=2, ge=1, le=4)

    # KIE AI Image Generation (disabled by default; secrets never serialized or logged)
    KIE_AI_API_KEY: SecretStr = Field(default=SecretStr(""), repr=False, exclude=True)
    KIE_API_BASE_URL: str = Field(default="https://api.kie.ai")
    KIE_REQUEST_TIMEOUT_SECONDS: float = Field(default=30.0, ge=2.0, le=120.0)
    KIE_MAX_RETRIES: int = Field(default=2, ge=0, le=5)
    KIE_WEBHOOK_HMAC_KEY: SecretStr = Field(default=SecretStr(""), repr=False, exclude=True)
    KIE_GENERATION_ENABLED: bool = Field(default=False)
    KIE_STATUS_POLL_COOLDOWN_SECONDS: float = Field(default=5.0, ge=0.0, le=60.0)
    KIE_JOB_RATE_LIMIT_MAX_REQUESTS: int = Field(default=10, ge=1, le=200)
    KIE_JOB_RATE_LIMIT_WINDOW_SECONDS: int = Field(default=60, ge=5, le=3600)

    # KIE Asset Download & SSRF Controls (explicit admin host allowlist required)
    KIE_ALLOWED_DOWNLOAD_HOSTS: str = Field(default="")
    KIE_MAX_DOWNLOAD_BYTES: int = Field(default=10 * 1024 * 1024, ge=1024, le=50 * 1024 * 1024)
    KIE_DOWNLOAD_TIMEOUT_SECONDS: float = Field(default=20.0, ge=2.0, le=120.0)
    KIE_MAX_DOWNLOAD_REDIRECTS: int = Field(default=3, ge=0, le=5)
    KIE_MAX_IMAGE_DIMENSION: int = Field(default=8192, ge=256, le=16384)
    KIE_MAX_IMAGE_PIXELS: int = Field(default=35_000_000, ge=65_536, le=100_000_000)

    # Asset Storage (local disk default; supports Google Cloud Storage in Cloud Run)
    ASSET_STORAGE_PROVIDER: Literal["local", "gcs"] = Field(default="local")
    GCS_BUCKET_NAME: str = Field(default="")
    GCS_ASSET_PREFIX: str = Field(default="assets")

    # Authentication & Assessment Demo Plan Limits
    AUTH_SECRET_KEY: SecretStr = Field(default=SecretStr(""), repr=False, exclude=True)
    AUTH_TOKEN_EXPIRE_HOURS: int = Field(default=24, ge=1, le=720)
    AUTH_RATE_LIMIT_MAX_ATTEMPTS: int = Field(default=30, ge=5, le=500)
    AUTH_RATE_LIMIT_WINDOW_SECONDS: int = Field(default=60, ge=10, le=3600)
    DEMO_PLAN_MAX_BUSINESSES: int = Field(default=10, ge=1, le=100)
    DEMO_PLAN_MAX_WEBSITES: int = Field(default=20, ge=1, le=200)
    DEMO_PLAN_MAX_AI_CREDIT_BUDGET: float = Field(default=140.0, ge=0.0, le=10000.0)

    # CORS
    FRONTEND_URL: str = Field(default="http://localhost:5173")

    @field_validator("KIE_AI_API_KEY", "KIE_WEBHOOK_HMAC_KEY", "AUTH_SECRET_KEY", mode="before")
    @classmethod
    def coerce_optional_secret(cls, value: Any) -> Any:
        """Convert None env values to empty SecretStr without logging or exposing."""
        if value is None:
            return ""
        if isinstance(value, str):
            return value.strip()
        return value

    @field_validator("KIE_API_BASE_URL")
    @classmethod
    def validate_kie_base_url(cls, value: str) -> str:
        """Validate KIE API base URL uses HTTPS (or loopback HTTP for local testing)."""
        cleaned = (value or "").strip().rstrip("/")
        if not cleaned:
            return "https://api.kie.ai"
        parsed = urlparse(cleaned)
        host = (parsed.hostname or "").lower()
        is_loopback = host in {"localhost", "127.0.0.1", "::1"}
        if parsed.scheme == "https" and host:
            return cleaned
        if parsed.scheme == "http" and is_loopback:
            return cleaned
        raise ValueError("KIE_API_BASE_URL must be a valid HTTPS URL.")

    @field_validator("GCS_BUCKET_NAME", "GCS_ASSET_PREFIX", mode="before")
    @classmethod
    def normalize_gcs_strings(cls, value: Any) -> str:
        """Trim optional GCS bucket/prefix configuration strings."""
        if value is None:
            return ""
        return str(value).strip().strip("/")

    @model_validator(mode="after")
    def validate_storage_configuration(self) -> "Settings":
        """Require GCS_BUCKET_NAME when cloud object storage is explicitly enabled."""
        if self.ASSET_STORAGE_PROVIDER == "gcs" and not self.GCS_BUCKET_NAME:
            raise ValueError("GCS_BUCKET_NAME must be configured when ASSET_STORAGE_PROVIDER='gcs'.")
        return self

    @field_validator("LOG_LEVEL")
    @classmethod
    def normalize_log_level(cls, value: str) -> str:
        """Normalize log level to uppercase."""
        return value.strip().upper()

    @property
    def cors_origins(self) -> List[str]:
        """Build a deduplicated list of allowed CORS origins."""
        origins = []
        if self.FRONTEND_URL:
            for item in self.FRONTEND_URL.split(","):
                cleaned = item.strip().rstrip("/")
                if cleaned and cleaned not in origins:
                    origins.append(cleaned)

        # Include standard Vite local dev origins in development mode
        if self.ENVIRONMENT.lower() == "development":
            for dev_origin in ("http://localhost:5173", "http://127.0.0.1:5173"):
                if dev_origin not in origins:
                    origins.append(dev_origin)

        return origins

    @property
    def is_mongodb_configured(self) -> bool:
        """Return True if a MongoDB connection URI is provided."""
        return bool(self.MONGODB_URI and self.MONGODB_URI.strip())

    @property
    def is_gemini_configured(self) -> bool:
        """Return True if a Gemini API key is configured."""
        return bool(self.GEMINI_API_KEY and self.GEMINI_API_KEY.strip())

    @property
    def is_kie_configured(self) -> bool:
        """Return True if a KIE AI API key is configured without exposing its value."""
        return bool(self.KIE_AI_API_KEY.get_secret_value().strip())

    @property
    def is_kie_generation_enabled(self) -> bool:
        """Return True only when KIE generation is explicitly enabled and configured."""
        return bool(self.KIE_GENERATION_ENABLED and self.is_kie_configured)

    @property
    def kie_allowed_download_hosts(self) -> tuple[str, ...]:
        """Return normalized lowercased hostname allowlist for KIE image downloads."""
        if not self.KIE_ALLOWED_DOWNLOAD_HOSTS:
            return ()
        hosts: list[str] = []
        for raw_host in self.KIE_ALLOWED_DOWNLOAD_HOSTS.split(","):
            cleaned = raw_host.strip().lower().rstrip(".")
            if cleaned and cleaned not in hosts:
                hosts.append(cleaned)
        return tuple(hosts)

    @property
    def is_gcs_configured(self) -> bool:
        """Return True when Google Cloud Storage is active and bucket name is set."""
        return self.ASSET_STORAGE_PROVIDER == "gcs" and bool(self.GCS_BUCKET_NAME.strip())


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
