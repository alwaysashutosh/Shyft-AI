"""Controlled Track B1 Design Diversity System: directions, compositions, pairings, and motion."""

from dataclasses import dataclass
from typing import Literal, Optional

from app.schemas.business import BusinessCategory, BusinessGoal
from app.schemas.business_profile import BusinessProfileResponse
from app.schemas.website import (
    DesignDecisionSummary,
    DesignDirection,
    HeroComposition,
    MotionProfile,
    SectionType,
    ThemeConfig,
    ThemeFontSizes,
    ThemePalette,
    ThemePreset,
    TypographyPairingId,
    WebsiteGenerationPreferences,
    WebsitePage,
)


@dataclass(frozen=True)
class TypographyPairingSpec:
    """Controlled typography pairing entry with safe font stacks and weights."""

    pairing_id: TypographyPairingId
    label: str
    heading_font: str
    body_font: str
    heading_weights: tuple[int, ...]
    body_weights: tuple[int, ...]
    heading_fallback: str
    body_fallback: str
    scale: Literal["compact", "balanced", "editorial"]
    font_sizes: ThemeFontSizes
    suitable_directions: tuple[DesignDirection, ...]


TYPOGRAPHY_PAIRINGS: dict[TypographyPairingId, TypographyPairingSpec] = {
    TypographyPairingId.MODERN_HUMANIST: TypographyPairingSpec(
        pairing_id=TypographyPairingId.MODERN_HUMANIST,
        label="DM Sans + Inter",
        heading_font="DM Sans",
        body_font="Inter",
        heading_weights=(500, 600, 700),
        body_weights=(400, 500, 600),
        heading_fallback='"DM Sans", ui-sans-serif, system-ui, sans-serif',
        body_fallback='"Inter", ui-sans-serif, system-ui, sans-serif',
        scale="balanced",
        font_sizes=ThemeFontSizes(h1="2.75rem", h2="2rem", h3="1.375rem", body="1rem", small="0.875rem"),
        suitable_directions=(DesignDirection.MINIMAL_MODERN, DesignDirection.CLINICAL_CALM),
    ),
    TypographyPairingId.EDITORIAL_SERIF: TypographyPairingSpec(
        pairing_id=TypographyPairingId.EDITORIAL_SERIF,
        label="Fraunces + Plus Jakarta Sans",
        heading_font="Fraunces",
        body_font="Plus Jakarta Sans",
        heading_weights=(500, 600),
        body_weights=(400, 500, 600),
        heading_fallback='"Fraunces", Georgia, Cambria, serif',
        body_fallback='"Plus Jakarta Sans", ui-sans-serif, system-ui, sans-serif',
        scale="editorial",
        font_sizes=ThemeFontSizes(h1="2.95rem", h2="2.125rem", h3="1.375rem", body="1rem", small="0.875rem"),
        suitable_directions=(DesignDirection.WARM_ARTISAN, DesignDirection.EDITORIAL_LUXURY),
    ),
    TypographyPairingId.LUXURY_DISPLAY: TypographyPairingSpec(
        pairing_id=TypographyPairingId.LUXURY_DISPLAY,
        label="Playfair Display + DM Sans",
        heading_font="Playfair Display",
        body_font="DM Sans",
        heading_weights=(500, 600, 700),
        body_weights=(400, 500, 600),
        heading_fallback='"Playfair Display", Georgia, serif',
        body_fallback='"DM Sans", ui-sans-serif, system-ui, sans-serif',
        scale="editorial",
        font_sizes=ThemeFontSizes(h1="3.1rem", h2="2.2rem", h3="1.4rem", body="1rem", small="0.875rem"),
        suitable_directions=(DesignDirection.EDITORIAL_LUXURY, DesignDirection.WARM_ARTISAN),
    ),
    TypographyPairingId.CLEAN_AUTHORITY: TypographyPairingSpec(
        pairing_id=TypographyPairingId.CLEAN_AUTHORITY,
        label="Plus Jakarta Sans + Inter",
        heading_font="Plus Jakarta Sans",
        body_font="Inter",
        heading_weights=(500, 600, 700),
        body_weights=(400, 500, 600),
        heading_fallback='"Plus Jakarta Sans", ui-sans-serif, system-ui, sans-serif',
        body_fallback='"Inter", ui-sans-serif, system-ui, sans-serif',
        scale="balanced",
        font_sizes=ThemeFontSizes(h1="2.65rem", h2="1.95rem", h3="1.3rem", body="1rem", small="0.875rem"),
        suitable_directions=(DesignDirection.PROFESSIONAL_CORPORATE, DesignDirection.CLINICAL_CALM),
    ),
    TypographyPairingId.BOLD_GEOMETRIC: TypographyPairingSpec(
        pairing_id=TypographyPairingId.BOLD_GEOMETRIC,
        label="Outfit + Inter",
        heading_font="Outfit",
        body_font="Inter",
        heading_weights=(500, 600, 700),
        body_weights=(400, 500, 600),
        heading_fallback='"Outfit", ui-sans-serif, system-ui, sans-serif',
        body_fallback='"Inter", ui-sans-serif, system-ui, sans-serif',
        scale="balanced",
        font_sizes=ThemeFontSizes(h1="3rem", h2="2.125rem", h3="1.375rem", body="1rem", small="0.875rem"),
        suitable_directions=(DesignDirection.BOLD_CONTEMPORARY, DesignDirection.MINIMAL_MODERN),
    ),
    TypographyPairingId.PLAYFUL_STUDIO: TypographyPairingSpec(
        pairing_id=TypographyPairingId.PLAYFUL_STUDIO,
        label="Outfit + Plus Jakarta Sans",
        heading_font="Outfit",
        body_font="Plus Jakarta Sans",
        heading_weights=(600, 700),
        body_weights=(400, 500, 600),
        heading_fallback='"Outfit", ui-sans-serif, system-ui, sans-serif',
        body_fallback='"Plus Jakarta Sans", ui-sans-serif, system-ui, sans-serif',
        scale="balanced",
        font_sizes=ThemeFontSizes(h1="2.9rem", h2="2.05rem", h3="1.35rem", body="1rem", small="0.875rem"),
        suitable_directions=(DesignDirection.PLAYFUL_COLORFUL, DesignDirection.BOLD_CONTEMPORARY),
    ),
    TypographyPairingId.BOTANICAL_LITERARY: TypographyPairingSpec(
        pairing_id=TypographyPairingId.BOTANICAL_LITERARY,
        label="Lora + DM Sans",
        heading_font="Lora",
        body_font="DM Sans",
        heading_weights=(500, 600),
        body_weights=(400, 500, 600),
        heading_fallback='"Lora", Georgia, Cambria, serif',
        body_fallback='"DM Sans", ui-sans-serif, system-ui, sans-serif',
        scale="editorial",
        font_sizes=ThemeFontSizes(h1="2.85rem", h2="2rem", h3="1.35rem", body="1rem", small="0.875rem"),
        suitable_directions=(DesignDirection.NATURE_ORGANIC, DesignDirection.WARM_ARTISAN),
    ),
}


