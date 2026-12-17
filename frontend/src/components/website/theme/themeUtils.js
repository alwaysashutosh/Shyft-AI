const HEX_COLOR_RE = /^#[0-9A-Fa-f]{6}$/;
const CSS_SIZE_RE = /^\d+(?:\.\d+)?(rem|px|em)$/;

export const SAFE_DEFAULT_THEME = {
  preset: "modern_minimal",
  preset_label: "Modern Minimal",
  palette: {
    primary: "#1F4D3A",
    secondary: "#F2EEE6",
    accent: "#2C684F",
    background: "#FAF8F4",
    surface: "#FFFFFF",
    text_primary: "#1B1D1A",
    text_secondary: "#5F635B",
    text_on_primary: "#FAF8F4",
    border: "#E4DFD4",
  },
  typography: {
    heading_font: "DM Sans",
    body_font: "Inter",
    scale: "balanced",
    font_sizes: {
      h1: "2.75rem",
      h2: "2rem",
      h3: "1.375rem",
      body: "1rem",
      small: "0.875rem",
    },
  },
  spacing_scale: "comfortable",
  border_radius: "md",
  button_style: "solid",
  card_style: "bordered",
  layout_width: "standard",
  responsive: {
    mobile_columns: 1,
    tablet_columns: 2,
    desktop_columns: 3,
    header_style: "sticky",
  },
};

const FONT_STACKS = {
  "DM Sans": '"DM Sans", ui-sans-serif, system-ui, sans-serif',
  Inter: '"Inter", ui-sans-serif, system-ui, sans-serif',
  Fraunces: '"Fraunces", Georgia, Cambria, serif',
  "Plus Jakarta Sans": '"Plus Jakarta Sans", ui-sans-serif, system-ui, sans-serif',
  Lora: '"Lora", Georgia, Cambria, serif',
  Outfit: '"Outfit", ui-sans-serif, system-ui, sans-serif',
  "Playfair Display": '"Playfair Display", Georgia, serif',
};

const RADIUS_MAP = {
  none: "0px",
  sm: "0.25rem",
  md: "0.5rem",
  lg: "0.875rem",
  full: "1.25rem",
};

const SPACING_MAP = {
  compact: "2.5rem",
  comfortable: "4rem",
  spacious: "5.25rem",
};

const WIDTH_MAP = {
  narrow: "56rem",
  standard: "72rem",
  wide: "82rem",
};

export function sanitizeHexColor(value, fallback) {
  if (typeof value === "string" && HEX_COLOR_RE.test(value.trim())) {
    return value.trim().toUpperCase();
  }
  return fallback;
}

export function sanitizeCssSize(value, fallback) {
  if (typeof value === "string" && CSS_SIZE_RE.test(value.trim())) {
    return value.trim();
  }
  return fallback;
}

export function sanitizeFontStack(fontName, fallback) {
  if (typeof fontName === "string" && FONT_STACKS[fontName.trim()]) {
    return FONT_STACKS[fontName.trim()];
  }
  return FONT_STACKS[fallback] || FONT_STACKS["DM Sans"];
}

/**
 * Sanitize navigation or external URLs, blocking javascript:, data:, etc.
 */
export function sanitizeSiteUrl(url, fallback = null) {
  if (typeof url !== "string") return fallback;
  const trimmed = url.trim();
  if (!trimmed) return fallback;
  if (trimmed.startsWith("/api/v1/assets/")) {
    const apiBase =
      (typeof import.meta !== "undefined" && import.meta.env?.VITE_API_BASE_URL) ||
      "http://localhost:8000/api/v1";
    const origin = apiBase.replace(/\/api\/v1\/?$/, "");
    return `${origin}${trimmed}`;
  }
  if (trimmed.startsWith("/") && !trimmed.startsWith("//")) {
    return trimmed;
  }
  try {
    const parsed = new URL(trimmed);
    if (parsed.protocol === "http:" || parsed.protocol === "https:") {
      return trimmed;
    }
  } catch {
    return fallback;
  }
  return fallback;
}

/**
 * Validate and normalize a Phase 5 ThemeConfig into safe CSS variables & helpers.
 */
