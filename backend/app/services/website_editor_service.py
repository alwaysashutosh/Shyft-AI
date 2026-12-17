"""Visual editor backend service: safe updates, concurrency control, and version restore."""

import re
from typing import Any

from app.core.exceptions import AppException
from app.schemas.website import (
    SectionType,
    SectionTypeOption,
    ThemePreset,
    ThemePresetOption,
    WebsiteEditorResponse,
    WebsiteGenerationMetadata,
    WebsitePage,
    WebsiteResponse,
    WebsiteUpdateRequest,
    WebsiteVersionsResponse,
)
from app.services.design_system import resolve_design_summary_from_existing
from app.services.website_persistence import WebsitePersistenceService
from app.services.website_validator import EXECUTABLE_CODE_REGEX

SLUG_REGEX = re.compile(r"^/[a-z0-9\-/]*$")

SECTION_TYPE_OPTIONS: tuple[SectionTypeOption, ...] = (
    SectionTypeOption(type=SectionType.HERO, label="Hero Banner", description="Main headline, intro, and primary call to action"),
    SectionTypeOption(type=SectionType.ABOUT, label="About Us", description="Your story, mission, and who you serve"),
    SectionTypeOption(type=SectionType.SERVICES, label="Services", description="List of services with descriptions and optional pricing"),
    SectionTypeOption(type=SectionType.PRODUCTS, label="Products", description="Product showcase cards with categories"),
    SectionTypeOption(type=SectionType.MENU, label="Menu Highlights", description="Food and drink items grouped cleanly"),
    SectionTypeOption(type=SectionType.FEATURES, label="Key Differentiators", description="What makes your business stand out"),
    SectionTypeOption(type=SectionType.GALLERY, label="Photo Gallery", description="Display verified uploaded business photos"),
    SectionTypeOption(type=SectionType.TEAM, label="Team & Doctors", description="Introduce key practitioners or team members"),
    SectionTypeOption(type=SectionType.PRICING, label="Pricing", description="Pricing approach or transparent rates"),
    SectionTypeOption(type=SectionType.FAQ, label="FAQs", description="Common customer questions and answers"),
    SectionTypeOption(type=SectionType.OPENING_HOURS, label="Opening Hours", description="Days and hours you are open"),
    SectionTypeOption(type=SectionType.BOOKING, label="Booking & Appointments", description="How customers schedule or reserve"),
    SectionTypeOption(type=SectionType.CONTACT, label="Contact Details", description="Phone, email, address, and inquiry channels"),
    SectionTypeOption(type=SectionType.LOCATION, label="Location", description="Street address, city, and service area"),
    SectionTypeOption(type=SectionType.CTA, label="Call to Action", description="Focused banner encouraging visitors to take action"),
    SectionTypeOption(type=SectionType.FOOTER, label="Footer", description="Bottom summary with links and contact info"),
)

THEME_PRESET_OPTIONS: tuple[ThemePresetOption, ...] = (
    ThemePresetOption(preset=ThemePreset.MODERN_MINIMAL, label="Modern Minimal"),
    ThemePresetOption(preset=ThemePreset.WARM_WELCOMING, label="Warm & Welcoming"),
    ThemePresetOption(preset=ThemePreset.ELEGANT_PREMIUM, label="Elegant Premium"),
    ThemePresetOption(preset=ThemePreset.PROFESSIONAL_CORPORATE, label="Professional Corporate"),
    ThemePresetOption(preset=ThemePreset.BOLD_CONTEMPORARY, label="Bold Contemporary"),
    ThemePresetOption(preset=ThemePreset.NATURAL_ORGANIC, label="Natural & Organic"),
)


SCRIPT_BLOCK_REGEX = re.compile(
    r"<\s*(?:script|iframe|style)\b[^>]*>.*?</\s*(?:script|iframe|style)\s*>",
    re.IGNORECASE | re.DOTALL,
)
HTML_TAG_REGEX = re.compile(r"</?[a-zA-Z][^>]*>")


