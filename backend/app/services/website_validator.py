"""Validates generated website specifications for schema integrity, security, and factual safety."""

import re
from typing import Any

from app.schemas.business_profile import BusinessProfileResponse
from app.schemas.website import (
    DesignDirection,
    NavigationConfig,
    SectionType,
    ThemeConfig,
    TypographyPairingId,
    WebsitePage,
)
from app.services.design_system import (
    DESIGN_DIRECTIONS,
    SECTION_ALLOWED_VARIANTS,
    TYPOGRAPHY_PAIRINGS,
)

EXECUTABLE_CODE_REGEX = re.compile(
    r"(<\s*script\b|javascript:|on(?:error|load|click|mouseover)\s*=|<\s*iframe\b)",
    re.IGNORECASE,
)
PHONE_REGEX = re.compile(r"(?:\+?\d[\d\s\-()]{6,18}\d)")
EMAIL_REGEX = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
URL_REGEX = re.compile(r"https?://[^\s)\"'>]+", re.IGNORECASE)
PRICE_REGEX = re.compile(r"(?:₹|\$|€|£|\bRs\.?\s*)\s*\d+", re.IGNORECASE)
EXAGGERATED_CLAIMS_REGEX = re.compile(
    r"(?:\baward[- ]winning\b|\b5[- ]star\b|\brated\s*#?1\b|\btestimonials?\b|\bestablished\s+in\s+\d{4}\b|\b\d+\+?\s+years?\s+of\s+experience\b)",
    re.IGNORECASE,
)


