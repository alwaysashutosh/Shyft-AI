"""Pydantic schemas for AI-generated website specifications, design systems, and persistence."""

from datetime import datetime
from enum import Enum
from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class GenerationStatus(str, Enum):
    """Lifecycle status of a generated website draft."""

    DRAFT = "draft"
    GENERATED = "generated"
    FAILED = "failed"


class SectionType(str, Enum):
    """Controlled registry of approved section types for Phase 6 rendering."""

    HERO = "hero"
    ABOUT = "about"
    SERVICES = "services"
    PRODUCTS = "products"
    MENU = "menu"
    FEATURES = "features"
    GALLERY = "gallery"
    TESTIMONIALS = "testimonials"
    TEAM = "team"
    PRICING = "pricing"
    FAQ = "faq"
    OPENING_HOURS = "opening_hours"
    BOOKING = "booking"
    CONTACT = "contact"
    LOCATION = "location"
    CTA = "cta"
    FOOTER = "footer"


class PageType(str, Enum):
    """Controlled website page classifications."""

    HOME = "home"
    ABOUT = "about"
    SERVICES = "services"
    PRODUCTS = "products"
    MENU = "menu"
    COURSES = "courses"
    DOCTORS = "doctors"
    BOOKING = "booking"
    CONTACT = "contact"
    CUSTOM = "custom"


class ThemePreset(str, Enum):
    """Curated legacy-compatible visual style presets."""

    MODERN_MINIMAL = "modern_minimal"
    ELEGANT_PREMIUM = "elegant_premium"
    WARM_WELCOMING = "warm_welcoming"
    PROFESSIONAL_CORPORATE = "professional_corporate"
    BOLD_CONTEMPORARY = "bold_contemporary"
    NATURAL_ORGANIC = "natural_organic"


class DesignDirection(str, Enum):
    """Controlled Track B1 design directions driving structural and visual diversity."""

    MINIMAL_MODERN = "minimal_modern"
    WARM_ARTISAN = "warm_artisan"
    EDITORIAL_LUXURY = "editorial_luxury"
    BOLD_CONTEMPORARY = "bold_contemporary"
    CLINICAL_CALM = "clinical_calm"
    PROFESSIONAL_CORPORATE = "professional_corporate"
    PLAYFUL_COLORFUL = "playful_colorful"
    NATURE_ORGANIC = "nature_organic"


class HeroComposition(str, Enum):
    """Controlled structural hero compositions."""

    SPLIT_EDITORIAL = "split_editorial"
    LAYERED_DEPTH = "layered_depth"
    CENTERED_STATEMENT = "centered_statement"
    ASYMMETRIC_SHOWCASE = "asymmetric_showcase"
    MINIMAL_TYPOGRAPHIC = "minimal_typographic"


class TypographyPairingId(str, Enum):
    """Controlled identifiers from the Shyft Studio typography pairing registry."""

    EDITORIAL_SERIF = "editorial_serif"
    LUXURY_DISPLAY = "luxury_display"
    MODERN_HUMANIST = "modern_humanist"
    CLEAN_AUTHORITY = "clean_authority"
    BOLD_GEOMETRIC = "bold_geometric"
    PLAYFUL_STUDIO = "playful_studio"
    BOTANICAL_LITERARY = "botanical_literary"


class MotionProfile(str, Enum):
    """Controlled optional motion intensity profiles for customer sites."""

    NONE = "none"
    RESTRAINED = "restrained"
    EDITORIAL = "editorial"
    SCROLL_SHOWCASE = "scroll_showcase"


SectionLayoutVariantLiteral = Literal[
    # Legacy compatible defaults
    "centered",
    "split",
    "grid",
    "list",
    "banner",
    "compact",
    # Track B1 hero compositions
    "split_editorial",
    "layered_depth",
    "centered_statement",
    "asymmetric_showcase",
    "minimal_typographic",
    # Track B1 services/offerings/products/menu variants
    "bento",
    "editorial_list",
    "featured_cards",
    # Track B1 about variants
    "editorial_story",
    "timeline_facts",
    # Track B1 features variants
    "icon_grid",
    "alternating_rows",
    "editorial_columns",
    # Track B1 cta variants
    "split_card",
    "minimal_band",
]


