"""Controlled visual theme generator mapping profile traits to curated design tokens."""

import re
from typing import Optional

from app.schemas.business_profile import BusinessProfileResponse
from app.schemas.website import (
    ResponsiveConfig,
    ThemeConfig,
    ThemePalette,
    ThemePreset,
    ThemeTypography,
    WebsiteGenerationPreferences,
)
from app.services.design_system import DesignDecisionEngine, SelectedDesignDecisions

HEX_COLOR_REGEX = re.compile(r"^#[0-9A-Fa-f]{6}$")

_PRESET_LABELS: dict[ThemePreset, str] = {
    ThemePreset.MODERN_MINIMAL: "Modern Minimal",
    ThemePreset.ELEGANT_PREMIUM: "Elegant Premium",
    ThemePreset.WARM_WELCOMING: "Warm & Welcoming",
    ThemePreset.PROFESSIONAL_CORPORATE: "Professional Corporate",
    ThemePreset.BOLD_CONTEMPORARY: "Bold Contemporary",
    ThemePreset.NATURAL_ORGANIC: "Natural & Organic",
}


class ThemeGenerator:
    """Selects and builds a coherent responsive theme configuration."""

    @staticmethod
    def select_preset(
        *,
        profile_res: BusinessProfileResponse,
        preferences: Optional[WebsiteGenerationPreferences] = None,
        gemini_recommended: Optional[ThemePreset] = None,
    ) -> ThemePreset:
        """Backward-compatible helper resolving the legacy ThemePreset value."""
        decisions = DesignDecisionEngine.decide(
            profile_res=profile_res,
            preferences=preferences,
        )
        if (
            preferences is None
            and gemini_recommended is not None
            and decisions.direction_spec.mapped_preset != gemini_recommended
            and not decisions.direction_spec.appropriate_categories
        ):
            return gemini_recommended
        return decisions.direction_spec.mapped_preset

    @classmethod
    def generate_theme(
        cls,
        *,
        profile_res: BusinessProfileResponse,
        preferences: Optional[WebsiteGenerationPreferences] = None,
        gemini_recommended: Optional[ThemePreset] = None,
        design_decisions: Optional[SelectedDesignDecisions] = None,
        previous_theme: Optional[ThemeConfig] = None,
    ) -> ThemeConfig:
        """Build a complete ThemeConfig driven by structural DesignDecisionEngine output."""
        decisions = design_decisions or DesignDecisionEngine.decide(
            profile_res=profile_res,
            preferences=preferences,
            previous_theme=previous_theme,
        )
        dir_spec = decisions.direction_spec
        pairing = decisions.typography_pairing

        # When regenerating without explicit design overrides, keep any previous custom palette
        if decisions.preserved_from_previous_draft and previous_theme is not None:
            palette: ThemePalette = previous_theme.palette.model_copy()
        else:
            palette = dir_spec.palette.model_copy()
            preferred_colors = (
                profile_res.profile.brand_identity.preferred_colors.value
                if profile_res.profile.brand_identity.preferred_colors
                else []
            )
            for color in preferred_colors:
                if HEX_COLOR_REGEX.match(color.strip()):
                    palette.primary = color.strip().upper()
                    break

        typography = ThemeTypography(
            heading_font=pairing.heading_font,
            body_font=pairing.body_font,
            scale=pairing.scale,
            font_sizes=pairing.font_sizes.model_copy(),
            pairing_id=pairing.pairing_id,
            heading_weights=list(pairing.heading_weights),
            body_weights=list(pairing.body_weights),
            heading_fallback=pairing.heading_fallback,
            body_fallback=pairing.body_fallback,
        )

        preset = dir_spec.mapped_preset
        if (
            not decisions.preserved_from_previous_draft
            and preferences
            and preferences.preferred_theme_preset is not None
        ):
            preset = preferences.preferred_theme_preset
        elif (
            decisions.preserved_from_previous_draft
            and previous_theme is not None
        ):
            preset = previous_theme.preset

        spacing_scale = (
            previous_theme.spacing_scale
            if decisions.preserved_from_previous_draft and previous_theme is not None
            else dir_spec.spacing_scale
        )
        border_radius = (
            previous_theme.border_radius
            if decisions.preserved_from_previous_draft and previous_theme is not None
            else dir_spec.border_radius
        )
        button_style = (
            previous_theme.button_style
            if decisions.preserved_from_previous_draft and previous_theme is not None
            else dir_spec.button_style
        )
        card_style = (
            previous_theme.card_style
            if decisions.preserved_from_previous_draft and previous_theme is not None
            else dir_spec.card_style
        )
        layout_width = (
            previous_theme.layout_width
            if decisions.preserved_from_previous_draft and previous_theme is not None
            else dir_spec.layout_width
        )

        return ThemeConfig(
            preset=preset,
            preset_label=_PRESET_LABELS.get(preset, dir_spec.label),
            palette=palette,
            typography=typography,
            spacing_scale=spacing_scale,
            border_radius=border_radius,
            button_style=button_style,
            card_style=card_style,
            layout_width=layout_width,
            responsive=ResponsiveConfig(),
            design_direction=dir_spec.direction,
            design_direction_label=dir_spec.label,
            hero_composition=decisions.hero_composition,
            motion_profile=decisions.motion_profile,
        )