@dataclass(frozen=True)
class DesignDirectionSpec:
    """Complete architectural specification for one of the 8 design directions."""

    direction: DesignDirection
    label: str
    mapped_preset: ThemePreset
    palette: ThemePalette
    palette_behavior: str
    typography_character: str
    default_pairing: TypographyPairingId
    spacing_scale: Literal["compact", "comfortable", "spacious"]
    border_radius: Literal["none", "sm", "md", "lg", "full"]
    button_style: Literal["solid", "soft", "outline", "pill"]
    card_style: Literal["flat", "bordered", "elevated"]
    layout_width: Literal["narrow", "standard", "wide"]
    visual_hierarchy: str
    image_treatment: str
    default_hero: HeroComposition
    preferred_heroes: tuple[HeroComposition, ...]
    default_motion: MotionProfile
    appropriate_categories: tuple[BusinessCategory, ...]
    section_variants: dict[SectionType, str]


DESIGN_DIRECTIONS: dict[DesignDirection, DesignDirectionSpec] = {
    DesignDirection.MINIMAL_MODERN: DesignDirectionSpec(
        direction=DesignDirection.MINIMAL_MODERN,
        label="Minimal Modern",
        mapped_preset=ThemePreset.MODERN_MINIMAL,
        palette=ThemePalette(
            primary="#1F4D3A",
            secondary="#F2EEE6",
            accent="#2C684F",
            background="#FAF8F4",
            surface="#FFFFFF",
            text_primary="#1B1D1A",
            text_secondary="#5F635B",
            text_on_primary="#FAF8F4",
            border="#E4DFD4",
        ),
        palette_behavior="High-whitespace warm alabaster ground anchored by restrained pine ink",
        typography_character="Clean geometric sans pairings with crisp weight contrast",
        default_pairing=TypographyPairingId.MODERN_HUMANIST,
        spacing_scale="comfortable",
        border_radius="md",
        button_style="solid",
        card_style="bordered",
        layout_width="standard",
        visual_hierarchy="Direct headline first, modular three-column offerings, calm action band",
        image_treatment="Crisp 4:3 rectangular framing with quiet 1px borders and zero overlays",
        default_hero=HeroComposition.MINIMAL_TYPOGRAPHIC,
        preferred_heroes=(HeroComposition.MINIMAL_TYPOGRAPHIC, HeroComposition.SPLIT_EDITORIAL),
        default_motion=MotionProfile.RESTRAINED,
        appropriate_categories=(
            BusinessCategory.RETAIL_SHOP,
            BusinessCategory.RESTAURANT_CAFE,
            BusinessCategory.CONSULTANCY_AGENCY,
            BusinessCategory.OTHER,
        ),
        section_variants={
            SectionType.SERVICES: "grid",
            SectionType.PRODUCTS: "grid",
            SectionType.MENU: "editorial_list",
            SectionType.ABOUT: "split",
            SectionType.FEATURES: "editorial_columns",
            SectionType.CTA: "minimal_band",
        },
    ),
    DesignDirection.WARM_ARTISAN: DesignDirectionSpec(
        direction=DesignDirection.WARM_ARTISAN,
        label="Warm Artisan",
        mapped_preset=ThemePreset.WARM_WELCOMING,
        palette=ThemePalette(
            primary="#8C4A2F",
            secondary="#F7EFE6",
            accent="#B86B43",
            background="#FCF9F4",
            surface="#FFFFFF",
            text_primary="#231D18",
            text_secondary="#665C53",
            text_on_primary="#FCF9F4",
            border="#EAE0D5",
        ),
        palette_behavior="Textured parchment ivory paired with kiln terracotta and deep espresso text",
        typography_character="Expressive warm serif headings matched with approachable humanist sans",
        default_pairing=TypographyPairingId.EDITORIAL_SERIF,
        spacing_scale="comfortable",
        border_radius="lg",
        button_style="pill",
        card_style="bordered",
        layout_width="standard",
        visual_hierarchy="Craft story & featured offerings foregrounded with inviting pill actions",
        image_treatment="Warm 16:10 natural-light frames with generous corners and tactile borders",
        default_hero=HeroComposition.SPLIT_EDITORIAL,
        preferred_heroes=(HeroComposition.SPLIT_EDITORIAL, HeroComposition.LAYERED_DEPTH),
        default_motion=MotionProfile.EDITORIAL,
        appropriate_categories=(
            BusinessCategory.RESTAURANT_CAFE,
            BusinessCategory.SALON_BEAUTY,
            BusinessCategory.RETAIL_SHOP,
            BusinessCategory.OTHER,
        ),
        section_variants={
            SectionType.SERVICES: "featured_cards",
            SectionType.PRODUCTS: "featured_cards",
            SectionType.MENU: "editorial_list",
            SectionType.ABOUT: "editorial_story",
            SectionType.FEATURES: "alternating_rows",
            SectionType.CTA: "split_card",
        },
    ),
    DesignDirection.EDITORIAL_LUXURY: DesignDirectionSpec(
        direction=DesignDirection.EDITORIAL_LUXURY,
        label="Editorial Luxury",
        mapped_preset=ThemePreset.ELEGANT_PREMIUM,
        palette=ThemePalette(
            primary="#5E3A2D",
            secondary="#F5EFEA",
            accent="#8C5843",
            background="#FBF9F6",
            surface="#FFFFFF",
            text_primary="#1E1916",
            text_secondary="#655B54",
            text_on_primary="#FBF9F6",
            border="#E7DDD4",
        ),
        palette_behavior="Tonal limestone and burnished bronze with deep cocoa-ink authority",
        typography_character="High-contrast editorial serif display with quiet balanced body text",
        default_pairing=TypographyPairingId.LUXURY_DISPLAY,
        spacing_scale="spacious",
        border_radius="sm",
        button_style="solid",
        card_style="elevated",
        layout_width="standard",
        visual_hierarchy="Spacious editorial rhythm letting signature offerings and story breathe",
        image_treatment="Portrait-proportioned focal frames with subtle elevation and hairline trim",
        default_hero=HeroComposition.ASYMMETRIC_SHOWCASE,
        preferred_heroes=(HeroComposition.ASYMMETRIC_SHOWCASE, HeroComposition.LAYERED_DEPTH),
        default_motion=MotionProfile.EDITORIAL,
        appropriate_categories=(
            BusinessCategory.SALON_BEAUTY,
            BusinessCategory.CONSULTANCY_AGENCY,
            BusinessCategory.RESTAURANT_CAFE,
            BusinessCategory.RETAIL_SHOP,
        ),
        section_variants={
            SectionType.SERVICES: "editorial_list",
            SectionType.PRODUCTS: "featured_cards",
            SectionType.MENU: "editorial_list",
            SectionType.ABOUT: "editorial_story",
            SectionType.FEATURES: "editorial_columns",
            SectionType.CTA: "split_card",
        },
    ),
    DesignDirection.BOLD_CONTEMPORARY: DesignDirectionSpec(
        direction=DesignDirection.BOLD_CONTEMPORARY,
        label="Bold Contemporary",
        mapped_preset=ThemePreset.BOLD_CONTEMPORARY,
        palette=ThemePalette(
            primary="#0F766E",
            secondary="#EDF7F6",
            accent="#115E59",
            background="#FFFFFF",
            surface="#F8FAFC",
            text_primary="#111827",
            text_secondary="#4B5563",
            text_on_primary="#FFFFFF",
            border="#E5E7EB",
        ),
        palette_behavior="High-contrast stark white ground against decisive deep teal accents",
        typography_character="Strong geometric sans headings built for sharp visual punch",
        default_pairing=TypographyPairingId.BOLD_GEOMETRIC,
        spacing_scale="comfortable",
        border_radius="md",
        button_style="solid",
        card_style="elevated",
        layout_width="wide",
        visual_hierarchy="Statement hero leading quickly into bento offerings and clear conversion CTA",
        image_treatment="Full-bleed cropped contemporary containers with crisp edge definition",
        default_hero=HeroComposition.CENTERED_STATEMENT,
        preferred_heroes=(HeroComposition.CENTERED_STATEMENT, HeroComposition.ASYMMETRIC_SHOWCASE),
        default_motion=MotionProfile.SCROLL_SHOWCASE,
        appropriate_categories=(
            BusinessCategory.EDUCATION_COACHING,
            BusinessCategory.CONSULTANCY_AGENCY,
            BusinessCategory.RESTAURANT_CAFE,
            BusinessCategory.RETAIL_SHOP,
        ),
        section_variants={
            SectionType.SERVICES: "bento",
            SectionType.PRODUCTS: "bento",
            SectionType.MENU: "bento",
            SectionType.ABOUT: "timeline_facts",
            SectionType.FEATURES: "icon_grid",
            SectionType.CTA: "banner",
        },
    ),
    DesignDirection.CLINICAL_CALM: DesignDirectionSpec(
        direction=DesignDirection.CLINICAL_CALM,
        label="Clinical Calm",
        mapped_preset=ThemePreset.NATURAL_ORGANIC,
        palette=ThemePalette(
            primary="#1D5B52",
            secondary="#ECF4F2",
            accent="#357A6E",
            background="#F7FAFA",
            surface="#FFFFFF",
            text_primary="#132220",
            text_secondary="#4F6360",
            text_on_primary="#FFFFFF",
            border="#D6E4E1",
        ),
        palette_behavior="Reassuring mineral white and pale eucalyptus reducing visitor anxiety",
        typography_character="Highly legible modern humanist sans prioritized for patient clarity",
        default_pairing=TypographyPairingId.CLEAN_AUTHORITY,
        spacing_scale="comfortable",
        border_radius="md",
        button_style="solid",
        card_style="bordered",
        layout_width="standard",
        visual_hierarchy="Specialty credentials, practitioner trust, and fast booking prominence",
        image_treatment="Calm daylight spaces framed neatly with gentle borders and balanced crops",
        default_hero=HeroComposition.SPLIT_EDITORIAL,
        preferred_heroes=(HeroComposition.SPLIT_EDITORIAL, HeroComposition.CENTERED_STATEMENT),
        default_motion=MotionProfile.RESTRAINED,
        appropriate_categories=(
            BusinessCategory.HEALTHCARE_CLINIC,
            BusinessCategory.EDUCATION_COACHING,
            BusinessCategory.SALON_BEAUTY,
        ),
        section_variants={
            SectionType.SERVICES: "grid",
            SectionType.PRODUCTS: "grid",
            SectionType.MENU: "grid",
            SectionType.ABOUT: "timeline_facts",
            SectionType.FEATURES: "icon_grid",
            SectionType.CTA: "split_card",
        },
    ),
    DesignDirection.PROFESSIONAL_CORPORATE: DesignDirectionSpec(
        direction=DesignDirection.PROFESSIONAL_CORPORATE,
        label="Professional Corporate",
        mapped_preset=ThemePreset.PROFESSIONAL_CORPORATE,
        palette=ThemePalette(
            primary="#1E3A5F",
            secondary="#EEF2F6",
            accent="#2B5998",
            background="#F8FAFC",
            surface="#FFFFFF",
            text_primary="#0F172A",
            text_secondary="#475569",
            text_on_primary="#FFFFFF",
            border="#E2E8F0",
        ),
        palette_behavior="Authoritative deep navy paired with structured cool slate neutrals",
        typography_character="Crisp structural sans headings with neutral analytical body type",
        default_pairing=TypographyPairingId.CLEAN_AUTHORITY,
        spacing_scale="comfortable",
        border_radius="sm",
        button_style="solid",
        card_style="bordered",
        layout_width="wide",
        visual_hierarchy="Expertise scope first, structured proof blocks, formal consultation CTA",
        image_treatment="Architectural wide proportions with disciplined sm corner precision",
        default_hero=HeroComposition.SPLIT_EDITORIAL,
        preferred_heroes=(HeroComposition.SPLIT_EDITORIAL, HeroComposition.MINIMAL_TYPOGRAPHIC),
        default_motion=MotionProfile.NONE,
        appropriate_categories=(
            BusinessCategory.CONSULTANCY_AGENCY,
            BusinessCategory.HEALTHCARE_CLINIC,
            BusinessCategory.EDUCATION_COACHING,
            BusinessCategory.OTHER,
        ),
        section_variants={
            SectionType.SERVICES: "featured_cards",
            SectionType.PRODUCTS: "grid",
            SectionType.MENU: "grid",
            SectionType.ABOUT: "timeline_facts",
            SectionType.FEATURES: "alternating_rows",
            SectionType.CTA: "banner",
        },
    ),
    DesignDirection.PLAYFUL_COLORFUL: DesignDirectionSpec(
        direction=DesignDirection.PLAYFUL_COLORFUL,
        label="Playful & Vibrant",
        mapped_preset=ThemePreset.BOLD_CONTEMPORARY,
        palette=ThemePalette(
            primary="#B84A27",
            secondary="#FDF0E6",
            accent="#D97706",
            background="#FFFDF8",
            surface="#FFFFFF",
            text_primary="#221814",
            text_secondary="#62524B",
            text_on_primary="#FFFDF8",
            border="#F0DDD0",
        ),
        palette_behavior="Sunlit warm cream canvas energized by lively terracotta and amber accents",
        typography_character="Rounded friendly geometric display headings paired with open sans body",
        default_pairing=TypographyPairingId.PLAYFUL_STUDIO,
        spacing_scale="comfortable",
        border_radius="lg",
        button_style="pill",
        card_style="flat",
        layout_width="standard",
        visual_hierarchy="Lively showcase-first ordering with scannable bilingual cards and soft pills",
        image_treatment="Soft-cornered bright focal framing designed for appetizing or joyful items",
        default_hero=HeroComposition.ASYMMETRIC_SHOWCASE,
        preferred_heroes=(HeroComposition.ASYMMETRIC_SHOWCASE, HeroComposition.CENTERED_STATEMENT),
        default_motion=MotionProfile.SCROLL_SHOWCASE,
        appropriate_categories=(
            BusinessCategory.RESTAURANT_CAFE,
            BusinessCategory.RETAIL_SHOP,
            BusinessCategory.EDUCATION_COACHING,
            BusinessCategory.SALON_BEAUTY,
        ),
        section_variants={
            SectionType.SERVICES: "bento",
            SectionType.PRODUCTS: "bento",
            SectionType.MENU: "featured_cards",
            SectionType.ABOUT: "split",
            SectionType.FEATURES: "icon_grid",
            SectionType.CTA: "split_card",
        },
    ),
    DesignDirection.NATURE_ORGANIC: DesignDirectionSpec(
        direction=DesignDirection.NATURE_ORGANIC,
        label="Nature & Organic",
        mapped_preset=ThemePreset.NATURAL_ORGANIC,
        palette=ThemePalette(
            primary="#2D5A3C",
            secondary="#EFF3EC",
            accent="#4F7F5B",
            background="#F7F8F3",
            surface="#FFFFFF",
            text_primary="#1C241C",
            text_secondary="#586357",
            text_on_primary="#F7F8F3",
            border="#DFE5DA",
        ),
        palette_behavior="Botanical sage leaves and warm limestone grounded in calm moss greens",
        typography_character="Gentle literary serif headings matched with clean natural sans body",
        default_pairing=TypographyPairingId.BOTANICAL_LITERARY,
        spacing_scale="spacious",
        border_radius="lg",
        button_style="soft",
        card_style="bordered",
        layout_width="standard",
        visual_hierarchy="Calm story-led pacing balancing origin values and transparent services",
        image_treatment="Soft organic lg radius frames highlighting natural light and textures",
        default_hero=HeroComposition.LAYERED_DEPTH,
        preferred_heroes=(HeroComposition.LAYERED_DEPTH, HeroComposition.SPLIT_EDITORIAL),
        default_motion=MotionProfile.RESTRAINED,
        appropriate_categories=(
            BusinessCategory.HEALTHCARE_CLINIC,
            BusinessCategory.SALON_BEAUTY,
            BusinessCategory.RESTAURANT_CAFE,
            BusinessCategory.RETAIL_SHOP,
            BusinessCategory.OTHER,
        ),
        section_variants={
            SectionType.SERVICES: "editorial_list",
            SectionType.PRODUCTS: "featured_cards",
            SectionType.MENU: "editorial_list",
            SectionType.ABOUT: "editorial_story",
            SectionType.FEATURES: "alternating_rows",
            SectionType.CTA: "minimal_band",
        },
    ),
}


