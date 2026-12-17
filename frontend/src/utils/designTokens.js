/**
 * Centralized Shyft Studio design system tokens.
 * Defines typography scale, font pairings, surface tokens, elevation shadows,
 * animation timings, and responsive verification breakpoints.
 */
export const STUDIO_DESIGN_TOKENS = {
  colors: {
    canvas: "#F7F4ED",
    surface: "#FFFFFF",
    surfaceMuted: "#EFEAE0",
    ink: "#141715",
    inkSecondary: "#5A6058",
    forest: "#173B2D",
    forestHover: "#112E22",
    sageTint: "#E5EDE8",
    terracotta: "#B85D3B",
    terracottaTint: "#F7EAE4",
    darkSurface: "#121B17",
    border: "#DFD8CA",
  },
  typography: {
    pairings: {
      editorialStudio: {
        heading: '"Fraunces", Georgia, serif',
        body: '"DM Sans", ui-sans-serif, system-ui, sans-serif',
      },
      modernWorkspace: {
        heading: '"Plus Jakarta Sans", ui-sans-serif, system-ui, sans-serif',
        body: '"Inter", ui-sans-serif, system-ui, sans-serif',
      },
      contemporaryDisplay: {
        heading: '"Outfit", ui-sans-serif, system-ui, sans-serif',
        body: '"DM Sans", ui-sans-serif, system-ui, sans-serif',
      },
    },
    scale: {
      display: "clamp(2.6rem, 5vw, 4.35rem)",
      headline: "clamp(2rem, 3.6vw, 3rem)",
      subhead: "clamp(1.125rem, 1.4vw, 1.25rem)",
      body: "1rem",
      caption: "0.75rem",
    },
  },
  spacing: {
    sectionY: "clamp(4.5rem, 7vw, 7rem)",
    sectionTight: "clamp(3rem, 5vw, 4.5rem)",
    containerMax: "78rem",
  },
  radii: {
    sm: "0.5rem",
    md: "0.75rem",
    lg: "1rem",
    frame: "1.375rem",
    pill: "9999px",
  },
  shadows: {
    card: "0 1px 2px rgba(20, 23, 21, 0.04), 0 8px 24px -12px rgba(20, 23, 21, 0.08)",
    frame: "0 20px 50px -18px rgba(18, 27, 23, 0.16), 0 4px 14px -4px rgba(18, 27, 23, 0.06)",
    float: "0 24px 48px -12px rgba(18, 27, 23, 0.22)",
  },
  motion: {
    easeEditorial: "cubic-bezier(0.22, 1, 0.36, 1)",
    gsapEase: "power3.out",
    fastMs: 180,
    revealDurationSec: 0.72,
    staggerSec: 0.08,
  },
  breakpoints: {
    mobile: 390,
    tablet: 768,
    desktop: 1440,
  },
};