class WebsiteValidator:
    """Enforces controlled section types, XSS/code safety, and factual grounding."""

    @staticmethod
    def _strip_executable_markup(text: str) -> str:
        if EXECUTABLE_CODE_REGEX.search(text):
            return EXECUTABLE_CODE_REGEX.sub("", text).strip()
        return text

    @staticmethod
    def _build_verified_corpus(profile_res: BusinessProfileResponse) -> str:
        p = profile_res.profile
        parts = [
            p.identity.business_name.value,
            p.identity.description.value,
            p.location.city.value,
            p.location.country.value,
            p.location.full_address.value if p.location.full_address else "",
            p.contact.phone.value if p.contact.phone else "",
            p.contact.email.value if p.contact.email else "",
            p.contact.existing_website.value if p.contact.existing_website else "",
            p.operations.opening_hours.value if p.operations.opening_hours else "",
        ]
        for ind_val in p.industry_specific.values():
            parts.append(str(ind_val.value))
        for item in (p.offerings.products + p.offerings.services):
            parts.append(item.name)
            if item.pricing:
                parts.append(item.pricing)
            if item.description:
                parts.append(item.description)
        return " ".join(str(part) for part in parts if part).lower()

    @classmethod
    def _sanitize_text_against_hallucinations(
        cls,
        text: str,
        *,
        verified_corpus: str,
        verified_phone_digits: str,
        verified_email: str,
        verified_website: str,
        has_verified_pricing: bool,
        fallback_text: str,
    ) -> str:
        cleaned = cls._strip_executable_markup(text)

        # Reject invented phone numbers
        for match in PHONE_REGEX.findall(cleaned):
            digits = "".join(c for c in match if c.isdigit())
            if 7 <= len(digits) <= 15 and digits != verified_phone_digits:
                return fallback_text

        # Reject invented emails
        for match in EMAIL_REGEX.findall(cleaned):
            if match.strip().lower() != verified_email:
                return fallback_text

        # Reject invented external URLs
        for match in URL_REGEX.findall(cleaned):
            if not verified_website or match.strip().lower() != verified_website:
                return fallback_text

        # Reject invented prices when profile has no verified pricing
        if not has_verified_pricing and PRICE_REGEX.search(cleaned):
            return fallback_text

        # Reject invented awards, testimonials, founding dates, or years of experience unless in verified corpus
        for match in EXAGGERATED_CLAIMS_REGEX.findall(cleaned):
            if match.lower() not in verified_corpus:
                return fallback_text

        return cleaned

    @classmethod
    def validate_and_sanitize(
        cls,
        *,
        pages: list[WebsitePage],
        theme: ThemeConfig,
        navigation: NavigationConfig,
        profile_res: BusinessProfileResponse,
    ) -> tuple[list[WebsitePage], ThemeConfig, NavigationConfig]:
        """Validate section types, strip unsafe/hallucinated text, and align navigation."""
        p = profile_res.profile
        name = p.identity.business_name.value
        city = p.location.city.value
        verified_corpus = cls._build_verified_corpus(profile_res)
        verified_phone_digits = "".join(
            c for c in (p.contact.phone.value if p.contact.phone else "") if c.isdigit()
        )
        verified_email = (p.contact.email.value if p.contact.email else "").strip().lower()
        verified_website = (
            p.contact.existing_website.value if p.contact.existing_website else ""
        ).strip().lower()
        has_verified_pricing = bool(
            p.industry_specific.get("pricing")
            or any(i.pricing for i in (p.offerings.products + p.offerings.services))
        )

        def _guard(value: Any, fallback: str) -> str:
            return cls._sanitize_text_against_hallucinations(
                str(value),
                verified_corpus=verified_corpus,
                verified_phone_digits=verified_phone_digits,
                verified_email=verified_email,
                verified_website=verified_website,
                has_verified_pricing=has_verified_pricing,
                fallback_text=fallback,
            )

        approved_types = set(SectionType)
        validated_pages: list[WebsitePage] = []

        for page in pages:
            clean_sections = []
            for sec in page.sections:
                if sec.type not in approved_types:
                    continue
                if sec.type in (SectionType.TESTIMONIALS, SectionType.GALLERY):
                    continue

                content = dict(sec.content)
                if sec.type == SectionType.HERO:
                    content["headline"] = _guard(content.get("headline", name), f"{name} in {city}")
                    content["subheadline"] = _guard(
                        content.get("subheadline", p.identity.description.value),
                        p.identity.description.value,
                    )
                elif sec.type == SectionType.ABOUT:
                    content["heading"] = _guard(content.get("heading", f"About {name}"), f"About {name}")
                    content["body"] = _guard(
                        content.get("body", p.identity.description.value),
                        p.identity.description.value,
                    )
                elif sec.type in (SectionType.SERVICES, SectionType.PRODUCTS, SectionType.MENU):
                    sanitized_items = []
                    for item in content.get("items", []):
                        item_copy = dict(item)
                        if item_copy.get("description"):
                            item_copy["description"] = _guard(item_copy["description"], "")
                            if not item_copy["description"]:
                                item_copy["description"] = None
                        sanitized_items.append(item_copy)
                    content["items"] = sanitized_items
                elif sec.type == SectionType.FAQ:
                    safe_faqs = []
                    for faq in content.get("items", []):
                        q = cls._strip_executable_markup(faq.get("question", ""))
                        a = _guard(faq.get("answer", ""), "")
                        if q and a:
                            safe_faqs.append({"question": q, "answer": a})
                    if not safe_faqs:
                        safe_faqs.append(
                            {
                                "question": f"Where is {name} located?",
                                "answer": f"We serve customers in {city}, {p.location.country.value}.",
                            }
                        )
                    content["items"] = safe_faqs
                elif sec.type == SectionType.CTA:
                    content["heading"] = _guard(
                        content.get("heading", f"Connect with {name}"),
                        f"Connect with {name}",
                    )
                    content["description"] = _guard(
                        content.get("description", f"Get in touch with us in {city}."),
                        f"Get in touch with us in {city}.",
                    )
                elif sec.type == SectionType.CONTACT:
                    content["intro"] = _guard(
                        content.get("intro", f"Contact {name} in {city}."),
                        f"Contact {name} in {city}.",
                    )
                elif sec.type == SectionType.FOOTER:
                    content["tagline"] = _guard(
                        content.get("tagline", f"Serving {city}"),
                        f"Serving {city}",
                    )

                sec.title = cls._strip_executable_markup(sec.title) or sec.type.value.title()
                if sec.subtitle:
                    sec.subtitle = cls._strip_executable_markup(sec.subtitle)

                allowed_variants = SECTION_ALLOWED_VARIANTS.get(sec.type)
                if allowed_variants and sec.layout.variant not in allowed_variants:
                    sec.layout.variant = allowed_variants[0]

                sec.content = content
                sec.ordering = len(clean_sections)
                clean_sections.append(sec)

            page.seo_title = _guard(page.seo_title, f"{name} — {page.title}")
            page.seo_description = _guard(page.seo_description, p.identity.description.value[:240])
            page.sections = clean_sections
            validated_pages.append(page)

        valid_slugs = {page.slug for page in validated_pages}
        navigation.items = [item for item in navigation.items if item.slug in valid_slugs]
        navigation.footer_links = [
            item for item in navigation.footer_links if item.slug in valid_slugs
        ]
        if navigation.cta_destination not in valid_slugs:
            navigation.cta_destination = "/"
        navigation.logo_asset_url = None
        if navigation.footer_tagline:
            navigation.footer_tagline = _guard(navigation.footer_tagline, f"{name} · {city}")

        # Enforce controlled typography pairing registry (prevent arbitrary CSS injection)
        if theme.typography.pairing_id and theme.typography.pairing_id in TYPOGRAPHY_PAIRINGS:
            pairing = TYPOGRAPHY_PAIRINGS[theme.typography.pairing_id]
            theme.typography.heading_font = pairing.heading_font
            theme.typography.body_font = pairing.body_font
            theme.typography.heading_weights = list(pairing.heading_weights)
            theme.typography.body_weights = list(pairing.body_weights)
            theme.typography.heading_fallback = pairing.heading_fallback
            theme.typography.body_fallback = pairing.body_fallback
        elif theme.design_direction and theme.design_direction in DESIGN_DIRECTIONS:
            fallback_pairing = TYPOGRAPHY_PAIRINGS[
                DESIGN_DIRECTIONS[theme.design_direction].default_pairing
            ]
            allowed_fonts = {p.heading_font for p in TYPOGRAPHY_PAIRINGS.values()} | {
                p.body_font for p in TYPOGRAPHY_PAIRINGS.values()
            }
            if theme.typography.heading_font not in allowed_fonts:
                theme.typography.heading_font = fallback_pairing.heading_font
            if theme.typography.body_font not in allowed_fonts:
                theme.typography.body_font = fallback_pairing.body_font

        return validated_pages, theme, navigation