PRESET_TO_DIRECTION: dict[ThemePreset, DesignDirection] = {
    ThemePreset.MODERN_MINIMAL: DesignDirection.MINIMAL_MODERN,
    ThemePreset.ELEGANT_PREMIUM: DesignDirection.EDITORIAL_LUXURY,
    ThemePreset.WARM_WELCOMING: DesignDirection.WARM_ARTISAN,
    ThemePreset.PROFESSIONAL_CORPORATE: DesignDirection.PROFESSIONAL_CORPORATE,
    ThemePreset.BOLD_CONTEMPORARY: DesignDirection.BOLD_CONTEMPORARY,
    ThemePreset.NATURAL_ORGANIC: DesignDirection.NATURE_ORGANIC,
}


# Validated layout variants allowed per controlled section type (never invalid mixes)
SECTION_ALLOWED_VARIANTS: dict[SectionType, tuple[str, ...]] = {
    SectionType.HERO: (
        HeroComposition.SPLIT_EDITORIAL.value,
        HeroComposition.LAYERED_DEPTH.value,
        HeroComposition.CENTERED_STATEMENT.value,
        HeroComposition.ASYMMETRIC_SHOWCASE.value,
        HeroComposition.MINIMAL_TYPOGRAPHIC.value,
        "centered",
        "split",
    ),
    SectionType.SERVICES: ("grid", "bento", "editorial_list", "featured_cards"),
    SectionType.PRODUCTS: ("grid", "bento", "editorial_list", "featured_cards"),
    SectionType.MENU: ("grid", "bento", "editorial_list", "featured_cards"),
    SectionType.ABOUT: ("split", "editorial_story", "timeline_facts"),
    SectionType.FEATURES: ("icon_grid", "alternating_rows", "editorial_columns", "grid"),
    SectionType.CTA: ("banner", "split_card", "minimal_band"),
    SectionType.CONTACT: ("split", "list"),
    SectionType.BOOKING: ("split", "banner"),
    SectionType.LOCATION: ("split", "compact"),
    SectionType.FAQ: ("list", "grid"),
    SectionType.TEAM: ("grid", "list"),
    SectionType.PRICING: ("grid", "list"),
    SectionType.OPENING_HOURS: ("compact", "banner"),
    SectionType.FOOTER: ("compact",),
}


