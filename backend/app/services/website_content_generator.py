"""Populates structured website pages, sections, copy, and navigation from profile facts."""

from typing import Any, Optional

from app.schemas.business import BusinessCategory, BusinessGoal
from app.schemas.business_profile import BusinessProfileResponse
from app.schemas.website import (
    GeminiWebsiteBundle,
    NavigationConfig,
    NavigationItem,
    SectionLayoutConfig,
    SectionStyleConfig,
    SectionType,
    WebsitePage,
    WebsiteSection,
)
from app.services.design_system import SECTION_ALLOWED_VARIANTS, SelectedDesignDecisions
from app.services.website_planner import PlannedPageSpec, PlannedSectionSpec


class WebsiteContentGenerator:
    """Assembles predictable section content and navigation strictly from profile data."""

    @staticmethod
    def _default_cta_label(goal: BusinessGoal, category: BusinessCategory) -> str:
        if goal == BusinessGoal.RECEIVE_BOOKINGS:
            return (
                "Reserve a Table"
                if category == BusinessCategory.RESTAURANT_CAFE
                else "Book an Appointment"
            )
        if goal == BusinessGoal.SHOWCASE_OFFERINGS:
            return (
                "Explore Menu"
                if category == BusinessCategory.RESTAURANT_CAFE
                else "Explore Offerings"
            )
        if goal == BusinessGoal.RECEIVE_INQUIRIES:
            return "Send an Inquiry"
        return "Contact Us"

    @staticmethod
    def _build_layout_and_style(
        stype: SectionType,
        ordering: int,
        *,
        design_decisions: Optional[SelectedDesignDecisions] = None,
        planned_variant: Optional[str] = None,
    ) -> tuple[SectionLayoutConfig, SectionStyleConfig]:
        allowed = SECTION_ALLOWED_VARIANTS.get(stype, ("grid",))
        resolved_variant: Optional[str] = (
            planned_variant if planned_variant and planned_variant in allowed else None
        )
        if resolved_variant is None and design_decisions is not None:
            if stype == SectionType.HERO:
                resolved_variant = design_decisions.hero_composition.value
            elif stype in design_decisions.section_variants:
                candidate = design_decisions.section_variants[stype]
                if candidate in allowed:
                    resolved_variant = candidate

        if stype == SectionType.HERO:
            hero_var = resolved_variant or "centered_statement"
            align = "center" if hero_var in ("centered", "centered_statement") else "left"
            return (
                SectionLayoutConfig(
                    variant=hero_var,
                    columns=1,
                    alignment=align,
                    padding="spacious",
                ),
                SectionStyleConfig(surface="default", emphasis="high"),
            )
        if stype == SectionType.CTA:
            cta_var = resolved_variant or "banner"
            align = "left" if cta_var == "split_card" else "center"
            surface = "secondary" if cta_var == "minimal_band" else "primary"
            return (
                SectionLayoutConfig(variant=cta_var, columns=1, alignment=align, padding="normal"),
                SectionStyleConfig(
                    surface="muted" if surface == "secondary" else "primary",
                    emphasis="standard" if cta_var == "minimal_band" else "high",
                ),
            )
        if stype == SectionType.FOOTER:
            return (
                SectionLayoutConfig(variant="compact", columns=1, alignment="left", padding="compact"),
                SectionStyleConfig(surface="muted", emphasis="subtle", show_divider=True),
            )
        if stype == SectionType.ABOUT:
            about_var = resolved_variant or "split"
            cols = 1 if about_var == "editorial_story" else 2
            return (
                SectionLayoutConfig(variant=about_var, columns=cols, alignment="left", padding="normal"),
                SectionStyleConfig(surface="muted" if ordering % 2 == 1 else "default", emphasis="standard"),
            )
        if stype in (SectionType.CONTACT, SectionType.BOOKING, SectionType.LOCATION):
            var = resolved_variant or "split"
            return (
                SectionLayoutConfig(variant=var, columns=2, alignment="left", padding="normal"),
                SectionStyleConfig(surface="muted" if ordering % 2 == 1 else "default", emphasis="standard"),
            )
        if stype == SectionType.FEATURES:
            feat_var = resolved_variant or "icon_grid"
            cols = 1 if feat_var == "alternating_rows" else 3
            return (
                SectionLayoutConfig(variant=feat_var, columns=cols, alignment="left", padding="normal"),
                SectionStyleConfig(surface="muted" if ordering % 2 == 1 else "default", emphasis="standard"),
            )
        if stype in (SectionType.SERVICES, SectionType.PRODUCTS, SectionType.MENU):
            off_var = resolved_variant or "grid"
            cols = 1 if off_var == "editorial_list" else 2 if off_var == "featured_cards" else 3
            return (
                SectionLayoutConfig(variant=off_var, columns=cols, alignment="left", padding="normal"),
                SectionStyleConfig(surface="muted" if ordering % 2 == 1 else "default", emphasis="standard"),
            )

        default_var = resolved_variant or (allowed[0] if allowed else "grid")
        return (
            SectionLayoutConfig(variant=default_var, columns=3, alignment="left", padding="normal"),
            SectionStyleConfig(surface="muted" if ordering % 2 == 1 else "default", emphasis="standard"),
        )

    @classmethod
    def _build_section_content(
        cls,
        *,
        spec: PlannedSectionSpec,
        profile_res: BusinessProfileResponse,
        gemini_bundle: Optional[GeminiWebsiteBundle],
        cta_target: str,
        default_cta_label: str,
    ) -> dict[str, Any]:
        p = profile_res.profile
        ind = p.industry_specific
        name = p.identity.business_name.value
        city = p.location.city.value
        country = p.location.country.value
        phone = p.contact.phone.value if p.contact.phone else None
        email = p.contact.email.value if p.contact.email else None
        website = p.contact.existing_website.value if p.contact.existing_website else None
        address = p.location.full_address.value if p.location.full_address else None

        offering_copy_map = (
            {item.name.lower(): item.short_description for item in gemini_bundle.offering_descriptions}
            if gemini_bundle
            else {}
        )

        if spec.type == SectionType.HERO:
            headline = (
                gemini_bundle.hero_heading
                if gemini_bundle
                else f"{name} in {city}"
            )
            subheadline = (
                gemini_bundle.hero_description
                if gemini_bundle
                else p.identity.description.value
            )
            primary_cta = (
                gemini_bundle.primary_cta_label if gemini_bundle else default_cta_label
            )
            secondary_cta = (
                gemini_bundle.secondary_cta_label if gemini_bundle else None
            )
            highlights = (
                p.unique_selling_proposition.main_differentiators.value[:3]
                if p.unique_selling_proposition.main_differentiators
                else []
            )
            return {
                "headline": headline,
                "subheadline": subheadline,
                "primary_cta_label": primary_cta,
                "primary_cta_target": cta_target,
                "secondary_cta_label": secondary_cta,
                "secondary_cta_target": "/about" if secondary_cta else None,
                "highlights": highlights,
            }

        if spec.type == SectionType.ABOUT:
            audience_groups = (
                p.audience.target_customer_groups.value
                if p.audience.target_customer_groups
                else []
            )
            body = (
                gemini_bundle.about_story
                if gemini_bundle
                else p.identity.description.value
            )
            return {
                "heading": gemini_bundle.about_heading if gemini_bundle else f"About {name}",
                "body": body,
                "audience_groups": audience_groups,
                "city": city,
                "country": country,
            }

        if spec.type in (SectionType.MENU, SectionType.PRODUCTS, SectionType.SERVICES):
            if spec.type == SectionType.MENU or spec.type == SectionType.PRODUCTS:
                source_items = p.offerings.products or p.offerings.services
            else:
                source_items = p.offerings.services or p.offerings.products

            items = [
                {
                    "name": item.name,
                    "description": offering_copy_map.get(item.name.lower()) or item.description,
                    "category": item.category,
                    "pricing": item.pricing,
                }
                for item in source_items
            ]
            categories = p.offerings.categories.value if p.offerings.categories else []
            return {
                "items": items,
                "categories": categories,
            }

        if spec.type == SectionType.FEATURES:
            raw_diffs = (
                p.unique_selling_proposition.main_differentiators.value
                if p.unique_selling_proposition.main_differentiators
                else []
            )
            if gemini_bundle and gemini_bundle.differentiator_highlights:
                items = [
                    {"title": text, "description": None}
                    for text in gemini_bundle.differentiator_highlights
                ]
            else:
                items = [{"title": d, "description": None} for d in raw_diffs]
            return {"items": items}

        if spec.type == SectionType.TEAM:
            doctor_info = ind.get("doctor_information")
            members = (
                [{"name_or_summary": str(doctor_info.value), "role": "Medical Team"}]
                if doctor_info and doctor_info.value
                else []
            )
            return {"members": members}

        if spec.type == SectionType.PRICING:
            pricing_note = ind.get("pricing")
            priced_items = [
                {"name": i.name, "pricing": i.pricing}
                for i in (p.offerings.products + p.offerings.services)
                if i.pricing
            ]
            return {
                "pricing_approach": str(pricing_note.value) if pricing_note else None,
                "items": priced_items,
            }

        if spec.type == SectionType.FAQ:
            if gemini_bundle and gemini_bundle.faqs:
                faq_items = [
                    {"question": f.question, "answer": f.answer}
                    for f in gemini_bundle.faqs
                ]
            else:
                faq_items = [
                    {
                        "question": f"Where is {name} located?",
                        "answer": f"We are located in {address + ', ' if address else ''}{city}, {country}.",
                    }
                ]
                if phone or email:
                    contact_parts = [part for part in (phone, email) if part]
                    faq_items.append(
                        {
                            "question": f"How can I reach {name}?",
                            "answer": f"You can reach us directly at {' or '.join(contact_parts)}.",
                        }
                    )
            return {"items": faq_items}

        if spec.type == SectionType.OPENING_HOURS:
            return {
                "hours_text": p.operations.opening_hours.value if p.operations.opening_hours else None,
            }

        if spec.type == SectionType.BOOKING:
            process = (
                (p.operations.booking_process.value if p.operations.booking_process else None)
                or (p.operations.reservation_process.value if p.operations.reservation_process else None)
                or (str(ind["appointment_process"].value) if ind.get("appointment_process") else None)
                or (str(ind["reservation_information"].value) if ind.get("reservation_information") else None)
                or (str(ind["enrollment_process"].value) if ind.get("enrollment_process") else None)
            )
            return {
                "process_summary": process or "Contact us directly to schedule a visit.",
                "phone": phone,
                "email": email,
                "action_label": default_cta_label,
                "action_target": cta_target,
            }

        if spec.type == SectionType.LOCATION:
            return {
                "address": address,
                "city": city,
                "state": p.location.state.value if p.location.state else None,
                "country": country,
                "service_area": p.location.service_area.value if p.location.service_area else None,
            }

        if spec.type == SectionType.CONTACT:
            intro = (
                gemini_bundle.contact_intro
                if gemini_bundle
                else f"Reach out to {name} in {city} using the details below."
            )
            return {
                "intro": intro,
                "phone": phone,
                "email": email,
                "existing_website": website,
                "address": address,
                "city": city,
                "country": country,
                "inquiry_channels": (
                    p.operations.customer_inquiry_channels.value
                    if p.operations.customer_inquiry_channels
                    else []
                ),
            }

        if spec.type == SectionType.CTA:
            return {
                "heading": gemini_bundle.cta_heading if gemini_bundle else f"Ready to connect with {name}?",
                "description": (
                    gemini_bundle.cta_description
                    if gemini_bundle
                    else f"Get in touch with our team in {city} today."
                ),
                "button_label": gemini_bundle.primary_cta_label if gemini_bundle else default_cta_label,
                "button_target": cta_target,
            }

        if spec.type == SectionType.FOOTER:
            return {
                "business_name": name,
                "tagline": gemini_bundle.footer_tagline if gemini_bundle else f"Serving {city}",
                "city": city,
                "country": country,
                "phone": phone,
                "email": email,
            }

        return {}

    @classmethod
    def generate_pages_and_navigation(
        cls,
        *,
        planned_pages: list[PlannedPageSpec],
        profile_res: BusinessProfileResponse,
        gemini_bundle: Optional[GeminiWebsiteBundle] = None,
        design_decisions: Optional[SelectedDesignDecisions] = None,
    ) -> tuple[list[WebsitePage], NavigationConfig]:
        p = profile_res.profile
        name = p.identity.business_name.value
        city = p.location.city.value
        category = p.identity.category.value
        goal = p.website_objectives.primary_goal.value

        default_cta = cls._default_cta_label(goal, category)
        slugs = {page.slug for page in planned_pages}
        cta_target = "/contact" if "/contact" in slugs else "/"

        seo_by_slug = (
            {item.slug.strip().lower(): item for item in gemini_bundle.page_seo}
            if gemini_bundle
            else {}
        )

        website_pages: list[WebsitePage] = []
        nav_items: list[NavigationItem] = []

        for page_spec in planned_pages:
            sections: list[WebsiteSection] = []
            for sec_spec in page_spec.sections:
                layout, style = cls._build_layout_and_style(
                    sec_spec.type,
                    sec_spec.ordering,
                    design_decisions=design_decisions,
                    planned_variant=sec_spec.layout_variant,
                )
                content = cls._build_section_content(
                    spec=sec_spec,
                    profile_res=profile_res,
                    gemini_bundle=gemini_bundle,
                    cta_target=cta_target,
                    default_cta_label=default_cta,
                )
                sections.append(
                    WebsiteSection(
                        section_id=sec_spec.section_id,
                        type=sec_spec.type,
                        title=sec_spec.title,
                        subtitle=sec_spec.subtitle,
                        content=content,
                        layout=layout,
                        style=style,
                        visibility=True,
                        ordering=sec_spec.ordering,
                    )
                )

            seo_entry = seo_by_slug.get(page_spec.slug)
            seo_title = (
                seo_entry.seo_title
                if seo_entry
                else f"{name} — {page_spec.title} | {city}"
            )
            seo_description = (
                seo_entry.seo_description
                if seo_entry
                else p.identity.description.value[:240]
            )

            website_pages.append(
                WebsitePage(
                    page_id=page_spec.page_id,
                    title=page_spec.title,
                    slug=page_spec.slug,
                    page_type=page_spec.page_type,
                    navigation_label=page_spec.navigation_label,
                    seo_title=seo_title[:120],
                    seo_description=seo_description[:260],
                    sections=sections,
                )
            )
            nav_items.append(
                NavigationItem(
                    label=page_spec.navigation_label,
                    slug=page_spec.slug,
                    page_id=page_spec.page_id,
                )
            )

        navigation = NavigationConfig(
            logo_text=name,
            logo_asset_url=None,  # Never invent unverified logo assets
            items=nav_items,
            cta_label=gemini_bundle.primary_cta_label if gemini_bundle else default_cta,
            cta_destination=cta_target,
            footer_links=nav_items,
            footer_tagline=gemini_bundle.footer_tagline if gemini_bundle else f"{name} · {city}",
        )

        return website_pages, navigation
