"""Pydantic schemas for user authentication, account profile, and demo usage tracking."""

from datetime import datetime
import re
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _normalize_email(value: str) -> str:
    normalized = (value or "").strip().lower()
    if len(normalized) < 5 or len(normalized) > 254 or not EMAIL_REGEX.match(normalized):
        raise ValueError("Please provide a valid email address.")
    return normalized


class UserRegisterRequest(BaseModel):
    """Validated user registration payload."""

    model_config = ConfigDict(str_strip_whitespace=True)

    full_name: str = Field(..., min_length=2, max_length=100)
    email: str = Field(..., min_length=5, max_length=254)
    password: str = Field(..., min_length=8, max_length=128)
    company_role: Optional[str] = Field(default=None, max_length=80)

    @field_validator("email")
    @classmethod
    def validate_register_email(cls, value: str) -> str:
        return _normalize_email(value)

    @field_validator("full_name")
    @classmethod
    def clean_full_name(cls, value: str) -> str:
        cleaned = " ".join(value.split())
        if len(cleaned) < 2:
            raise ValueError("Please enter your full name (at least 2 characters).")
        return cleaned

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, value: str) -> str:
        if len(value) < 8:
            raise ValueError("Password must be at least 8 characters long.")
        if not any(ch.isalpha() for ch in value) or not any(ch.isdigit() for ch in value):
            raise ValueError("Password must include at least one letter and one number.")
        return value


class UserLoginRequest(BaseModel):
    """Validated login credentials."""

    model_config = ConfigDict(str_strip_whitespace=True)

    email: str = Field(..., min_length=5, max_length=254)
    password: str = Field(..., min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def validate_login_email(cls, value: str) -> str:
        return _normalize_email(value)


class AccountUpdateRequest(BaseModel):
    """Editable basic account profile fields."""

    model_config = ConfigDict(str_strip_whitespace=True)

    full_name: str = Field(..., min_length=2, max_length=100)
    company_role: Optional[str] = Field(default=None, max_length=80)


class UserResponse(BaseModel):
    """Safe API-facing user representation (never includes password hash)."""

    user_id: str
    full_name: str
    email: str
    company_role: Optional[str] = None
    plan_id: Literal["starter_demo"] = "starter_demo"
    plan_name: str = "Starter Demo Plan"
    is_active: bool = True
    created_at: datetime
    updated_at: datetime
    last_login_at: Optional[datetime] = None


class AuthSessionResponse(BaseModel):
    """Authenticated JWT session response returned on register and login."""

    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_at: datetime
    user: UserResponse


class LogoutResponse(BaseModel):
    """Logout acknowledgement."""

    success: bool = True
    message: str


class PlanUsageResponse(BaseModel):
    """Assessment-level starter plan & real usage counters scoped to the user."""

    plan_id: Literal["starter_demo"] = "starter_demo"
    plan_name: str = "Starter Demo Plan"
    billing_status: Literal["assessment_demo"] = "assessment_demo"
    businesses_count: int = 0
    max_businesses: int = 10
    websites_count: int = 0
    max_websites: int = 20
    published_websites_count: int = 0
    uploaded_assets_count: int = 0
    ai_images_generated_count: int = 0
    max_ai_images_per_website: int = 2
    estimated_ai_credits_used: float = 0.0
    ai_credits_budget: float = 140.0
    kie_generation_enabled: bool = False
    usage_notice: str