_CATEGORY_SIGNAL_MATRIX: dict[BusinessCategory, dict[DesignDirection, tuple[str, ...]]] = {
    BusinessCategory.RESTAURANT_CAFE: {
        DesignDirection.EDITORIAL_LUXURY: ("fine dining", "tasting", "chef's table", "bistro", "wine", "upscale", "luxury"),
        DesignDirection.PLAYFUL_COLORFUL: ("gelato", "ice cream", "dessert", "waffle", "boba", "vibrant", "fun", "street food", "kids"),
        DesignDirection.NATURE_ORGANIC: ("organic", "farm to table", "vegan", "plant-based", "botanical", "matcha", "garden"),
        DesignDirection.MINIMAL_MODERN: ("roastery", "espresso bar", "specialty coffee", "pour-over", "minimal", "urban"),
        DesignDirection.BOLD_CONTEMPORARY: ("craft burger", "modern", "taproom", "late night", "bold"),
        DesignDirection.WARM_ARTISAN: ("sourdough", "bakery", "handmade", "cozy", "family", "heritage", "traditional", "home-style"),
    },
    BusinessCategory.SALON_BEAUTY: {
        DesignDirection.EDITORIAL_LUXURY: ("bridal", "luxury", "couture", "bespoke", "editorial", "sculpt"),
        DesignDirection.NATURE_ORGANIC: ("ayurvedic", "botanical", "herbal", "spa", "organic", "holistic"),
        DesignDirection.PLAYFUL_COLORFUL: ("nail art", "color studio", "trendy", "youth", "creative", "vibrant"),
        DesignDirection.MINIMAL_MODERN: ("unisex", "clean", "minimal", "precision", "barber"),
        DesignDirection.CLINICAL_CALM: ("derma", "skin clinic", "laser", "aesthetic medicine"),
    },
    BusinessCategory.HEALTHCARE_CLINIC: {
        DesignDirection.PLAYFUL_COLORFUL: ("pediatric", "children", "kids", "child-friendly"),
        DesignDirection.NATURE_ORGANIC: ("ayurveda", "holistic", "naturopathy", "yoga therapy", "herbal"),
        DesignDirection.PROFESSIONAL_CORPORATE: ("multispeciality", "hospital", "surgical", "diagnostics", "diagnostic"),
        DesignDirection.EDITORIAL_LUXURY: ("cosmetic", "aesthetic", "smile design", "concierge"),
        DesignDirection.CLINICAL_CALM: ("dental", "family", "preventive", "calm", "gentle", "physiotherapy"),
    },
    BusinessCategory.RETAIL_SHOP: {
        DesignDirection.WARM_ARTISAN: ("handloom", "artisan", "pottery", "craft", "brass", "handcrafted", "textile"),
        DesignDirection.EDITORIAL_LUXURY: ("jewellery", "jewelry", "boutique", "bridal", "designer", "bespoke", "curated"),
        DesignDirection.BOLD_CONTEMPORARY: ("streetwear", "sneaker", "electronics", "gaming", "contemporary", "sports"),
        DesignDirection.PLAYFUL_COLORFUL: ("toys", "gifting", "stationery", "kids", "colorful", "festive"),
        DesignDirection.NATURE_ORGANIC: ("organic", "eco", "sustainable", "bamboo", "linen", "zero waste"),
        DesignDirection.MINIMAL_MODERN: ("minimal", "modern", "home goods", "essentials"),
    },
    BusinessCategory.CONSULTANCY_AGENCY: {
        DesignDirection.EDITORIAL_LUXURY: ("architecture", "interior design", "bespoke", "studio", "luxury"),
        DesignDirection.BOLD_CONTEMPORARY: ("branding", "creative agency", "digital product", "growth", "modern"),
        DesignDirection.MINIMAL_MODERN: ("design system", "minimal", "ux", "boutique"),
        DesignDirection.PROFESSIONAL_CORPORATE: ("tax", "gst", "legal", "audit", "compliance", "advisory", "financial", "enterprise"),
    },
    BusinessCategory.EDUCATION_COACHING: {
        DesignDirection.PLAYFUL_COLORFUL: ("preschool", "art class", "music", "kids", "creative", "robotics"),
        DesignDirection.PROFESSIONAL_CORPORATE: ("executive", "mba", "certification", "career", "corporate training", "upsc"),
        DesignDirection.CLINICAL_CALM: ("counselling", "special education", "calm", "mentorship"),
        DesignDirection.BOLD_CONTEMPORARY: ("coding", "jee", "neet", "competitive", "bootcamp", "cohort"),
    },
}