def _sanitize_recursive(value: Any) -> Any:
    """Recursively strip executable HTML/script payloads from editor inputs."""
    if isinstance(value, str):
        cleaned = SCRIPT_BLOCK_REGEX.sub("", value)
        cleaned = HTML_TAG_REGEX.sub("", cleaned)
        cleaned = EXECUTABLE_CODE_REGEX.sub("", cleaned)
        return re.sub(r"\s{2,}", " ", cleaned).strip() if cleaned != value else value
    if isinstance(value, list):
        return [_sanitize_recursive(item) for item in value]
    if isinstance(value, dict):
        return {k: _sanitize_recursive(v) for k, v in value.items()}
    return value


class WebsiteEditorService:
    """Handles visual editor loading, validated updates, and version restoration."""

    @staticmethod
    def _validate_and_clean_pages(pages: list[WebsitePage]) -> list[WebsitePage]:
        if not pages:
            raise AppException(
                message="A website must contain at least one page.",
                status_code=422,
                code="EMPTY_WEBSITE_PAGES",
            )

        seen_slugs: set[str] = set()
        seen_page_ids: set[str] = set()
        cleaned_pages: list[WebsitePage] = []
        approved_sections = set(SectionType)

        for p_idx, page in enumerate(pages):
            slug = page.slug.strip().lower()
            if not slug.startswith("/"):
                slug = f"/{slug}"
            if slug != "/" and slug.endswith("/"):
                slug = slug.rstrip("/")
            if not SLUG_REGEX.match(slug):
                raise AppException(
                    message=f"Page link '{page.slug}' can only use lowercase letters, numbers, and hyphens.",
                    status_code=422,
                    code="INVALID_PAGE_SLUG",
                )
            if slug in seen_slugs:
                raise AppException(
                    message=f"Two pages cannot share the same link '{slug}'.",
                    status_code=422,
                    code="DUPLICATE_PAGE_SLUG",
                )
            seen_slugs.add(slug)

            if page.page_id in seen_page_ids:
                raise AppException(
                    message="Duplicate page identifier detected.",
                    status_code=422,
                    code="DUPLICATE_PAGE_ID",
                )
            seen_page_ids.add(page.page_id)

            cleaned_sections = []
            seen_section_ids: set[str] = set()
            for s_idx, sec in enumerate(page.sections):
                if sec.type not in approved_sections:
                    raise AppException(
                        message=f"Unsupported section type '{sec.type}'.",
                        status_code=422,
                        code="UNSUPPORTED_SECTION_TYPE",
                    )
                if sec.section_id in seen_section_ids:
                    raise AppException(
                        message="Duplicate section identifier detected on page.",
                        status_code=422,
                        code="DUPLICATE_SECTION_ID",
                    )
                seen_section_ids.add(sec.section_id)

                sec_copy = sec.model_copy(deep=True)
                sec_copy.title = _sanitize_recursive(sec_copy.title) or "Section"
                if sec_copy.subtitle is not None:
                    sec_copy.subtitle = _sanitize_recursive(sec_copy.subtitle)
                sec_copy.content = _sanitize_recursive(sec_copy.content)
                sec_copy.ordering = s_idx
                cleaned_sections.append(sec_copy)

            page_copy = page.model_copy(deep=True)
            page_copy.slug = "/" if p_idx == 0 and "/" not in seen_slugs else slug
            page_copy.title = _sanitize_recursive(page_copy.title)
            page_copy.navigation_label = _sanitize_recursive(page_copy.navigation_label)
            page_copy.seo_title = _sanitize_recursive(page_copy.seo_title)
            page_copy.seo_description = _sanitize_recursive(page_copy.seo_description)
            page_copy.sections = cleaned_sections
            cleaned_pages.append(page_copy)

        return cleaned_pages

    @classmethod
    async def get_editor_bundle(cls, website_id: str) -> WebsiteEditorResponse:
        website = await WebsitePersistenceService.get_website_by_id(website_id)
        versions = await WebsitePersistenceService.list_versions_for_website(website_id)
        return WebsiteEditorResponse(
            website=website,
            versions=versions,
            available_section_types=list(SECTION_TYPE_OPTIONS),
            available_theme_presets=list(THEME_PRESET_OPTIONS),
        )

    @classmethod
    async def update_website(
        cls,
        *,
        website_id: str,
        payload: WebsiteUpdateRequest,
    ) -> WebsiteResponse:
        current = await WebsitePersistenceService.get_website_by_id(website_id)
        cleaned_pages = cls._validate_and_clean_pages(payload.pages)

        valid_slugs = {p.slug for p in cleaned_pages}
        fallback_slug = cleaned_pages[0].slug

        nav = payload.navigation.model_copy(deep=True)
        nav.logo_text = _sanitize_recursive(nav.logo_text)
        nav.cta_label = _sanitize_recursive(nav.cta_label)
        if nav.footer_tagline:
            nav.footer_tagline = _sanitize_recursive(nav.footer_tagline)
        nav.items = [item for item in nav.items if item.slug in valid_slugs]
        nav.footer_links = [item for item in nav.footer_links if item.slug in valid_slugs]
        if nav.cta_destination not in valid_slugs:
            nav.cta_destination = fallback_slug

        section_count = sum(len(p.sections) for p in cleaned_pages)
        design_summary = resolve_design_summary_from_existing(
            theme=payload.theme,
            pages=cleaned_pages,
            category=current.generation_metadata.category,
        )
        if current.generation_metadata.design_summary is not None:
            design_summary = design_summary.model_copy(
                update={
                    "design_reasoning": current.generation_metadata.design_summary.design_reasoning,
                }
            )
        meta = WebsiteGenerationMetadata(
            generation_method=current.generation_metadata.generation_method,
            category=current.generation_metadata.category,
            theme_preset=payload.theme.preset,
            page_count=len(cleaned_pages),
            section_count=section_count,
            preferences=current.generation_metadata.preferences,
            save_source=payload.save_source,
            change_summary=payload.change_summary
            or (
                "Auto-saved draft"
                if payload.save_source == "auto_save"
                else "Saved visual editor changes"
            ),
            design_summary=design_summary,
        )

        return await WebsitePersistenceService.save_edited_version(
            website_id=current.website_id,
            expected_version=payload.expected_version,
            website_name=_sanitize_recursive(payload.website_name or current.website_name),
            website_description=_sanitize_recursive(
                payload.website_description or current.website_description
            ),
            pages=cleaned_pages,
            theme=payload.theme,
            navigation=nav,
            generation_metadata=meta,
            profile_id=current.profile_id,
            profile_version=current.profile_version,
            profile_version_id=current.profile_version_id,
            business_id=current.business_id,
        )

    @classmethod
    async def list_versions(cls, website_id: str) -> WebsiteVersionsResponse:
        versions = await WebsitePersistenceService.list_versions_for_website(website_id)
        latest_version = max(v.version for v in versions)
        return WebsiteVersionsResponse(
            website_id=website_id,
            latest_version=latest_version,
            versions=versions,
        )

    @classmethod
    async def restore_version(
        cls,
        *,
        website_id: str,
        version_id: str,
    ) -> WebsiteResponse:
        latest = await WebsitePersistenceService.get_website_by_id(website_id)
        target = await WebsitePersistenceService.get_website_by_version_identifier(
            website_id,
            version_id,
        )

        meta = WebsiteGenerationMetadata(
            generation_method=target.generation_metadata.generation_method,
            category=target.generation_metadata.category,
            theme_preset=target.theme.preset,
            page_count=len(target.pages),
            section_count=sum(len(p.sections) for p in target.pages),
            preferences=target.generation_metadata.preferences,
            save_source="restore",
            change_summary=f"Restored from version {target.version}",
            design_summary=target.generation_metadata.design_summary,
        )

        return await WebsitePersistenceService.save_edited_version(
            website_id=latest.website_id,
            expected_version=latest.version,
            website_name=target.website_name,
            website_description=target.website_description,
            pages=target.pages,
            theme=target.theme,
            navigation=target.navigation,
            generation_metadata=meta,
            profile_id=target.profile_id,
            profile_version=target.profile_version,
            profile_version_id=target.profile_version_id,
            business_id=latest.business_id,
        )
