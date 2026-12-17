"""Deterministic merger combining onboarding, discovery answers, and Gemini extraction."""

import re
from typing import Any, Optional

from app.schemas.business import BusinessCategory, BusinessGoal, BusinessResponse
from app.schemas.business_profile import (
    BusinessProfileData,
    FactSource,
    GeminiProfileExtraction,
    OfferingItem,
    ProfileAudience,
    ProfileBrandIdentity,
    ProfileConflict,
    ProfileContact,
    ProfileContentRequirements,
    ProfileIdentity,
    ProfileLocation,
    ProfileOperations,
    ProfileOfferings,
    ProfileUSP,
    ProfileWebsiteObjectives,
    TrackedValue,
    VerificationStatus,
)
from app.services.profile_normalizer import ProfileNormalizer

PHONE_CANDIDATE_REGEX = re.compile(r"(?:\+?\d[\d\s\-()]{6,18}\d)")
EMAIL_CANDIDATE_REGEX = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


def _tracked(
    value: Any,
    source: FactSource,
    *,
    confidence: Optional[float] = None,
    verification_status: Optional[VerificationStatus] = None,
) -> TrackedValue[Any]:
    if verification_status is None:
        if source in (FactSource.ONBOARDING, FactSource.DISCOVERY_ANSWER, FactSource.VERIFIED_EXTERNAL_SOURCE):
            verification_status = VerificationStatus.VERIFIED
        else:
            verification_status = VerificationStatus.UNVERIFIED
    if confidence is None:
        confidence = 1.0 if source != FactSource.INFERRED else 0.65
    return TrackedValue(
        value=value,
        source=source,
        confidence=confidence,
        verification_status=verification_status,
    )