export const DIRECTION_CHARACTERISTICS = {
  minimal_modern: {
    label: "Minimal Modern",
    headerLayout: "minimal",
    footerLayout: "clean_row",
    galleryLayout: "uniform",
    contactLayout: "grid",
    badgeStyle: "hairline",
  },
  warm_artisan: {
    label: "Warm Artisan",
    headerLayout: "editorial",
    footerLayout: "warm_columns",
    galleryLayout: "spotlight",
    contactLayout: "story_split",
    badgeStyle: "soft_pill",
  },
  editorial_luxury: {
    label: "Editorial Luxury",
    headerLayout: "editorial",
    footerLayout: "editorial_rule",
    galleryLayout: "spotlight",
    contactLayout: "story_split",
    badgeStyle: "hairline",
  },
  bold_contemporary: {
    label: "Bold Contemporary",
    headerLayout: "contrast_bar",
    footerLayout: "bold_block",
    galleryLayout: "spotlight",
    contactLayout: "grid",
    badgeStyle: "solid_accent",
  },
  clinical_calm: {
    label: "Clinical Calm",
    headerLayout: "structured",
    footerLayout: "structured_columns",
    galleryLayout: "uniform",
    contactLayout: "grid",
    badgeStyle: "soft_pill",
  },
  professional_corporate: {
    label: "Professional Corporate",
    headerLayout: "structured",
    footerLayout: "structured_columns",
    galleryLayout: "uniform",
    contactLayout: "grid",
    badgeStyle: "hairline",
  },
  playful_colorful: {
    label: "Playful & Expressive",
    headerLayout: "contrast_bar",
    footerLayout: "warm_columns",
    galleryLayout: "spotlight",
    contactLayout: "grid",
    badgeStyle: "soft_pill",
  },
  nature_organic: {
    label: "Nature & Organic",
    headerLayout: "minimal",
    footerLayout: "warm_columns",
    galleryLayout: "spotlight",
    contactLayout: "story_split",
    badgeStyle: "soft_pill",
  },
};

