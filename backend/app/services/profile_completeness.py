"""Category-aware profile completeness and website-generation readiness engine."""

from typing import Callable

from app.schemas.business import BusinessCategory
from app.schemas.business_profile import (
    BusinessProfileData,
    FactSource,
    ProfileCompleteness,
    ProfileConflict,
    TrackedValue,
)
from app.services.profile_normalizer import INDUSTRY_FIELD_LABELS

_CATEGORY_REQUIRED_INDUSTRY_KEYS: dict[BusinessCategory, tuple[str, ...]] = {
    BusinessCategory.RESTAURANT_CAFE: ("cuisine", "dining_options"),
    BusinessCategory.SALON_BEAUTY: ("beauty_services", "appointment_process"),
    BusinessCategory.HEALTHCARE_CLINIC: ("medical_specialties", "appointment_process"),
    BusinessCategory.RETAIL_SHOP: ("product_categories", "shopping_and_inquiry_methods"),
    BusinessCategory.CONSULTANCY_AGENCY: ("expertise", "client_types"),
    BusinessCategory.EDUCATION_COACHING: ("courses", "enrollment_process"),
    BusinessCategory.OTHER: ("core_offerings",),
}

_CATEGORY_OPTIONAL_INDUSTRY_KEYS: dict[BusinessCategory, tuple[str, ...]] = {
    BusinessCategory.RESTAURANT_CAFE: ("menu_categories", "reservation_information"),
    BusinessCategory.SALON_BEAUTY: ("pricing",),
    BusinessCategory.HEALTHCARE_CLINIC: ("doctor_information",),
    BusinessCategory.RETAIL_SHOP: ("product_details",),
    BusinessCategory.CONSULTANCY_AGENCY: ("industries_served",),
    BusinessCategory.EDUCATION_COACHING: ("target_students",),
    BusinessCategory.OTHER: ("workflow",),
}


def _is_verified_tracked(tracked: TrackedValue | None) -> bool:
    """Only explicit non-inferred facts satisfy mandatory verified checks."""
    if tracked is None:
        return False
    if tracked.source == FactSource.INFERRED:
        return False
    val = tracked.value
    if val is None:
        return False
    if isinstance(val, str):
        return bool(val.strip())
    if isinstance(val, (list, dict)):
        return len(val) > 0
    return True


def _has_verified_offerings(profile: BusinessProfileData) -> bool:
    verified_products = [p for p in profile.offerings.products if p.source != FactSource.INFERRED]
    verified_services = [s for s in profile.offerings.services if s.source != FactSource.INFERRED]
    return bool(verified_products or verified_services)


class ProfileCompletenessEngine:
    """Computes category-specific completeness, missing fields, and readiness."""

    @staticmethod
    def evaluate(
        *,
        profile: BusinessProfileData,
        conflicts: list[ProfileConflict],
    ) -> ProfileCompleteness:
        category = profile.identity.category.value

        # (field_path, friendly_label, check_fn)
        required_checks: list[tuple[str, str, Callable[[], bool]]] = [
            ("identity.business_name", "Business name", lambda: _is_verified_tracked(profile.identity.business_name)),
            ("identity.description", "Business description", lambda: _is_verified_tracked(profile.identity.description)),
            ("location.city", "City", lambda: _is_verified_tracked(profile.location.city)),
            ("location.country", "Country", lambda: _is_verified_tracked(profile.location.country)),
            ("contact.phone", "Business phone number", lambda: _is_verified_tracked(profile.contact.phone)),
            ("contact.email", "Business email", lambda: _is_verified_tracked(profile.contact.email)),
            ("website_objectives.primary_goal", "Primary website goal", lambda: _is_verified_tracked(profile.website_objectives.primary_goal)),
            ("audience.target_customer_groups", "Target customers", lambda: _is_verified_tracked(profile.audience.target_customer_groups)),
            ("offerings", "Products or services", lambda: _has_verified_offerings(profile)),
            ("unique_selling_proposition.main_differentiators", "What makes your business unique", lambda: _is_verified_tracked(profile.unique_selling_proposition.main_differentiators)),
        ]

        for ind_key in _CATEGORY_REQUIRED_INDUSTRY_KEYS.get(category, ()):
            label = INDUSTRY_FIELD_LABELS.get(ind_key, ind_key.replace("_", " ").title())
            required_checks.append(
                (
                    f"industry_specific.{ind_key}",
                    label,
                    lambda k=ind_key: _is_verified_tracked(profile.industry_specific.get(k)),
                )
            )

        optional_checks: list[tuple[str, str, Callable[[], bool]]] = [
            ("identity.tagline", "Business tagline", lambda: _is_verified_tracked(profile.identity.tagline)),
            ("location.full_address", "Street address", lambda: _is_verified_tracked(profile.location.full_address)),
            ("operations.opening_hours", "Opening hours", lambda: _is_verified_tracked(profile.operations.opening_hours)),
            ("brand_identity.brand_personality", "Brand personality", lambda: _is_verified_tracked(profile.brand_identity.brand_personality)),
            ("contact.existing_website", "Existing website", lambda: _is_verified_tracked(profile.contact.existing_website)),
        ]

        for ind_key in _CATEGORY_OPTIONAL_INDUSTRY_KEYS.get(category, ()):
            label = INDUSTRY_FIELD_LABELS.get(ind_key, ind_key.replace("_", " ").title())
            optional_checks.append(
                (
                    f"industry_specific.{ind_key}",
                    label,
                    lambda k=ind_key: _is_verified_tracked(profile.industry_specific.get(k)),
                )
            )

        missing_required_fields: list[str] = []
        missing_required_labels: list[str] = []
        req_satisfied = 0
        for path, label, fn in required_checks:
            if fn():
                req_satisfied += 1
            else:
                missing_required_fields.append(path)
                missing_required_labels.append(label)

        missing_optional_fields: list[str] = []
        missing_optional_labels: list[str] = []
        opt_satisfied = 0
        for path, label, fn in optional_checks:
            if fn():
                opt_satisfied += 1
            else:
                missing_optional_fields.append(path)
                missing_optional_labels.append(label)

        unresolved_conflicts = [c for c in conflicts if c.status == "unresolved"]

        req_score = (req_satisfied / max(1, len(required_checks))) * 80.0
        opt_score = (opt_satisfied / max(1, len(optional_checks))) * 20.0
        conflict_penalty = min(15.0, len(unresolved_conflicts) * 10.0)
        overall_percentage = max(0, min(100, int(round(req_score + opt_score - conflict_penalty))))

        is_ready = len(missing_required_fields) == 0 and len(unresolved_conflicts) == 0

        return ProfileCompleteness(
            overall_percentage=overall_percentage,
            is_ready_for_generation=is_ready,
            missing_required_fields=missing_required_fields,
            missing_required_labels=missing_required_labels,
            missing_optional_fields=missing_optional_fields,
            missing_optional_labels=missing_optional_labels,
            conflicts=conflicts,
            category=category.value,
        )