@dataclass(frozen=True)
class SelectedDesignDecisions:
    """Resolved, schema-validated design plan ready for ThemeGenerator, Planner, and ContentGenerator."""

    direction_spec: DesignDirectionSpec
    typography_pairing: TypographyPairingSpec
    hero_composition: HeroComposition
    motion_profile: MotionProfile
    section_variants: dict[SectionType, str]
    design_reasoning: str
    preserved_from_previous_draft: bool = False


class DesignDecisionEngine:
    """Selects structurally distinct, profile-grounded design decisions without randomness."""

    @staticmethod
    def _collect_signal_corpus(profile_res: BusinessProfileResponse) -> str:
        p = profile_res.profile
        parts: list[str] = [
            p.identity.business_name.value,
            p.identity.description.value,
            p.identity.tagline.value if p.identity.tagline else "",
            *(p.brand_identity.brand_personality.value if p.brand_identity.brand_personality else []),
            p.brand_identity.preferred_communication_tone.value
            if p.brand_identity.preferred_communication_tone
            else "",
            *(p.brand_identity.visual_preferences.value if p.brand_identity.visual_preferences else []),
            *(p.brand_identity.brand_references.value if p.brand_identity.brand_references else []),
            *(p.audience.target_customer_groups.value if p.audience.target_customer_groups else []),
            *(p.offerings.categories.value if p.offerings.categories else []),
            *(item.name for item in (p.offerings.products + p.offerings.services)),
            *(p.unique_selling_proposition.main_differentiators.value if p.unique_selling_proposition.main_differentiators else []),
        ]
        for val in p.industry_specific.values():
            if val and val.value:
                parts.append(str(val.value))
        return " ".join(part.lower() for part in parts if part)

    @classmethod
    def _infer_direction_from_profile(
        cls,
        *,
        profile_res: BusinessProfileResponse,
        corpus: str,
        gemini_direction: Optional[DesignDirection],
    ) -> tuple[DesignDirection, str]:
        category = profile_res.profile.identity.category.value

        # 1. Rank directions by count of matching industry/personality signals so multi-signal profiles avoid brittle first-hit bias
        category_rules = _CATEGORY_SIGNAL_MATRIX.get(category, {})
        best_direction: Optional[DesignDirection] = None
        best_matches: list[str] = []
        for direction, keywords in category_rules.items():
            matched = [kw for kw in keywords if kw in corpus]
            if len(matched) > len(best_matches):
                best_direction = direction
                best_matches = matched
        if best_direction is not None and best_matches:
            return (
                best_direction,
                f"Matched {category.value} profile signals ({', '.join(best_matches[:3])}) to {DESIGN_DIRECTIONS[best_direction].label}.",
            )

        # 2. Validate Gemini's explicit recommendation if provided & sane
        if isinstance(gemini_direction, DesignDirection) and gemini_direction in DESIGN_DIRECTIONS:
            return (
                gemini_direction,
                f"Selected {DESIGN_DIRECTIONS[gemini_direction].label} from AI architectural analysis of brand tone and offerings.",
            )

        # 3. Goal-sensitive fallback within category (prevents identical template per category)
        goal = profile_res.profile.website_objectives.primary_goal.value
        fallback_by_cat_goal: dict[BusinessCategory, DesignDirection] = {
            BusinessCategory.RESTAURANT_CAFE: (
                DesignDirection.MINIMAL_MODERN
                if goal == BusinessGoal.SHOWCASE_OFFERINGS
                else DesignDirection.WARM_ARTISAN
            ),
            BusinessCategory.SALON_BEAUTY: (
                DesignDirection.WARM_ARTISAN
                if goal == BusinessGoal.BUILD_ONLINE_PRESENCE
                else DesignDirection.EDITORIAL_LUXURY
            ),
            BusinessCategory.HEALTHCARE_CLINIC: DesignDirection.CLINICAL_CALM,
            BusinessCategory.RETAIL_SHOP: (
                DesignDirection.BOLD_CONTEMPORARY
                if len(profile_res.profile.offerings.products) >= 4
                else DesignDirection.MINIMAL_MODERN
            ),
            BusinessCategory.CONSULTANCY_AGENCY: DesignDirection.PROFESSIONAL_CORPORATE,
            BusinessCategory.EDUCATION_COACHING: DesignDirection.BOLD_CONTEMPORARY,
            BusinessCategory.OTHER: DesignDirection.MINIMAL_MODERN,
        }
        chosen = fallback_by_cat_goal.get(category, DesignDirection.MINIMAL_MODERN)
        return (
            chosen,
            f"Derived {DESIGN_DIRECTIONS[chosen].label} from category ({category.value}) and primary objective ({goal.value}).",
        )

    @staticmethod
    def _select_hero_composition(
        *,
        direction_spec: DesignDirectionSpec,
        profile_res: BusinessProfileResponse,
        corpus: str,
        gemini_hero: Optional[HeroComposition],
    ) -> HeroComposition:
        if isinstance(gemini_hero, HeroComposition):
            return gemini_hero

        goal = profile_res.profile.website_objectives.primary_goal.value
        num_offerings = len(profile_res.profile.offerings.products) + len(profile_res.profile.offerings.services)

        if any(w in corpus for w in ("luxury", "studio", "craft", "atelier", "handmade", "bespoke")):
            return (
                HeroComposition.LAYERED_DEPTH
                if HeroComposition.LAYERED_DEPTH in direction_spec.preferred_heroes
                else HeroComposition.ASYMMETRIC_SHOWCASE
            )
        if goal == BusinessGoal.SHOWCASE_OFFERINGS and num_offerings >= 3:
            return HeroComposition.ASYMMETRIC_SHOWCASE
        if goal == BusinessGoal.RECEIVE_BOOKINGS:
            return HeroComposition.SPLIT_EDITORIAL
        if direction_spec.direction == DesignDirection.MINIMAL_MODERN:
            return HeroComposition.MINIMAL_TYPOGRAPHIC
        return direction_spec.default_hero

    @staticmethod
    def _select_typography_pairing(
        *,
        direction_spec: DesignDirectionSpec,
        corpus: str,
        gemini_pairing: Optional[TypographyPairingId],
    ) -> TypographyPairingSpec:
        if isinstance(gemini_pairing, TypographyPairingId) and gemini_pairing in TYPOGRAPHY_PAIRINGS:
            spec = TYPOGRAPHY_PAIRINGS[gemini_pairing]
            if direction_spec.direction in spec.suitable_directions:
                return spec

        if "modern" in corpus and direction_spec.direction == DesignDirection.EDITORIAL_LUXURY:
            return TYPOGRAPHY_PAIRINGS[TypographyPairingId.EDITORIAL_SERIF]
        if any(w in corpus for w in ("executive", "hospital", "corporate", "b2b")):
            return TYPOGRAPHY_PAIRINGS[TypographyPairingId.CLEAN_AUTHORITY]

        return TYPOGRAPHY_PAIRINGS[direction_spec.default_pairing]

    @staticmethod
    def _select_motion_profile(
        *,
        direction_spec: DesignDirectionSpec,
        category: BusinessCategory,
        corpus: str,
        gemini_motion: Optional[MotionProfile],
    ) -> MotionProfile:
        # Healthcare / legal / urgent clinical trusts always stay restrained or none
        if category == BusinessCategory.HEALTHCARE_CLINIC and "hospital" in corpus:
            return MotionProfile.NONE
        if isinstance(gemini_motion, MotionProfile):
            # Never apply heavy showcase motion onto clinical or formal corporate sites
            if category in (BusinessCategory.HEALTHCARE_CLINIC, BusinessCategory.CONSULTANCY_AGENCY) and gemini_motion == MotionProfile.SCROLL_SHOWCASE:
                return MotionProfile.RESTRAINED
            return gemini_motion
        return direction_spec.default_motion

    @staticmethod
    def _resolve_section_variants(
        *,
        direction_spec: DesignDirectionSpec,
        profile_res: BusinessProfileResponse,
        corpus: str,
        gemini_section_variants: Optional[dict[SectionType, str]] = None,
    ) -> dict[SectionType, str]:
        variants = dict(direction_spec.section_variants)
        num_offerings = len(profile_res.profile.offerings.products) + len(profile_res.profile.offerings.services)

        # Structural diversity driven by actual offerings volume / style
        if num_offerings >= 4 and direction_spec.direction in (DesignDirection.BOLD_CONTEMPORARY, DesignDirection.PLAYFUL_COLORFUL, DesignDirection.MINIMAL_MODERN):
            variants[SectionType.SERVICES] = "bento"
            variants[SectionType.PRODUCTS] = "bento"
        elif 1 <= num_offerings <= 2:
            variants[SectionType.SERVICES] = "featured_cards"
            variants[SectionType.PRODUCTS] = "featured_cards"

        if any(w in corpus for w in ("story", "heritage", "founded", "craft")):
            variants[SectionType.ABOUT] = "editorial_story"

        if gemini_section_variants:
            for stype, candidate in gemini_section_variants.items():
                allowed = SECTION_ALLOWED_VARIANTS.get(stype, ())
                if candidate in allowed:
                    variants[stype] = candidate

        return variants

    @classmethod
    def decide(
        cls,
        *,
        profile_res: BusinessProfileResponse,
        preferences: Optional[WebsiteGenerationPreferences] = None,
        gemini_direction: Optional[DesignDirection] = None,
        gemini_hero: Optional[HeroComposition] = None,
        gemini_pairing: Optional[TypographyPairingId] = None,
        gemini_motion: Optional[MotionProfile] = None,
        gemini_section_variants: Optional[dict[SectionType, str]] = None,
        gemini_reason: Optional[str] = None,
        previous_theme: Optional[ThemeConfig] = None,
    ) -> SelectedDesignDecisions:
        """Compute validated structural design decisions anchored in verified business data."""
        corpus = cls._collect_signal_corpus(profile_res)
        category = profile_res.profile.identity.category.value

        has_explicit_design_override = bool(
            preferences
            and (
                preferences.preferred_design_direction is not None
                or preferences.preferred_theme_preset is not None
                or preferences.preferred_hero_composition is not None
                or preferences.preferred_typography_pairing is not None
                or preferences.preferred_motion_profile is not None
            )
        )

        # Requirement 8: Do not silently overwrite prior selected design settings on regeneration
        if previous_theme is not None and not has_explicit_design_override:
            prev_direction = (
                previous_theme.design_direction
                or PRESET_TO_DIRECTION.get(previous_theme.preset, DesignDirection.MINIMAL_MODERN)
            )
            direction_spec = DESIGN_DIRECTIONS[prev_direction]
            prev_pairing_id = previous_theme.typography.pairing_id
            pairing_spec = (
                TYPOGRAPHY_PAIRINGS[prev_pairing_id]
                if prev_pairing_id in TYPOGRAPHY_PAIRINGS
                else TYPOGRAPHY_PAIRINGS[direction_spec.default_pairing]
            )
            hero_comp = previous_theme.hero_composition or direction_spec.default_hero
            motion_prof = previous_theme.motion_profile or direction_spec.default_motion
            variants = cls._resolve_section_variants(
                direction_spec=direction_spec,
                profile_res=profile_res,
                corpus=corpus,
                gemini_section_variants=gemini_section_variants,
            )
            return SelectedDesignDecisions(
                direction_spec=direction_spec,
                typography_pairing=pairing_spec,
                hero_composition=hero_comp,
                motion_profile=motion_prof,
                section_variants=variants,
                design_reasoning=f"Preserved owner's previously selected {direction_spec.label} design direction and typography during content regeneration.",
                preserved_from_previous_draft=True,
            )

        # Determine DesignDirection from explicit preference > profile signals > Gemini > fallback
        if preferences and preferences.preferred_design_direction is not None:
            direction = preferences.preferred_design_direction
            reason = f"Applied owner-requested design direction ({DESIGN_DIRECTIONS[direction].label})."
        elif preferences and preferences.preferred_theme_preset is not None:
            direction = PRESET_TO_DIRECTION.get(
                preferences.preferred_theme_preset, DesignDirection.MINIMAL_MODERN
            )
            reason = f"Mapped owner-requested visual preset ({preferences.preferred_theme_preset.value}) to {DESIGN_DIRECTIONS[direction].label}."
        else:
            direction, reason = cls._infer_direction_from_profile(
                profile_res=profile_res,
                corpus=corpus,
                gemini_direction=gemini_direction,
            )
            if gemini_reason and gemini_direction == direction:
                reason = f"{gemini_reason.strip().rstrip('.')}."

        direction_spec = DESIGN_DIRECTIONS[direction]

        hero_comp = (
            preferences.preferred_hero_composition
            if preferences and preferences.preferred_hero_composition is not None
            else cls._select_hero_composition(
                direction_spec=direction_spec,
                profile_res=profile_res,
                corpus=corpus,
                gemini_hero=gemini_hero,
            )
        )

        pairing_spec = (
            TYPOGRAPHY_PAIRINGS[preferences.preferred_typography_pairing]
            if preferences and preferences.preferred_typography_pairing is not None
            else cls._select_typography_pairing(
                direction_spec=direction_spec,
                corpus=corpus,
                gemini_pairing=gemini_pairing,
            )
        )

        motion_prof = (
            preferences.preferred_motion_profile
            if preferences and preferences.preferred_motion_profile is not None
            else cls._select_motion_profile(
                direction_spec=direction_spec,
                category=category,
                corpus=corpus,
                gemini_motion=gemini_motion,
            )
        )

        variants = cls._resolve_section_variants(
            direction_spec=direction_spec,
            profile_res=profile_res,
            corpus=corpus,
            gemini_section_variants=gemini_section_variants,
        )

        return SelectedDesignDecisions(
            direction_spec=direction_spec,
            typography_pairing=pairing_spec,
            hero_composition=hero_comp,
            motion_profile=motion_prof,
            section_variants=variants,
            design_reasoning=reason,
            preserved_from_previous_draft=False,
        )