class ThemePalette(BaseModel):
    """Validated hex color palette for responsive rendering."""

    primary: str = Field(..., pattern=r"^#[0-9A-Fa-f]{6}$")
    secondary: str = Field(..., pattern=r"^#[0-9A-Fa-f]{6}$")
    accent: str = Field(..., pattern=r"^#[0-9A-Fa-f]{6}$")
    background: str = Field(..., pattern=r"^#[0-9A-Fa-f]{6}$")
    surface: str = Field(..., pattern=r"^#[0-9A-Fa-f]{6}$")
    text_primary: str = Field(..., pattern=r"^#[0-9A-Fa-f]{6}$")
    text_secondary: str = Field(..., pattern=r"^#[0-9A-Fa-f]{6}$")
    text_on_primary: str = Field(..., pattern=r"^#[0-9A-Fa-f]{6}$")
    border: str = Field(..., pattern=r"^#[0-9A-Fa-f]{6}$")


class ThemeFontSizes(BaseModel):
    """Controlled typographic scale."""

    h1: str = "2.75rem"
    h2: str = "2rem"
    h3: str = "1.375rem"
    body: str = "1rem"
    small: str = "0.875rem"


class ThemeTypography(BaseModel):
    """Typography tokens for headings and body copy."""

    heading_font: str
    body_font: str
    scale: Literal["compact", "balanced", "editorial"] = "balanced"
    font_sizes: ThemeFontSizes = Field(default_factory=ThemeFontSizes)
    pairing_id: Optional[TypographyPairingId] = None
    heading_weights: list[int] = Field(default_factory=lambda: [500, 600])
    body_weights: list[int] = Field(default_factory=lambda: [400, 500])
    heading_fallback: str = "ui-sans-serif, system-ui, sans-serif"
    body_fallback: str = "ui-sans-serif, system-ui, sans-serif"


class ResponsiveConfig(BaseModel):
    """Responsive grid and layout breakpoints."""

    mobile_columns: int = Field(default=1, ge=1, le=2)
    tablet_columns: int = Field(default=2, ge=1, le=3)
    desktop_columns: int = Field(default=3, ge=1, le=4)
    header_style: Literal["sticky", "static"] = "sticky"


class ThemeConfig(BaseModel):
    """Complete visual design token configuration."""

    preset: ThemePreset
    preset_label: str
    palette: ThemePalette
    typography: ThemeTypography
    spacing_scale: Literal["compact", "comfortable", "spacious"] = "comfortable"
    border_radius: Literal["none", "sm", "md", "lg", "full"] = "md"
    button_style: Literal["solid", "soft", "outline", "pill"] = "solid"
    card_style: Literal["flat", "bordered", "elevated"] = "bordered"
    layout_width: Literal["narrow", "standard", "wide"] = "standard"
    responsive: ResponsiveConfig = Field(default_factory=ResponsiveConfig)
    # Track B1 optional design diversity fields (safe defaults when absent in legacy docs)
    design_direction: Optional[DesignDirection] = None
    design_direction_label: Optional[str] = None
    hero_composition: Optional[HeroComposition] = None
    motion_profile: Optional[MotionProfile] = None


class NavigationItem(BaseModel):
    """Navigation link pointing to a generated page."""

    label: str = Field(..., min_length=1, max_length=40)
    slug: str = Field(..., min_length=1, max_length=80)
    page_id: str = Field(..., min_length=1, max_length=64)


class NavigationConfig(BaseModel):
    """Header and footer navigation structure."""

    logo_text: str = Field(..., min_length=1, max_length=120)
    logo_asset_url: Optional[str] = None
    items: list[NavigationItem] = Field(default_factory=list)
    cta_label: str = Field(..., min_length=1, max_length=50)
    cta_destination: str = Field(..., min_length=1, max_length=80)
    footer_links: list[NavigationItem] = Field(default_factory=list)
    footer_tagline: Optional[str] = None


class SectionLayoutConfig(BaseModel):
    """Controlled layout tokens for a section."""

    variant: SectionLayoutVariantLiteral = "grid"
    columns: int = Field(default=3, ge=1, le=4)
    alignment: Literal["left", "center"] = "left"
    padding: Literal["compact", "normal", "spacious"] = "normal"


class SectionStyleConfig(BaseModel):
    """Controlled visual surface tokens for a section."""

    surface: Literal["default", "muted", "accent", "primary"] = "default"
    emphasis: Literal["subtle", "standard", "high"] = "standard"
    show_divider: bool = False


