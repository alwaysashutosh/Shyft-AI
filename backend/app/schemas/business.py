"""Pydantic schemas for business onboarding creation and retrieval."""

from datetime import datetime
from enum import Enum
import re
from typing import Optional
from urllib.parse import urlparse

from pydantic import BaseModel, ConfigDict, Field, field_validator

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class BusinessCategory(str, Enum):
    """Supported business categories selected during onboarding."""

    RESTAURANT_CAFE = "restaurant_cafe"
    SALON_BEAUTY = "salon_beauty"
    HEALTHCARE_CLINIC = "healthcare_clinic"
    RETAIL_SHOP = "retail_shop"
    CONSULTANCY_AGENCY = "consultancy_agency"
    EDUCATION_COACHING = "education_coaching"
    OTHER = "other"


class BusinessGoal(str, Enum):
    """Primary business objective for the website."""

    GET_MORE_CUSTOMERS = "get_more_customers"
    RECEIVE_BOOKINGS = "receive_bookings"
    SHOWCASE_OFFERINGS = "showcase_offerings"
    BUILD_ONLINE_PRESENCE = "build_online_presence"
    RECEIVE_INQUIRIES = "receive_inquiries"


class OnboardingStatus(str, Enum):
    """Onboarding lifecycle state for a business record."""

    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"


class BusinessLocation(BaseModel):
    """Geographic location of the business."""

    model_config = ConfigDict(str_strip_whitespace=True)

    country: str = Field(default="India", min_length=2, max_length=100)
    city: str = Field(..., min_length=2, max_length=100)
    address: Optional[str] = Field(default=None, max_length=250)

    @field_validator("address", mode="before")
    @classmethod
    def normalize_optional_address(cls, value: Optional[str]) -> Optional[str]:
        if isinstance(value, str) and not value.strip():
            return None
        return value


class BusinessContact(BaseModel):
    """Public contact details for the business."""

    model_config = ConfigDict(str_strip_whitespace=True)

    phone: str = Field(..., min_length=7, max_length=30)
    email: str = Field(..., min_length=5, max_length=254)
    website: Optional[str] = Field(default=None, max_length=300)

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        digit_count = sum(char.isdigit() for char in value)
        if digit_count < 7 or digit_count > 15:
            raise ValueError("Phone number must contain between 7 and 15 digits.")
        return value

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        normalized = value.lower()
        if not EMAIL_REGEX.match(normalized):
            raise ValueError("Please provide a valid business email address.")
        return normalized

    @field_validator("website", mode="before")
    @classmethod
    def validate_optional_website(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        if isinstance(value, str):
            trimmed = value.strip()
            if not trimmed:
                return None
            parsed = urlparse(trimmed)
            if parsed.scheme not in ("http", "https") or not parsed.netloc:
                raise ValueError(
                    "Existing website must be a valid URL starting with http:// or https://."
                )
            return trimmed
        return value


class BusinessCreate(BaseModel):
    """Request payload for creating a new business via POST /api/v1/businesses."""

    model_config = ConfigDict(str_strip_whitespace=True)

    business_name: str = Field(..., min_length=2, max_length=120)
    category: BusinessCategory
    description: str = Field(..., min_length=15, max_length=600)
    location: BusinessLocation
    primary_goal: BusinessGoal
    contact: BusinessContact


class BusinessResponse(BaseModel):
    """Business representation returned by authenticated business endpoints."""

    business_id: str
    owner_user_id: Optional[str] = None
    business_name: str
    category: BusinessCategory
    description: str
    location: BusinessLocation
    primary_goal: BusinessGoal
    contact: BusinessContact
    onboarding_status: OnboardingStatus
    created_at: datetime
    updated_at: datetime