def resolve_design_summary_from_existing(
    *,
    theme: ThemeConfig,
    pages: list[WebsitePage],
    category: str,
) -> DesignDecisionSummary:
    """Safely synthesize a DesignDecisionSummary for legacy drafts without design_summary metadata."""
    direction = theme.design_direction or PRESET_TO_DIRECTION.get(
        theme.preset, DesignDirection.MINIMAL_MODERN
    )
    dir_spec = DESIGN_DIRECTIONS[direction]
    pairing_id = theme.typography.pairing_id
    if pairing_id and pairing_id in TYPOGRAPHY_PAIRINGS:
        pairing_spec = TYPOGRAPHY_PAIRINGS[pairing_id]
    else:
        matched_pairing = next(
            (
                spec
                for spec in TYPOGRAPHY_PAIRINGS.values()
                if spec.heading_font == theme.typography.heading_font
                and spec.body_font == theme.typography.body_font
            ),
            TYPOGRAPHY_PAIRINGS[dir_spec.default_pairing],
        )
        pairing_spec = matched_pairing

    hero_comp = theme.hero_composition or HeroComposition.CENTERED_STATEMENT
    motion_prof = theme.motion_profile or MotionProfile.RESTRAINED

    section_variants: dict[str, str] = {}
    for page in pages:
        for sec in page.sections:
            if sec.type.value not in section_variants:
                section_variants[sec.type.value] = sec.layout.variant

    return DesignDecisionSummary(
        design_direction=direction,
        design_direction_label=theme.design_direction_label or dir_spec.label,
        hero_composition=hero_comp,
        typography_pairing_id=pairing_spec.pairing_id,
        typography_pairing_label=pairing_spec.label,
        motion_profile=motion_prof,
        respects_reduced_motion=True,
        section_variants=section_variants,
        visual_hierarchy=dir_spec.visual_hierarchy,
        image_treatment=dir_spec.image_treatment,
        design_reasoning=f"Resolved {dir_spec.label} summary for {category} specification.",
        preserved_from_previous_draft=False,
    )
