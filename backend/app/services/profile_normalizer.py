"""Normalization helpers and category-specific field specs for business profiles."""

import re
from typing import Any

from app.schemas.business import BusinessCategory
from app.schemas.business_profile import (
    FactSource,
    OfferingItem,
    TrackedValue,
    VerificationStatus,
)

# Allowed industry-specific keys per business category
CATEGORY_INDUSTRY_KEYS: dict[BusinessCategory, tuple[str, ...]] = {
    BusinessCategory.RESTAURANT_CAFE: (
        "cuisine",
        "menu_categories",
        "dining_options",
        "delivery",
        "reservation_information",
    ),
    BusinessCategory.SALON_BEAUTY: (
        "beauty_services",
        "service_categories",
        "pricing",
        "appointment_process",
    ),
    BusinessCategory.HEALTHCARE_CLINIC: (
        "medical_specialties",
        "doctor_information",
        "services",
        "appointment_process",
    ),
    BusinessCategory.RETAIL_SHOP: (
        "product_categories",
        "product_details",
        "shopping_and_inquiry_methods",
    ),
    BusinessCategory.CONSULTANCY_AGENCY: (
        "expertise",
        "service_offerings",
        "industries_served",
        "client_types",
    ),
    BusinessCategory.EDUCATION_COACHING: (
        "courses",
        "subjects",
        "target_students",
        "enrollment_process",
    ),
    BusinessCategory.OTHER: (
        "core_offerings",
        "workflow",
    ),
}

INDUSTRY_FIELD_LABELS: dict[str, str] = {
    "cuisine": "Cuisine & Specialties",
    "menu_categories": "Menu Categories",
    "dining_options": "Dining Options",
    "delivery": "Delivery Options",
    "reservation_information": "Reservation Process",
    "beauty_services": "Beauty & Salon Services",
    "service_categories": "Service Categories",
    "pricing": "Pricing Approach",
    "appointment_process": "Appointment Process",
    "medical_specialties": "Medical Specialties",
    "doctor_information": "Doctor & Team Credentials",
    "services": "Treatments & Services",
    "product_categories": "Product Categories",
    "product_details": "Product Highlights",
    "shopping_and_inquiry_methods": "Shopping & Inquiry Methods",
    "expertise": "Areas of Expertise",
    "service_offerings": "Service Offerings",
    "industries_served": "Industries Served",
    "client_types": "Client Types",
    "courses": "Courses & Programs",
    "subjects": "Subjects Covered",
    "target_students": "Target Students",
    "enrollment_process": "Admissions & Enrollment",
    "core_offerings": "Core Offerings",
    "workflow": "Customer Workflow",
}


class ProfileNormalizer:
    """Normalizes free-form text, lists, offerings, and industry-specific keys."""

    @staticmethod
    def clean_string(value: Any) -> str | None:
        if value is None:
            return None
        cleaned = re.sub(r"\s+", " ", str(value)).strip()
        return cleaned or None

    @classmethod
    def clean_truncated_string(cls, value: Any, max_length: int) -> str | None:
        """Normalize text or list inputs to a single trimmed string bounded by max_length."""
        if value is None or max_length <= 0:
            return None
        if isinstance(value, (list, tuple, set)):
            items = cls.normalize_string_list(value)
            cleaned = ", ".join(items) if items else None
        else:
            cleaned = cls.clean_string(value)
        if not cleaned:
            return None
        if len(cleaned) <= max_length:
            return cleaned
        candidate = cleaned[:max_length].rstrip(" ,;:-")
        last_space = candidate.rfind(" ")
        if last_space >= max_length // 2:
            word_trimmed = candidate[:last_space].rstrip(" ,;:-")
            if word_trimmed:
                return word_trimmed
        return candidate or cleaned[:max_length].strip() or None

    @classmethod
    def normalize_string_list(cls, value: Any) -> list[str]:
        """Convert strings or iterables into a clean deduplicated list."""
        if value is None:
            return []

        raw_items: list[str] = []
        if isinstance(value, str):
            # Split on commas, semicolons, newlines, or " and " when list-like
            parts = re.split(r"[,;\n]+", value)
            raw_items.extend(parts)
        elif isinstance(value, (list, tuple, set)):
            for item in value:
                if isinstance(item, str):
                    raw_items.extend(re.split(r"[,;\n]+", item))
                elif item is not None:
                    raw_items.append(str(item))
        else:
            raw_items.append(str(value))

        seen_lower: set[str] = set()
        normalized: list[str] = []
        for item in raw_items:
            cleaned = cls.clean_string(item)
            if not cleaned:
                continue
            key = cleaned.lower()
            if key not in seen_lower:
                seen_lower.add(key)
                normalized.append(cleaned)
        return normalized

    @classmethod
    def normalize_offerings(
        cls,
        raw_value: Any,
        *,
        source: FactSource,
        verification_status: VerificationStatus,
        default_category: Any = None,
    ) -> list[OfferingItem]:
        """Normalize text or list inputs into deduplicated OfferingItem entries."""
        names = cls.normalize_string_list(raw_value)
        safe_category = cls.clean_truncated_string(default_category, 100)
        items: list[OfferingItem] = []
        for raw_name in names:
            safe_name = cls.clean_truncated_string(raw_name, 160)
            if not safe_name:
                continue
            items.append(
                OfferingItem(
                    name=safe_name,
                    category=safe_category,
                    description=None,
                    pricing=None,
                    source=source,
                    confidence=1.0 if verification_status != VerificationStatus.UNVERIFIED else 0.6,
                    verification_status=verification_status,
                )
            )
        return items

    @classmethod
    def normalize_industry_specific(
        cls,
        category: BusinessCategory,
        raw_fields: dict[str, TrackedValue[Any]],
    ) -> dict[str, TrackedValue[Any]]:
        """Filter and normalize industry-specific facts to only allowed keys."""
        allowed = set(CATEGORY_INDUSTRY_KEYS.get(category, CATEGORY_INDUSTRY_KEYS[BusinessCategory.OTHER]))
        normalized: dict[str, TrackedValue[Any]] = {}

        for key, tracked in raw_fields.items():
            if key not in allowed:
                continue
            val = tracked.value
            if isinstance(val, list):
                cleaned_val = cls.normalize_string_list(val)
                if not cleaned_val:
                    continue
            elif isinstance(val, str):
                cleaned_val = cls.clean_string(val)
                if not cleaned_val:
                    continue
            elif val is None:
                continue
            else:
                cleaned_val = val

            normalized[key] = TrackedValue(
                value=cleaned_val,
                source=tracked.source,
                confidence=tracked.confidence,
                verification_status=tracked.verification_status,
            )

        return normalized

    @staticmethod
    def get_allowed_industry_keys(category: BusinessCategory) -> tuple[str, ...]:
        return CATEGORY_INDUSTRY_KEYS.get(category, CATEGORY_INDUSTRY_KEYS[BusinessCategory.OTHER])