export function buildThemeState(rawTheme) {
  const defaults = SAFE_DEFAULT_THEME;
  const rawPalette = rawTheme?.palette || {};
  const rawTypography = rawTheme?.typography || {};
  const rawSizes = rawTypography.font_sizes || {};

  const palette = {
    primary: sanitizeHexColor(rawPalette.primary, defaults.palette.primary),
    secondary: sanitizeHexColor(rawPalette.secondary, defaults.palette.secondary),
    accent: sanitizeHexColor(rawPalette.accent, defaults.palette.accent),
    background: sanitizeHexColor(rawPalette.background, defaults.palette.background),
    surface: sanitizeHexColor(rawPalette.surface, defaults.palette.surface),
    text_primary: sanitizeHexColor(rawPalette.text_primary, defaults.palette.text_primary),
    text_secondary: sanitizeHexColor(rawPalette.text_secondary, defaults.palette.text_secondary),
    text_on_primary: sanitizeHexColor(rawPalette.text_on_primary, defaults.palette.text_on_primary),
    border: sanitizeHexColor(rawPalette.border, defaults.palette.border),
  };

  const spacingScale = SPACING_MAP[rawTheme?.spacing_scale]
    ? rawTheme.spacing_scale
    : defaults.spacing_scale;

  const borderRadius = RADIUS_MAP[rawTheme?.border_radius]
    ? rawTheme.border_radius
    : defaults.border_radius;

  const buttonStyle = ["solid", "soft", "outline", "pill"].includes(rawTheme?.button_style)
    ? rawTheme.button_style
    : defaults.button_style;

  const cardStyle = ["flat", "bordered", "elevated"].includes(rawTheme?.card_style)
    ? rawTheme.card_style
    : defaults.card_style;

  const layoutWidth = WIDTH_MAP[rawTheme?.layout_width]
    ? rawTheme.layout_width
    : defaults.layout_width;

  const radiusValue = RADIUS_MAP[borderRadius];
  const buttonRadiusValue = buttonStyle === "pill" ? "9999px" : radiusValue;

  const headingFontStack = sanitizeFontStack(
    rawTypography.heading_font,
    defaults.typography.heading_font
  );
  const bodyFontStack = sanitizeFontStack(
    rawTypography.body_font,
    defaults.typography.body_font
  );

  const fontSizes = {
    h1: sanitizeCssSize(rawSizes.h1, defaults.typography.font_sizes.h1),
    h2: sanitizeCssSize(rawSizes.h2, defaults.typography.font_sizes.h2),
    h3: sanitizeCssSize(rawSizes.h3, defaults.typography.font_sizes.h3),
    body: sanitizeCssSize(rawSizes.body, defaults.typography.font_sizes.body),
    small: sanitizeCssSize(rawSizes.small, defaults.typography.font_sizes.small),
  };

  const allowedDirections = [
    "minimal_modern",
    "warm_artisan",
    "editorial_luxury",
    "bold_contemporary",
    "clinical_calm",
    "professional_corporate",
    "playful_colorful",
    "nature_organic",
  ];
  const allowedHeroCompositions = [
    "split_editorial",
    "layered_depth",
    "centered_statement",
    "asymmetric_showcase",
    "minimal_typographic",
  ];
  const allowedMotionProfiles = ["none", "restrained", "editorial", "scroll_showcase"];

  const resolvedMotion = allowedMotionProfiles.includes(rawTheme?.motion_profile)
    ? rawTheme.motion_profile
    : "restrained";

  const resolvedDirection = allowedDirections.includes(rawTheme?.design_direction)
    ? rawTheme.design_direction
    : null;
  const directionSpec =
    DIRECTION_CHARACTERISTICS[resolvedDirection] || DIRECTION_CHARACTERISTICS.minimal_modern;

  const theme = {
    preset: rawTheme?.preset || defaults.preset,
    preset_label: rawTheme?.preset_label || defaults.preset_label,
    palette,
    typography: {
      heading_font: FONT_STACKS[rawTypography.heading_font]
        ? rawTypography.heading_font
        : defaults.typography.heading_font,
      body_font: FONT_STACKS[rawTypography.body_font]
        ? rawTypography.body_font
        : defaults.typography.body_font,
      scale: rawTypography.scale || defaults.typography.scale,
      font_sizes: fontSizes,
      ...(rawTypography.pairing_id ? { pairing_id: rawTypography.pairing_id } : {}),
      ...(Array.isArray(rawTypography.heading_weights)
        ? { heading_weights: rawTypography.heading_weights }
        : {}),
      ...(Array.isArray(rawTypography.body_weights)
        ? { body_weights: rawTypography.body_weights }
        : {}),
      ...(typeof rawTypography.heading_fallback === "string"
        ? { heading_fallback: rawTypography.heading_fallback }
        : {}),
      ...(typeof rawTypography.body_fallback === "string"
        ? { body_fallback: rawTypography.body_fallback }
        : {}),
    },
    spacing_scale: spacingScale,
    border_radius: borderRadius,
    button_style: buttonStyle,
    card_style: cardStyle,
    layout_width: layoutWidth,
    design_direction: resolvedDirection,
    design_direction_label:
      typeof rawTheme?.design_direction_label === "string"
        ? rawTheme.design_direction_label
        : directionSpec.label,
    direction_spec: directionSpec,
    hero_composition: allowedHeroCompositions.includes(rawTheme?.hero_composition)
      ? rawTheme.hero_composition
      : null,
    motion_profile: resolvedMotion,
    responsive: {
      mobile_columns: rawTheme?.responsive?.mobile_columns ?? 1,
      tablet_columns: rawTheme?.responsive?.tablet_columns ?? 2,
      desktop_columns: rawTheme?.responsive?.desktop_columns ?? 3,
      header_style:
        rawTheme?.responsive?.header_style === "static" ? "static" : "sticky",
    },
  };

  const cssVars = {
    "--site-primary": palette.primary,
    "--site-secondary": palette.secondary,
    "--site-accent": palette.accent,
    "--site-bg": palette.background,
    "--site-surface": palette.surface,
    "--site-text": palette.text_primary,
    "--site-text-muted": palette.text_secondary,
    "--site-on-primary": palette.text_on_primary,
    "--site-border": palette.border,
    "--site-font-heading": headingFontStack,
    "--site-font-body": bodyFontStack,
    "--site-text-h1": fontSizes.h1,
    "--site-text-h2": fontSizes.h2,
    "--site-text-h3": fontSizes.h3,
    "--site-text-body": fontSizes.body,
    "--site-text-small": fontSizes.small,
    "--site-radius": radiusValue,
    "--site-btn-radius": buttonRadiusValue,
    "--site-section-py": SPACING_MAP[spacingScale],
    "--site-container-max": WIDTH_MAP[layoutWidth],
    fontFamily: bodyFontStack,
    backgroundColor: palette.background,
    color: palette.text_primary,
  };

  const getButtonStyles = (variant = "primary") => {
    if (variant === "secondary") {
      return {
        backgroundColor: palette.surface,
        color: palette.text_primary,
        borderColor: palette.border,
        borderWidth: "1px",
        borderStyle: "solid",
        borderRadius: buttonRadiusValue,
      };
    }
    if (variant === "onPrimary") {
      return {
        backgroundColor: palette.text_on_primary,
        color: palette.primary,
        borderRadius: buttonRadiusValue,
      };
    }
    if (buttonStyle === "outline") {
      return {
        backgroundColor: "transparent",
        color: palette.primary,
        borderColor: palette.primary,
        borderWidth: "1.5px",
        borderStyle: "solid",
        borderRadius: buttonRadiusValue,
      };
    }
    if (buttonStyle === "soft") {
      return {
        backgroundColor: palette.secondary,
        color: palette.primary,
        borderRadius: buttonRadiusValue,
      };
    }
    return {
      backgroundColor: palette.primary,
      color: palette.text_on_primary,
      borderRadius: buttonRadiusValue,
    };
  };

  const getCardStyles = () => {
    const base = {
      backgroundColor: palette.surface,
      borderRadius: radiusValue,
      color: palette.text_primary,
    };
    if (cardStyle === "flat") {
      return {
        ...base,
        backgroundColor: palette.secondary,
      };
    }
    if (cardStyle === "elevated") {
      return {
        ...base,
        border: `1px solid ${palette.border}`,
        boxShadow: "0 8px 24px -10px rgba(0, 0, 0, 0.08)",
      };
    }
    return {
      ...base,
      border: `1px solid ${palette.border}`,
    };
  };

  return {
    theme,
    cssVars,
    getButtonStyles,
    getCardStyles,
  };
}