class WebsiteSection(BaseModel):
    """Single validated section inside a website page."""

    section_id: str
    type: SectionType
    title: str = Field(..., min_length=1, max_length=140)
    subtitle: Optional[str] = Field(default=None, max_length=260)
    content: dict[str, Any] = Field(default_factory=dict)
    layout: SectionLayoutConfig = Field(default_factory=SectionLayoutConfig)
    style: SectionStyleConfig = Field(default_factory=SectionStyleConfig)
    visibility: bool = True
    ordering: int = Field(..., ge=0)


class WebsitePage(BaseModel):
    """Single page within the website specification."""

    page_id: str
    title: str = Field(..., min_length=1, max_length=80)
    slug: str = Field(..., min_length=1, max_length=80)
    page_type: PageType
    navigation_label: str = Field(..., min_length=1, max_length=40)
    seo_title: str = Field(..., min_length=1, max_length=120)
    seo_description: str = Field(..., min_length=1, max_length=260)
    sections: list[WebsiteSection] = Field(default_factory=list)


class WebsiteGenerationPreferences(BaseModel):
    """Optional owner preferences supplied at generation time."""

    model_config = ConfigDict(str_strip_whitespace=True)

    preferred_theme_preset: Optional[ThemePreset] = None
    preferred_design_direction: Optional[DesignDirection] = None
    preferred_hero_composition: Optional[HeroComposition] = None
    preferred_typography_pairing: Optional[TypographyPairingId] = None
    preferred_motion_profile: Optional[MotionProfile] = None
    include_additional_pages: bool = True
    tone_override: Optional[str] = Field(default=None, max_length=120)


class WebsiteGenerateRequest(BaseModel):
    """POST /api/v1/websites/generate payload."""

    model_config = ConfigDict(str_strip_whitespace=True)

    business_id: str = Field(..., min_length=3, max_length=64)
    preferences: Optional[WebsiteGenerationPreferences] = None


class WebsiteRegenerateRequest(BaseModel):
    """POST /api/v1/websites/{website_id}/regenerate payload."""

    model_config = ConfigDict(str_strip_whitespace=True)

    preferences: Optional[WebsiteGenerationPreferences] = None


class DesignDecisionSummary(BaseModel):
    """Inspectable summary of structural and aesthetic design decisions for a draft."""

    design_direction: DesignDirection
    design_direction_label: str
    hero_composition: HeroComposition
    typography_pairing_id: TypographyPairingId
    typography_pairing_label: str
    motion_profile: MotionProfile
    respects_reduced_motion: bool = True
    section_variants: dict[str, str] = Field(default_factory=dict)
    visual_hierarchy: str
    image_treatment: str
    design_reasoning: str
    preserved_from_previous_draft: bool = False


class WebsiteGenerationMetadata(BaseModel):
    """Traceability metadata for how a website draft version was produced."""

    generation_method: Literal["gemini", "deterministic_fallback"]
    category: str
    theme_preset: ThemePreset
    page_count: int
    section_count: int
    preferences: Optional[WebsiteGenerationPreferences] = None
    save_source: Literal[
        "generated", "regenerated", "manual_save", "auto_save", "restore"
    ] = "generated"
    change_summary: Optional[str] = None
    design_summary: Optional[DesignDecisionSummary] = None


class WebsiteResponse(BaseModel):
    """Complete structured website draft specification returned by API endpoints."""

    website_id: str
    business_id: str
    profile_id: str
    profile_version: int
    profile_version_id: str
    website_name: str
    website_description: str
    generation_status: GenerationStatus
    version: int
    is_latest: bool
    pages: list[WebsitePage]
    theme: ThemeConfig
    navigation: NavigationConfig
    generation_metadata: WebsiteGenerationMetadata
    created_at: datetime
    updated_at: datetime


class WebsiteVersionSummary(BaseModel):
    """Lightweight summary item for listing drafts and versions."""

    version_id: str
    website_id: str
    business_id: str
    profile_version_id: str
    profile_version: int
    website_name: str
    generation_status: GenerationStatus
    version: int
    is_latest: bool
    page_count: int
    section_count: int
    theme_preset: ThemePreset
    save_source: Literal[
        "generated", "regenerated", "manual_save", "auto_save", "restore"
    ] = "generated"
    change_summary: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class WebsiteListResponse(BaseModel):
    """Response for GET /api/v1/websites/business/{business_id}."""

    business_id: str
    latest_website: Optional[WebsiteResponse] = None
    versions: list[WebsiteVersionSummary] = Field(default_factory=list)


