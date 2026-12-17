"""Validation rules enforcing factual accuracy and provenance integrity."""

import re
from urllib.parse import urlparse

from app.core.exceptions import AppException
from app.schemas.business import BusinessCategory
from app.schemas.business_profile import (
    BusinessProfileData,
    FactSource,
    OfferingItem,
    TrackedValue,
)
from app.services.profile_normalizer import ProfileNormalizer

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class ProfileValidator:
    """Validates profile values and prevents inferred data from masquerading as facts."""

    @staticmethod
    def _reject_if_inferred(tracked: TrackedValue | None) -> TrackedValue | None:
        """Drop ungrounded inferred values for sensitive factual fields."""
        if tracked is None:
            return None
        if tracked.source == FactSource.INFERRED:
            return None
        return tracked

    @staticmethod
    def _filter_non_inferred_offerings(items: list[OfferingItem]) -> list[OfferingItem]:
        """Never allow inferred/invented products or services."""
        return [item for item in items if item.source != FactSource.INFERRED]

    @classmethod
    def enforce_factual_guardrails(
        cls,
        profile: BusinessProfileData,
        category: BusinessCategory,
    ) -> BusinessProfileData:
        """Strip any inferred sensitive fields (contact, hours, pricing, history, offerings)."""
        profile.identity.year_established = cls._reject_if_inferred(
            profile.identity.year_established
        )

        profile.location.full_address = cls._reject_if_inferred(profile.location.full_address)
        profile.location.map_coordinates = cls._reject_if_inferred(
            profile.location.map_coordinates
        )

        profile.contact.phone = cls._reject_if_inferred(profile.contact.phone)
        profile.contact.email = cls._reject_if_inferred(profile.contact.email)
        profile.contact.existing_website = cls._reject_if_inferred(
            profile.contact.existing_website
        )
        profile.contact.social_media_links = cls._reject_if_inferred(
            profile.contact.social_media_links
        )

        profile.operations.opening_hours = cls._reject_if_inferred(
            profile.operations.opening_hours
        )
        profile.operations.payment_methods = cls._reject_if_inferred(
            profile.operations.payment_methods
        )

        profile.offerings.products = cls._filter_non_inferred_offerings(
            profile.offerings.products
        )
        profile.offerings.services = cls._filter_non_inferred_offerings(
            profile.offerings.services
        )
        profile.unique_selling_proposition.competitive_advantages = cls._reject_if_inferred(
            profile.unique_selling_proposition.competitive_advantages
        )

        profile.industry_specific = ProfileNormalizer.normalize_industry_specific(
            category, profile.industry_specific
        )
        return profile

    @staticmethod
    def validate_contact_edits(
        *,
        phone: str | None = None,
        email: str | None = None,
        existing_website: str | None = None,
    ) -> None:
        """Validate owner-edited contact fields cleanly."""
        if phone is not None and phone != "":
            digits = sum(c.isdigit() for c in phone)
            if digits < 7 or digits > 15:
                raise AppException(
                    message="Phone number must contain between 7 and 15 digits.",
                    status_code=422,
                    code="INVALID_PHONE",
                )

        if email is not None and email != "":
            if not EMAIL_REGEX.match(email.strip().lower()):
                raise AppException(
                    message="Please provide a valid business email address.",
                    status_code=422,
                    code="INVALID_EMAIL",
                )

        if existing_website is not None and existing_website != "":
            parsed = urlparse(existing_website.strip())
            if parsed.scheme not in ("http", "https") or not parsed.netloc:
                raise AppException(
                    message="Website link must start with http:// or https://.",
                    status_code=422,
                    code="INVALID_WEBSITE_URL",
                )
