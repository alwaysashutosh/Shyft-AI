"""Factual, category-aware website page and section planner."""

from dataclasses import dataclass
from typing import Optional

from app.schemas.business import BusinessCategory, BusinessGoal
from app.schemas.business_profile import BusinessProfileResponse
from app.schemas.website import (
    GeminiPlannedPage,
    GeminiWebsiteBundle,
    PageType,
    SectionType,
    WebsiteGenerationPreferences,
)


from app.services.design_system import SECTION_ALLOWED_VARIANTS


@dataclass(frozen=True)
class PlannedSectionSpec:
    """Intermediate validated section plan before content population."""

    section_id: str
    type: SectionType
    title: str
    subtitle: Optional[str]
    ordering: int
    layout_variant: Optional[str] = None


@dataclass(frozen=True)
class PlannedPageSpec:
    """Intermediate validated page plan before content population."""

    page_id: str
    title: str
    slug: str
    page_type: PageType
    navigation_label: str
    sections: tuple[PlannedSectionSpec, ...]


class WebsitePlanner:
    """Plans pages and eligible sections grounded strictly in verified profile facts."""

    @staticmethod
    def get_eligible_section_types(profile_res: BusinessProfileResponse) -> set[SectionType]:
        """Determine which controlled section types have real supporting profile data."""
        p = profile_res.profile
        category = p.identity.category.value
        ind = p.industry_specific

        eligible: set[SectionType] = {
            SectionType.HERO,
            SectionType.ABOUT,
            SectionType.FAQ,
            SectionType.CONTACT,
            SectionType.LOCATION,
            SectionType.CTA,
            SectionType.FOOTER,
        }

        if p.unique_selling_proposition.main_differentiators or p.unique_selling_proposition.business_strengths:
            eligible.add(SectionType.FEATURES)

        if category == BusinessCategory.RESTAURANT_CAFE and (p.offerings.products or ind.get("menu_categories")):
            eligible.add(SectionType.MENU)
        elif p.offerings.products:
            eligible.add(SectionType.PRODUCTS)

        if p.offerings.services or (category != BusinessCategory.RESTAURANT_CAFE and ind.get("services")):
            eligible.add(SectionType.SERVICES)

        if ind.get("doctor_information"):
            eligible.add(SectionType.TEAM)

        if p.operations.opening_hours:
            eligible.add(SectionType.OPENING_HOURS)

        has_pricing = bool(
            ind.get("pricing")
            or any(item.pricing for item in (p.offerings.products + p.offerings.services))
        )
        if has_pricing:
            eligible.add(SectionType.PRICING)

        has_booking = bool(
            p.operations.booking_process
            or p.operations.reservation_process
            or ind.get("appointment_process")
            or ind.get("reservation_information")
            or ind.get("enrollment_process")
            or p.website_objectives.primary_goal.value == BusinessGoal.RECEIVE_BOOKINGS
        )
        if has_booking:
            eligible.add(SectionType.BOOKING)

        # Explicitly do NOT enable TESTIMONIALS or GALLERY when no verified reviews/images exist
        return eligible

    @classmethod
    def _build_deterministic_pages(
        cls,
        *,
        profile_res: BusinessProfileResponse,
        eligible: set[SectionType],
        include_additional_pages: bool,
    ) -> list[PlannedPageSpec]:
        p = profile_res.profile
        category = p.identity.category.value
        name = p.identity.business_name.value

        def _sec(idx: int, stype: SectionType, title: str, subtitle: Optional[str] = None) -> PlannedSectionSpec:
            return PlannedSectionSpec(
                section_id=f"sec_{stype.value}_{idx}",
                type=stype,
                title=title,
                subtitle=subtitle,
                ordering=idx,
            )

        # Build Home page sections tailored to eligible data
        home_sections: list[PlannedSectionSpec] = [
            _sec(0, SectionType.HERO, name),
        ]

        primary_offering_type = (
            SectionType.MENU
            if SectionType.MENU in eligible
            else SectionType.PRODUCTS
            if SectionType.PRODUCTS in eligible and category == BusinessCategory.RETAIL_SHOP
            else SectionType.SERVICES
            if SectionType.SERVICES in eligible
            else SectionType.PRODUCTS
            if SectionType.PRODUCTS in eligible
            else None
        )
        if primary_offering_type is not None:
            title_map = {
                SectionType.MENU: "Signature Menu Highlights",
                SectionType.PRODUCTS: "Featured Products",
                SectionType.SERVICES: (
                    "Programs & Courses"
                    if category == BusinessCategory.EDUCATION_COACHING
                    else "Treatments & Services"
                    if category == BusinessCategory.HEALTHCARE_CLINIC
                    else "Our Services"
                ),
            }
            home_sections.append(_sec(len(home_sections), primary_offering_type, title_map[primary_offering_type]))

        if SectionType.FEATURES in eligible:
            home_sections.append(_sec(len(home_sections), SectionType.FEATURES, f"Why Choose {name}"))

        home_sections.append(_sec(len(home_sections), SectionType.ABOUT, f"About {name}"))

        if SectionType.TEAM in eligible and not include_additional_pages:
            home_sections.append(_sec(len(home_sections), SectionType.TEAM, "Our Medical Team"))

        if SectionType.BOOKING in eligible:
            booking_title = (
                "Reserve a Table"
                if category == BusinessCategory.RESTAURANT_CAFE
                else "Admissions & Enrollment"
                if category == BusinessCategory.EDUCATION_COACHING
                else "Book an Appointment"
            )
            home_sections.append(_sec(len(home_sections), SectionType.BOOKING, booking_title))

        if SectionType.OPENING_HOURS in eligible:
            home_sections.append(_sec(len(home_sections), SectionType.OPENING_HOURS, "Opening Hours"))

        home_sections.append(_sec(len(home_sections), SectionType.FAQ, "Frequently Asked Questions"))
        home_sections.append(_sec(len(home_sections), SectionType.CTA, f"Connect with {name}"))
        home_sections.append(_sec(len(home_sections), SectionType.CONTACT, "Visit & Contact Us"))
        home_sections.append(_sec(len(home_sections), SectionType.FOOTER, name))

        pages: list[PlannedPageSpec] = [
            PlannedPageSpec(
                page_id="page_home",
                title="Home",
                slug="/",
                page_type=PageType.HOME,
                navigation_label="Home",
                sections=tuple(home_sections),
            )
        ]

        if not include_additional_pages:
            return pages

        # Add relevant category pages only when supported by profile content
        if category == BusinessCategory.RESTAURANT_CAFE and SectionType.MENU in eligible:
            menu_sections = [
                _sec(0, SectionType.MENU, "Our Menu"),
                _sec(1, SectionType.CTA, "Order or Visit Us"),
                _sec(2, SectionType.FOOTER, name),
            ]
            pages.append(
                PlannedPageSpec(
                    page_id="page_menu",
                    title="Menu",
                    slug="/menu",
                    page_type=PageType.MENU,
                    navigation_label="Menu",
                    sections=tuple(menu_sections),
                )
            )
        elif category == BusinessCategory.RETAIL_SHOP and SectionType.PRODUCTS in eligible:
            pages.append(
                PlannedPageSpec(
                    page_id="page_products",
                    title="Products",
                    slug="/products",
                    page_type=PageType.PRODUCTS,
                    navigation_label="Products",
                    sections=(
                        _sec(0, SectionType.PRODUCTS, "Products & Categories"),
                        _sec(1, SectionType.CTA, "Inquire About Availability"),
                        _sec(2, SectionType.FOOTER, name),
                    ),
                )
            )
        elif category == BusinessCategory.EDUCATION_COACHING and SectionType.SERVICES in eligible:
            pages.append(
                PlannedPageSpec(
                    page_id="page_courses",
                    title="Courses",
                    slug="/courses",
                    page_type=PageType.COURSES,
                    navigation_label="Courses",
                    sections=(
                        _sec(0, SectionType.SERVICES, "Courses & Programs"),
                        _sec(1, SectionType.BOOKING, "Enrollment & Trial Classes")
                        if SectionType.BOOKING in eligible
                        else _sec(1, SectionType.CTA, "Ask About Admissions"),
                        _sec(2, SectionType.FOOTER, name),
                    ),
                )
            )
        elif SectionType.SERVICES in eligible:
            services_title = (
                "Specialties & Services"
                if category == BusinessCategory.HEALTHCARE_CLINIC
                else "Services"
            )
            svc_sections = [_sec(0, SectionType.SERVICES, services_title)]
            if SectionType.PRICING in eligible:
                svc_sections.append(_sec(1, SectionType.PRICING, "Pricing Information"))
            svc_sections.append(_sec(len(svc_sections), SectionType.CTA, "Get Started"))
            svc_sections.append(_sec(len(svc_sections), SectionType.FOOTER, name))
            pages.append(
                PlannedPageSpec(
                    page_id="page_services",
                    title=services_title,
                    slug="/services",
                    page_type=PageType.SERVICES,
                    navigation_label="Services",
                    sections=tuple(svc_sections),
                )
            )

        if category == BusinessCategory.HEALTHCARE_CLINIC and SectionType.TEAM in eligible:
            pages.append(
                PlannedPageSpec(
                    page_id="page_doctors",
                    title="Doctors",
                    slug="/doctors",
                    page_type=PageType.DOCTORS,
                    navigation_label="Doctors",
                    sections=(
                        _sec(0, SectionType.TEAM, "Meet Our Doctors"),
                        _sec(1, SectionType.BOOKING, "Schedule a Visit")
                        if SectionType.BOOKING in eligible
                        else _sec(1, SectionType.CTA, "Book Consultation"),
                        _sec(2, SectionType.FOOTER, name),
                    ),
                )
            )

        pages.append(
            PlannedPageSpec(
                page_id="page_about",
                title="About",
                slug="/about",
                page_type=PageType.ABOUT,
                navigation_label="About",
                sections=tuple(
                    s
                    for s in (
                        _sec(0, SectionType.ABOUT, f"About {name}"),
                        _sec(1, SectionType.FEATURES, "What Sets Us Apart")
                        if SectionType.FEATURES in eligible
                        else None,
                        _sec(2, SectionType.FOOTER, name),
                    )
                    if s is not None
                ),
            )
        )

        contact_sections = [_sec(0, SectionType.CONTACT, "Contact Us")]
        if SectionType.OPENING_HOURS in eligible:
            contact_sections.append(_sec(1, SectionType.OPENING_HOURS, "Opening Hours"))
        contact_sections.append(_sec(len(contact_sections), SectionType.LOCATION, "Location"))
        contact_sections.append(_sec(len(contact_sections), SectionType.FOOTER, name))

        pages.append(
            PlannedPageSpec(
                page_id="page_contact",
                title="Contact",
                slug="/contact",
                page_type=PageType.CONTACT,
                navigation_label="Contact",
                sections=tuple(contact_sections),
            )
        )

        return pages

    @classmethod
    def _normalize_gemini_pages(
        cls,
        *,
        gemini_pages: list[GeminiPlannedPage],
        profile_res: BusinessProfileResponse,
        eligible: set[SectionType],
        include_additional_pages: bool,
    ) -> Optional[list[PlannedPageSpec]]:
        if not gemini_pages:
            return None

        name = profile_res.profile.identity.business_name.value
        seen_slugs: set[str] = set()
        normalized_pages: list[PlannedPageSpec] = []

        candidates = gemini_pages if include_additional_pages else gemini_pages[:1]

        for p_idx, page in enumerate(candidates):
            slug = page.slug.strip().lower()
            if not slug.startswith("/"):
                slug = f"/{slug}"
            if p_idx == 0:
                slug = "/"
            if slug in seen_slugs:
                continue
            seen_slugs.add(slug)

            filtered_sections: list[PlannedSectionSpec] = []
            for s in page.sections:
                if s.type not in eligible:
                    continue
                allowed_variants = SECTION_ALLOWED_VARIANTS.get(s.type, ())
                clean_variant = (
                    s.layout_variant.strip()
                    if s.layout_variant and s.layout_variant.strip() in allowed_variants
                    else None
                )
                filtered_sections.append(
                    PlannedSectionSpec(
                        section_id=f"sec_{page.page_type.value}_{s.type.value}_{len(filtered_sections)}",
                        type=s.type,
                        title=s.title,
                        subtitle=s.subtitle,
                        ordering=len(filtered_sections),
                        layout_variant=clean_variant,
                    )
                )

            if slug == "/":
                # Ensure Home always starts with HERO and ends cleanly with CONTACT + FOOTER
                types_present = {s.type for s in filtered_sections}
                if SectionType.HERO not in types_present:
                    filtered_sections.insert(
                        0,
                        PlannedSectionSpec(
                            section_id="sec_home_hero_0",
                            type=SectionType.HERO,
                            title=name,
                            subtitle=None,
                            ordering=0,
                        ),
                    )
                if SectionType.CONTACT not in types_present:
                    filtered_sections.append(
                        PlannedSectionSpec(
                            section_id=f"sec_home_contact_{len(filtered_sections)}",
                            type=SectionType.CONTACT,
                            title="Contact Us",
                            subtitle=None,
                            ordering=len(filtered_sections),
                        ),
                    )
                if SectionType.FOOTER not in types_present:
                    filtered_sections.append(
                        PlannedSectionSpec(
                            section_id=f"sec_home_footer_{len(filtered_sections)}",
                            type=SectionType.FOOTER,
                            title=name,
                            subtitle=None,
                            ordering=len(filtered_sections),
                        ),
                    )
                # Re-index ordering cleanly
                filtered_sections = [
                    PlannedSectionSpec(
                        section_id=s.section_id,
                        type=s.type,
                        title=s.title,
                        subtitle=s.subtitle,
                        ordering=idx,
                        layout_variant=s.layout_variant,
                    )
                    for idx, s in enumerate(filtered_sections)
                ]
            elif not filtered_sections:
                continue

            normalized_pages.append(
                PlannedPageSpec(
                    page_id=f"page_{page.page_type.value}_{p_idx}",
                    title=page.title,
                    slug=slug,
                    page_type=PageType.HOME if slug == "/" else page.page_type,
                    navigation_label=page.navigation_label,
                    sections=tuple(filtered_sections),
                )
            )

        if not normalized_pages or normalized_pages[0].slug != "/":
            return None
        return normalized_pages

    @classmethod
    def plan_website(
        cls,
        *,
        profile_res: BusinessProfileResponse,
        preferences: Optional[WebsiteGenerationPreferences] = None,
        gemini_bundle: Optional[GeminiWebsiteBundle] = None,
    ) -> list[PlannedPageSpec]:
        """Plan website pages and eligible sections from a finalized profile."""
        eligible = cls.get_eligible_section_types(profile_res)
        include_additional = preferences.include_additional_pages if preferences else True

        if gemini_bundle and gemini_bundle.pages:
            planned = cls._normalize_gemini_pages(
                gemini_pages=gemini_bundle.pages,
                profile_res=profile_res,
                eligible=eligible,
                include_additional_pages=include_additional,
            )
            if planned:
                return planned

        return cls._build_deterministic_pages(
            profile_res=profile_res,
            eligible=eligible,
            include_additional_pages=include_additional,
        )