class WebsiteUpdateRequest(BaseModel):
    """PATCH /api/v1/websites/{website_id} payload for visual editor saves."""

    model_config = ConfigDict(str_strip_whitespace=True)

    expected_version: int = Field(..., ge=1)
    website_name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    website_description: Optional[str] = Field(default=None, min_length=1, max_length=600)
    pages: list[WebsitePage] = Field(..., min_length=1, max_length=12)
    theme: ThemeConfig
    navigation: NavigationConfig
    change_summary: Optional[str] = Field(default=None, max_length=200)
    save_source: Literal["manual_save", "auto_save"] = "manual_save"


class SectionTypeOption(BaseModel):
    """Approved section registry metadata for the editor's Add Section picker."""

    type: SectionType
    label: str
    description: str


class ThemePresetOption(BaseModel):
    """Curated visual preset option for the theme editor."""

    preset: ThemePreset
    label: str


class WebsiteEditorResponse(BaseModel):
    """GET /api/v1/websites/{website_id}/editor response payload."""

    website: WebsiteResponse
    versions: list[WebsiteVersionSummary] = Field(default_factory=list)
    available_section_types: list[SectionTypeOption] = Field(default_factory=list)
    available_theme_presets: list[ThemePresetOption] = Field(default_factory=list)


class WebsiteVersionsResponse(BaseModel):
    """GET /api/v1/websites/{website_id}/versions response payload."""

    website_id: str
    latest_version: int
    versions: list[WebsiteVersionSummary] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Gemini structured output contracts (kept clean & concrete for response_schema)
# ---------------------------------------------------------------------------


class GeminiPlannedSection(BaseModel):
    """Section plan proposed by Gemini within a page."""

    model_config = ConfigDict(str_strip_whitespace=True)

    type: SectionType
    title: str
    subtitle: Optional[str] = None
    purpose: str
    layout_variant: Optional[str] = None


class GeminiPlannedPage(BaseModel):
    """Page plan proposed by Gemini."""

    model_config = ConfigDict(str_strip_whitespace=True)

    page_type: PageType
    title: str
    slug: str
    navigation_label: str
    sections: list[GeminiPlannedSection] = Field(default_factory=list)


class GeminiFaqItem(BaseModel):
    """Generated FAQ item grounded in verified profile facts."""

    model_config = ConfigDict(str_strip_whitespace=True)

    question: str
    answer: str


class GeminiOfferingCopy(BaseModel):
    """Concise description for an existing verified product or service."""

    model_config = ConfigDict(str_strip_whitespace=True)

    name: str
    short_description: str


class GeminiPageSeo(BaseModel):
    """SEO title and meta description per planned page."""

    model_config = ConfigDict(str_strip_whitespace=True)

    slug: str
    seo_title: str
    seo_description: str


class GeminiWebsiteBundle(BaseModel):
    """Single cohesive structured Gemini response for planning, design diversity, and copy."""

    model_config = ConfigDict(str_strip_whitespace=True)

    design_direction: Optional[DesignDirection] = None
    hero_composition: Optional[HeroComposition] = None
    typography_pairing_id: Optional[TypographyPairingId] = None
    motion_profile: Optional[MotionProfile] = None
    design_reasoning: Optional[str] = None
    recommended_theme_preset: ThemePreset = ThemePreset.MODERN_MINIMAL
    pages: list[GeminiPlannedPage] = Field(default_factory=list)
    hero_heading: str
    hero_description: str
    primary_cta_label: str
    secondary_cta_label: Optional[str] = None
    about_heading: str
    about_story: str
    differentiator_highlights: list[str] = Field(default_factory=list)
    offering_descriptions: list[GeminiOfferingCopy] = Field(default_factory=list)
    faqs: list[GeminiFaqItem] = Field(default_factory=list)
    cta_heading: str
    cta_description: str
    contact_intro: str
    footer_tagline: str
    page_seo: list[GeminiPageSeo] = Field(default_factory=list)

    @field_validator("differentiator_highlights", mode="before")
    @classmethod
    def clean_list(cls, value: Any) -> list[str]:
        if not value:
            return []
        return [str(v).strip() for v in value if str(v).strip()][:6]