class ProfileMerger:
    """Merges onboarding, discovery answers, and optional Gemini extraction safely."""

    @staticmethod
    def _collect_owner_text(
        collected_information: dict[str, Any],
        messages: list[dict[str, Any]],
    ) -> str:
        parts = [str(v) for v in collected_information.values() if v]
        parts.extend(
            str(m.get("content", ""))
            for m in messages
            if m.get("role") == "user" and m.get("content")
        )
        return " \n ".join(parts)

    @staticmethod
    def _normalize_phone_digits(value: str) -> str:
        return "".join(c for c in value if c.isdigit())

    @classmethod
    def detect_conflicts(
        cls,
        *,
        business: BusinessResponse,
        collected_information: dict[str, Any],
        messages: list[dict[str, Any]],
        gemini_extraction: Optional[GeminiProfileExtraction] = None,
    ) -> list[ProfileConflict]:
        """Detect factual conflicts between onboarding and discovery without silent overwrites."""
        conflicts: dict[str, ProfileConflict] = {}
        owner_text = cls._collect_owner_text(collected_information, messages)

        # 1. Deterministic phone conflict detection
        onboarding_phone_digits = cls._normalize_phone_digits(business.contact.phone)
        for match in PHONE_CANDIDATE_REGEX.findall(owner_text):
            digits = cls._normalize_phone_digits(match)
            if 7 <= len(digits) <= 15 and digits != onboarding_phone_digits:
                conflicts["contact.phone"] = ProfileConflict(
                    conflict_id="conflict_contact_phone",
                    field_path="contact.phone",
                    label="Business phone number",
                    onboarding_value=business.contact.phone,
                    discovery_value=match.strip(),
                    status="unresolved",
                )
                break

        # 2. Deterministic email conflict detection
        onboarding_email = business.contact.email.strip().lower()
        for match in EMAIL_CANDIDATE_REGEX.findall(owner_text):
            candidate_email = match.strip().lower()
            if candidate_email != onboarding_email:
                conflicts["contact.email"] = ProfileConflict(
                    conflict_id="conflict_contact_email",
                    field_path="contact.email",
                    label="Business email address",
                    onboarding_value=business.contact.email,
                    discovery_value=candidate_email,
                    status="unresolved",
                )
                break

        # 3. Grounded Gemini-detected conflicts (only kept if discovery_value actually appears in owner text)
        conflict_meta = {
            "contact.phone": ("conflict_contact_phone", "Business phone number", business.contact.phone),
            "contact.email": ("conflict_contact_email", "Business email address", business.contact.email),
            "identity.business_name": ("conflict_business_name", "Business name", business.business_name),
            "location.city": ("conflict_location_city", "Business city", business.location.city),
            "location.full_address": ("conflict_location_address", "Business address", business.location.address),
        }

        if gemini_extraction and gemini_extraction.detected_conflicts:
            owner_text_lower = owner_text.lower()
            for item in gemini_extraction.detected_conflicts:
                if item.field_path not in conflict_meta:
                    continue
                if item.field_path in conflicts:
                    continue
                if item.discovery_value.strip().lower() not in owner_text_lower:
                    continue
                cid, label, onb_val = conflict_meta[item.field_path]
                if onb_val and str(onb_val).strip().lower() == item.discovery_value.strip().lower():
                    continue
                conflicts[item.field_path] = ProfileConflict(
                    conflict_id=cid,
                    field_path=item.field_path,
                    label=label,
                    onboarding_value=onb_val,
                    discovery_value=item.discovery_value.strip(),
                    status="unresolved",
                )

        return list(conflicts.values())

    @classmethod
    def merge(
        cls,
        *,
        business: BusinessResponse,
        collected_information: dict[str, Any],
        messages: list[dict[str, Any]],
        gemini_extraction: Optional[GeminiProfileExtraction] = None,
    ) -> tuple[BusinessProfileData, list[ProfileConflict]]:
        """Build a normalized BusinessProfileData preserving onboarding & discovery provenance."""
        category = business.category
        conflicts = cls.detect_conflicts(
            business=business,
            collected_information=collected_information,
            messages=messages,
            gemini_extraction=gemini_extraction,
        )
        conflicted_paths = {c.field_path for c in conflicts}
        owner_text_lower = cls._collect_owner_text(collected_information, messages).lower()

        def _is_grounded(value: str | list[str] | int | None) -> bool:
            if value is None:
                return False
            if isinstance(value, int):
                return str(value) in owner_text_lower
            if isinstance(value, list):
                return any(str(v).strip().lower() in owner_text_lower for v in value if str(v).strip())
            return str(value).strip().lower() in owner_text_lower

        # ---- Identity & Location & Contact (Onboarding authoritative) ----
        identity = ProfileIdentity(
            business_name=_tracked(
                business.business_name,
                FactSource.ONBOARDING,
                verification_status=(
                    VerificationStatus.CONFLICTED
                    if "identity.business_name" in conflicted_paths
                    else VerificationStatus.VERIFIED
                ),
            ),
            category=_tracked(category, FactSource.ONBOARDING),
            description=_tracked(business.description, FactSource.ONBOARDING),
            tagline=(
                _tracked(gemini_extraction.tagline, FactSource.DISCOVERY_ANSWER)
                if gemini_extraction and _is_grounded(gemini_extraction.tagline)
                else None
            ),
            year_established=(
                _tracked(gemini_extraction.year_established, FactSource.DISCOVERY_ANSWER)
                if gemini_extraction and _is_grounded(gemini_extraction.year_established)
                else None
            ),
        )

        location = ProfileLocation(
            country=_tracked(business.location.country, FactSource.ONBOARDING),
            state=(
                _tracked(gemini_extraction.state, FactSource.DISCOVERY_ANSWER)
                if gemini_extraction and _is_grounded(gemini_extraction.state)
                else None
            ),
            city=_tracked(
                business.location.city,
                FactSource.ONBOARDING,
                verification_status=(
                    VerificationStatus.CONFLICTED
                    if "location.city" in conflicted_paths
                    else VerificationStatus.VERIFIED
                ),
            ),
            full_address=(
                _tracked(
                    business.location.address,
                    FactSource.ONBOARDING,
                    verification_status=(
                        VerificationStatus.CONFLICTED
                        if "location.full_address" in conflicted_paths
                        else VerificationStatus.VERIFIED
                    ),
                )
                if business.location.address
                else None
            ),
            service_area=(
                _tracked(gemini_extraction.service_area, FactSource.DISCOVERY_ANSWER)
                if gemini_extraction and _is_grounded(gemini_extraction.service_area)
                else None
            ),
        )

        contact = ProfileContact(
            phone=_tracked(
                business.contact.phone,
                FactSource.ONBOARDING,
                verification_status=(
                    VerificationStatus.CONFLICTED
                    if "contact.phone" in conflicted_paths
                    else VerificationStatus.VERIFIED
                ),
            ),
            email=_tracked(
                business.contact.email,
                FactSource.ONBOARDING,
                verification_status=(
                    VerificationStatus.CONFLICTED
                    if "contact.email" in conflicted_paths
                    else VerificationStatus.VERIFIED
                ),
            ),
            existing_website=(
                _tracked(business.contact.website, FactSource.ONBOARDING)
                if business.contact.website
                else None
            ),
            social_media_links=(
                _tracked(
                    ProfileNormalizer.normalize_string_list(gemini_extraction.social_media_links),
                    FactSource.DISCOVERY_ANSWER,
                )
                if gemini_extraction and _is_grounded(gemini_extraction.social_media_links)
                else None
            ),
        )

        # ---- Deterministic extraction from discovery collected_information ----
        audience_raw = (
            collected_information.get("target_customers")
            or collected_information.get("target_audience")
            or collected_information.get("patient_audience")
            or collected_information.get("target_clients")
            or collected_information.get("target_students")
        )
        audience_list = ProfileNormalizer.normalize_string_list(audience_raw)
        if not audience_list and gemini_extraction and gemini_extraction.target_customer_groups:
            grounded_groups = [
                g for g in gemini_extraction.target_customer_groups if _is_grounded(g)
            ]
            audience_list = ProfileNormalizer.normalize_string_list(grounded_groups)

        audience = ProfileAudience(
            target_customer_groups=(
                _tracked(audience_list, FactSource.DISCOVERY_ANSWER)
                if audience_list
                else None
            ),
            customer_demographics=(
                _tracked(
                    ProfileNormalizer.normalize_string_list(gemini_extraction.customer_demographics),
                    FactSource.DISCOVERY_ANSWER,
                )
                if gemini_extraction and _is_grounded(gemini_extraction.customer_demographics)
                else None
            ),
            customer_needs=(
                _tracked(
                    ProfileNormalizer.normalize_string_list(gemini_extraction.customer_needs),
                    FactSource.DISCOVERY_ANSWER if _is_grounded(gemini_extraction.customer_needs) else FactSource.INFERRED,
                )
                if gemini_extraction and gemini_extraction.customer_needs
                else None
            ),
            customer_problems_addressed=(
                _tracked(
                    ProfileNormalizer.normalize_string_list(gemini_extraction.customer_problems_addressed),
                    FactSource.DISCOVERY_ANSWER if _is_grounded(gemini_extraction.customer_problems_addressed) else FactSource.INFERRED,
                )
                if gemini_extraction and gemini_extraction.customer_problems_addressed
                else None
            ),
        )

        # ---- Offerings ----
        products: list[OfferingItem] = []
        services: list[OfferingItem] = []
        offering_categories: list[str] = []

        if collected_information.get("signature_items"):
            items = ProfileNormalizer.normalize_offerings(
                collected_information["signature_items"],
                source=FactSource.DISCOVERY_ANSWER,
                verification_status=VerificationStatus.VERIFIED,
                default_category=collected_information.get("cuisine_and_specialties"),
            )
            products.extend(items)

        if collected_information.get("main_products"):
            products.extend(
                ProfileNormalizer.normalize_offerings(
                    collected_information["main_products"],
                    source=FactSource.DISCOVERY_ANSWER,
                    verification_status=VerificationStatus.VERIFIED,
                )
            )

        for svc_key in ("services_offered", "courses_and_subjects", "business_offering"):
            if collected_information.get(svc_key):
                services.extend(
                    ProfileNormalizer.normalize_offerings(
                        collected_information[svc_key],
                        source=FactSource.DISCOVERY_ANSWER,
                        verification_status=VerificationStatus.VERIFIED,
                    )
                )

        if gemini_extraction and gemini_extraction.offerings:
            existing_names = {i.name.lower() for i in (products + services)}
            for off in gemini_extraction.offerings:
                # Only accept offerings grounded in the owner's actual answers
                if not _is_grounded(off.name):
                    continue
                if off.name.lower() in existing_names:
                    continue
                existing_names.add(off.name.lower())
                safe_name = ProfileNormalizer.clean_truncated_string(off.name, 160)
                if not safe_name:
                    continue
                item = OfferingItem(
                    name=safe_name,
                    category=ProfileNormalizer.clean_truncated_string(off.category, 100),
                    description=ProfileNormalizer.clean_truncated_string(off.description, 500),
                    pricing=(
                        ProfileNormalizer.clean_truncated_string(off.pricing, 120)
                        if _is_grounded(off.pricing)
                        else None
                    ),
                    source=FactSource.DISCOVERY_ANSWER,
                    confidence=0.9,
                    verification_status=VerificationStatus.VERIFIED,
                )
                if off.offering_type == "product":
                    products.append(item)
                else:
                    services.append(item)

        for cat_key in ("cuisine_and_specialties", "medical_specialties", "product_categories", "areas_of_expertise"):
            if collected_information.get(cat_key):
                offering_categories.extend(
                    ProfileNormalizer.normalize_string_list(collected_information[cat_key])
                )
        if not offering_categories and gemini_extraction and gemini_extraction.offering_categories:
            offering_categories = [
                c
                for c in ProfileNormalizer.normalize_string_list(gemini_extraction.offering_categories)
                if _is_grounded(c)
            ]

        offerings = ProfileOfferings(
            products=products,
            services=services,
            categories=(
                _tracked(
                    ProfileNormalizer.normalize_string_list(offering_categories),
                    FactSource.DISCOVERY_ANSWER,
                )
                if offering_categories
                else None
            ),
        )

        # ---- Unique Selling Proposition ----
        usp_raw = (
            collected_information.get("unique_selling_point")
            or collected_information.get("salon_experience")
            or collected_information.get("business_differentiation")
            or collected_information.get("main_differentiator")
        )
        usp_list = ProfileNormalizer.normalize_string_list(usp_raw)
        if not usp_list and gemini_extraction and gemini_extraction.main_differentiators:
            usp_list = [
                d
                for d in ProfileNormalizer.normalize_string_list(gemini_extraction.main_differentiators)
                if _is_grounded(d)
            ]

        usp = ProfileUSP(
            main_differentiators=(
                _tracked(usp_list, FactSource.DISCOVERY_ANSWER) if usp_list else None
            ),
            competitive_advantages=(
                _tracked(
                    [
                        a
                        for a in ProfileNormalizer.normalize_string_list(gemini_extraction.competitive_advantages)
                        if _is_grounded(a)
                    ],
                    FactSource.DISCOVERY_ANSWER,
                )
                if gemini_extraction and any(_is_grounded(a) for a in gemini_extraction.competitive_advantages)
                else None
            ),
            business_strengths=(
                _tracked(
                    ProfileNormalizer.normalize_string_list(gemini_extraction.business_strengths),
                    FactSource.DISCOVERY_ANSWER if _is_grounded(gemini_extraction.business_strengths) else FactSource.INFERRED,
                )
                if gemini_extraction and gemini_extraction.business_strengths
                else None
            ),
            brand_positioning=(
                _tracked(
                    gemini_extraction.brand_positioning,
                    FactSource.INFERRED,
                )
                if gemini_extraction and gemini_extraction.brand_positioning
                else None
            ),
        )

        # ---- Brand Identity ----
        brand_raw = (
            collected_information.get("brand_personality")
            or collected_information.get("brand_identity")
        )
        brand_list = ProfileNormalizer.normalize_string_list(brand_raw)
        brand_identity = ProfileBrandIdentity(
            brand_personality=(
                _tracked(brand_list, FactSource.DISCOVERY_ANSWER) if brand_list else None
            ),
            preferred_communication_tone=(
                _tracked(
                    gemini_extraction.preferred_communication_tone,
                    FactSource.DISCOVERY_ANSWER if _is_grounded(gemini_extraction.preferred_communication_tone) else FactSource.INFERRED,
                )
                if gemini_extraction and gemini_extraction.preferred_communication_tone
                else None
            ),
            visual_preferences=(
                _tracked(
                    ProfileNormalizer.normalize_string_list(gemini_extraction.visual_preferences),
                    FactSource.INFERRED,
                )
                if gemini_extraction and gemini_extraction.visual_preferences
                else None
            ),
            preferred_colors=(
                _tracked(
                    ProfileNormalizer.normalize_string_list(gemini_extraction.preferred_colors),
                    FactSource.DISCOVERY_ANSWER,
                )
                if gemini_extraction and _is_grounded(gemini_extraction.preferred_colors)
                else None
            ),
            brand_references=(
                _tracked(
                    ProfileNormalizer.normalize_string_list(gemini_extraction.brand_references),
                    FactSource.DISCOVERY_ANSWER,
                )
                if gemini_extraction and _is_grounded(gemini_extraction.brand_references)
                else None
            ),
        )

        # ---- Operations ----
        hours_raw = collected_information.get("opening_hours") or collected_information.get("operating_hours")
        booking_raw = (
            collected_information.get("appointment_process")
            or collected_information.get("consultation_process")
            or collected_information.get("enrollment_process")
        )
        reservation_raw = collected_information.get("reservation_process")
        delivery_raw = collected_information.get("delivery_options") or collected_information.get("dining_and_delivery")
        inquiry_raw = (
            collected_information.get("shopping_or_inquiry_process")
            or collected_information.get("business_workflow")
        )

        operations = ProfileOperations(
            opening_hours=(
                _tracked(ProfileNormalizer.clean_string(hours_raw), FactSource.DISCOVERY_ANSWER)
                if ProfileNormalizer.clean_string(hours_raw)
                else None
            ),
            booking_process=(
                _tracked(ProfileNormalizer.clean_string(booking_raw), FactSource.DISCOVERY_ANSWER)
                if ProfileNormalizer.clean_string(booking_raw)
                else None
            ),
            reservation_process=(
                _tracked(ProfileNormalizer.clean_string(reservation_raw), FactSource.DISCOVERY_ANSWER)
                if ProfileNormalizer.clean_string(reservation_raw)
                else None
            ),
            delivery_options=(
                _tracked(ProfileNormalizer.normalize_string_list(delivery_raw), FactSource.DISCOVERY_ANSWER)
                if delivery_raw
                else None
            ),
            customer_inquiry_channels=(
                _tracked(ProfileNormalizer.normalize_string_list(inquiry_raw), FactSource.DISCOVERY_ANSWER)
                if inquiry_raw
                else None
            ),
        )

        # ---- Website Objectives & Content Requirements ----
        goal_actions_map: dict[BusinessGoal, list[str]] = {
            BusinessGoal.GET_MORE_CUSTOMERS: ["Discover offerings", "Contact or visit business"],
            BusinessGoal.RECEIVE_BOOKINGS: ["Book an appointment or slot", "Call or WhatsApp"],
            BusinessGoal.SHOWCASE_OFFERINGS: ["Browse products or services", "Request details"],
            BusinessGoal.BUILD_ONLINE_PRESENCE: ["Learn about the business", "View location & contact"],
            BusinessGoal.RECEIVE_INQUIRIES: ["Submit inquiry", "Call or email directly"],
        }

        website_objectives = ProfileWebsiteObjectives(
            primary_goal=_tracked(business.primary_goal, FactSource.ONBOARDING),
            secondary_goals=(
                _tracked(
                    ProfileNormalizer.normalize_string_list(gemini_extraction.secondary_goals),
                    FactSource.INFERRED,
                )
                if gemini_extraction and gemini_extraction.secondary_goals
                else None
            ),
            desired_customer_actions=_tracked(
                ProfileNormalizer.normalize_string_list(
                    gemini_extraction.desired_customer_actions
                    if gemini_extraction and gemini_extraction.desired_customer_actions
                    else goal_actions_map.get(business.primary_goal, ["Contact business"])
                ),
                FactSource.INFERRED,
            ),
            important_conversion_elements=(
                _tracked(
                    ProfileNormalizer.normalize_string_list(gemini_extraction.important_conversion_elements),
                    FactSource.INFERRED,
                )
                if gemini_extraction and gemini_extraction.important_conversion_elements
                else None
            ),
        )

        website_content_requirements = ProfileContentRequirements(
            important_sections=(
                ProfileNormalizer.normalize_string_list(gemini_extraction.important_sections)
                if gemini_extraction and gemini_extraction.important_sections
                else ["Overview", "Offerings", "Why Choose Us", "Location & Contact"]
            ),
            important_pages=(
                ProfileNormalizer.normalize_string_list(gemini_extraction.important_pages)
                if gemini_extraction and gemini_extraction.important_pages
                else ["Home", "Offerings", "Contact"]
            ),
            required_business_information=(
                ProfileNormalizer.normalize_string_list(gemini_extraction.required_business_information)
                if gemini_extraction and gemini_extraction.required_business_information
                else ["Business Name", "Location", "Phone & Email", "Core Offerings"]
            ),
            content_priorities=(
                ProfileNormalizer.normalize_string_list(gemini_extraction.content_priorities)
                if gemini_extraction and gemini_extraction.content_priorities
                else []
            ),
            special_instructions=(
                gemini_extraction.special_instructions
                if gemini_extraction and _is_grounded(gemini_extraction.special_instructions)
                else None
            ),
        )

        # ---- Industry-specific fields ----
        raw_industry = cls._build_industry_specific(
            category=category,
            collected_information=collected_information,
            gemini_extraction=gemini_extraction,
            is_grounded=_is_grounded,
        )
        industry_specific = ProfileNormalizer.normalize_industry_specific(category, raw_industry)

        return (
            BusinessProfileData(
                identity=identity,
                location=location,
                audience=audience,
                offerings=offerings,
                unique_selling_proposition=usp,
                brand_identity=brand_identity,
                operations=operations,
                contact=contact,
                website_objectives=website_objectives,
                website_content_requirements=website_content_requirements,
                industry_specific=industry_specific,
            ),
            conflicts,
        )

    @staticmethod
    def _build_industry_specific(
        *,
        category: BusinessCategory,
        collected_information: dict[str, Any],
        gemini_extraction: Optional[GeminiProfileExtraction],
        is_grounded: Any,
    ) -> dict[str, TrackedValue[Any]]:
        raw: dict[str, TrackedValue[Any]] = {}

        def _put(target_key: str, source_key: str, *, as_list: bool = False) -> None:
            val = collected_information.get(source_key)
            if not val:
                return
            normalized = (
                ProfileNormalizer.normalize_string_list(val)
                if as_list
                else ProfileNormalizer.clean_string(val)
            )
            if normalized:
                raw[target_key] = _tracked(normalized, FactSource.DISCOVERY_ANSWER)

        if category == BusinessCategory.RESTAURANT_CAFE:
            _put("cuisine", "cuisine_and_specialties", as_list=True)
            _put("menu_categories", "signature_items", as_list=True)
            _put("dining_options", "dining_and_delivery", as_list=True)
            _put("delivery", "dining_and_delivery", as_list=True)
            _put("reservation_information", "reservation_process")
        elif category == BusinessCategory.SALON_BEAUTY:
            _put("beauty_services", "services_offered", as_list=True)
            _put("service_categories", "services_offered", as_list=True)
            _put("pricing", "pricing_information")
            _put("appointment_process", "appointment_process")
        elif category == BusinessCategory.HEALTHCARE_CLINIC:
            _put("medical_specialties", "medical_specialties", as_list=True)
            _put("doctor_information", "doctor_information")
            _put("services", "services_offered", as_list=True)
            _put("appointment_process", "appointment_process")
        elif category == BusinessCategory.RETAIL_SHOP:
            _put("product_categories", "product_categories", as_list=True)
            _put("product_details", "main_products", as_list=True)
            _put("shopping_and_inquiry_methods", "shopping_or_inquiry_process")
        elif category == BusinessCategory.CONSULTANCY_AGENCY:
            _put("expertise", "areas_of_expertise", as_list=True)
            _put("service_offerings", "services_offered", as_list=True)
            _put("client_types", "target_clients", as_list=True)
        elif category == BusinessCategory.EDUCATION_COACHING:
            _put("courses", "courses_and_subjects", as_list=True)
            _put("subjects", "courses_and_subjects", as_list=True)
            _put("target_students", "target_students", as_list=True)
            _put("enrollment_process", "enrollment_process")
        else:
            _put("core_offerings", "business_offering", as_list=True)
            _put("workflow", "business_workflow")

        # Merge grounded Gemini industry-specific entries if not already set deterministically
        if gemini_extraction and gemini_extraction.industry_specific_fields:
            for entry in gemini_extraction.industry_specific_fields:
                if entry.key not in raw and entry.values and is_grounded(entry.values):
                    raw[entry.key] = _tracked(
                        ProfileNormalizer.normalize_string_list(entry.values),
                        FactSource.DISCOVERY_ANSWER,
                    )

        return raw
