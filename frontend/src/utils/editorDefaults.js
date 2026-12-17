/**
 * Schema-safe section, page, and theme defaults for the Visual Website Editor.
 * Never fabricates business facts (phones, emails, prices, reviews).
 */

export const SECTION_FRIENDLY_LABELS = {
  hero: "Hero Banner",
  about: "About Us",
  services: "Services",
  products: "Products",
  menu: "Menu Highlights",
  features: "Key Differentiators",
  gallery: "Photo Gallery",
  testimonials: "Testimonials",
  team: "Team & Doctors",
  pricing: "Pricing",
  faq: "FAQs",
  opening_hours: "Opening Hours",
  booking: "Booking & Appointments",
  contact: "Contact Details",
  location: "Location",
  cta: "Call to Action",
  footer: "Footer",
};

export const PAGE_TEMPLATE_OPTIONS = [
  { page_type: "about", title: "About", navigation_label: "About", defaultSlug: "/about", defaultSection: "about" },
  { page_type: "services", title: "Services", navigation_label: "Services", defaultSlug: "/services", defaultSection: "services" },
  { page_type: "products", title: "Products", navigation_label: "Products", defaultSlug: "/products", defaultSection: "products" },
  { page_type: "menu", title: "Menu", navigation_label: "Menu", defaultSlug: "/menu", defaultSection: "menu" },
  { page_type: "courses", title: "Courses", navigation_label: "Courses", defaultSlug: "/courses", defaultSection: "services" },
  { page_type: "contact", title: "Contact", navigation_label: "Contact", defaultSlug: "/contact", defaultSection: "contact" },
  { page_type: "custom", title: "New Page", navigation_label: "New Page", defaultSlug: "/new-page", defaultSection: "about" },
];

export const ALLOWED_FONT_OPTIONS = [
  "DM Sans",
  "Fraunces",
  "Inter",
  "Plus Jakarta Sans",
  "Lora",
  "Outfit",
  "Playfair Display",
];

export const THEME_PRESET_PALETTES = {
  modern_minimal: {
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
    heading_font: "DM Sans",
    body_font: "Inter",
    spacing_scale: "comfortable",
    border_radius: "md",
    button_style: "solid",
    card_style: "bordered",
    layout_width: "standard",
  },
  elegant_premium: {
    preset: "elegant_premium",
    preset_label: "Elegant Premium",
    palette: {
      primary: "#5E3A2D",
      secondary: "#F5EFEA",
      accent: "#8C5843",
      background: "#FBF9F6",
      surface: "#FFFFFF",
      text_primary: "#1E1916",
      text_secondary: "#655B54",
      text_on_primary: "#FBF9F6",
      border: "#E7DDD4",
    },
    heading_font: "Fraunces",
    body_font: "DM Sans",
    spacing_scale: "spacious",
    border_radius: "sm",
    button_style: "solid",
    card_style: "elevated",
    layout_width: "standard",
  },
  warm_welcoming: {
    preset: "warm_welcoming",
    preset_label: "Warm & Welcoming",
    palette: {
      primary: "#8C4A2F",
      secondary: "#F7EFE6",
      accent: "#B86B43",
      background: "#FCF9F4",
      surface: "#FFFFFF",
      text_primary: "#231D18",
      text_secondary: "#665C53",
      text_on_primary: "#FCF9F4",
      border: "#EAE0D5",
    },
    heading_font: "Fraunces",
    body_font: "Plus Jakarta Sans",
    spacing_scale: "comfortable",
    border_radius: "lg",
    button_style: "pill",
    card_style: "bordered",
    layout_width: "standard",
  },
  professional_corporate: {
    preset: "professional_corporate",
    preset_label: "Professional Corporate",
    palette: {
      primary: "#1E3A5F",
      secondary: "#EEF2F6",
      accent: "#2B5998",
      background: "#F8FAFC",
      surface: "#FFFFFF",
      text_primary: "#0F172A",
      text_secondary: "#475569",
      text_on_primary: "#FFFFFF",
      border: "#E2E8F0",
    },
    heading_font: "Plus Jakarta Sans",
    body_font: "Inter",
    spacing_scale: "comfortable",
    border_radius: "sm",
    button_style: "solid",
    card_style: "bordered",
    layout_width: "wide",
  },
  bold_contemporary: {
    preset: "bold_contemporary",
    preset_label: "Bold Contemporary",
    palette: {
      primary: "#0F766E",
      secondary: "#EDF7F6",
      accent: "#115E59",
      background: "#FFFFFF",
      surface: "#F8FAFC",
      text_primary: "#111827",
      text_secondary: "#4B5563",
      text_on_primary: "#FFFFFF",
      border: "#E5E7EB",
    },
    heading_font: "Outfit",
    body_font: "Inter",
    spacing_scale: "comfortable",
    border_radius: "md",
    button_style: "solid",
    card_style: "elevated",
    layout_width: "wide",
  },
  natural_organic: {
    preset: "natural_organic",
    preset_label: "Natural & Organic",
    palette: {
      primary: "#2D5A3C",
      secondary: "#EFF3EC",
      accent: "#4F7F5B",
      background: "#F7F8F3",
      surface: "#FFFFFF",
      text_primary: "#1C241C",
      text_secondary: "#586357",
      text_on_primary: "#F7F8F3",
      border: "#DFE5DA",
    },
    heading_font: "Lora",
    body_font: "DM Sans",
    spacing_scale: "spacious",
    border_radius: "lg",
    button_style: "soft",
    card_style: "bordered",
    layout_width: "standard",
  },
};

function uid(prefix) {
  return `${prefix}_${Math.random().toString(36).slice(2, 10)}`;
}

export function sanitizePlainText(input) {
  if (typeof input !== "string") return "";
  return input
    .replace(/<[^>]*>?/gm, "")
    .replace(/javascript:/gi, "")
    .trimStart();
}

/**
 * Create a new schema-valid section with empty/starter defaults (no fabricated facts).
 */
export function createDefaultSection(type, ordering = 0) {
  const title = SECTION_FRIENDLY_LABELS[type] || "New Section";
  const contentByType = {
    hero: {
      headline: "Welcome to our business",
      subheadline: "Add a short introduction for your visitors.",
      primary_cta_label: "Contact Us",
      primary_cta_target: "/contact",
      secondary_cta_label: null,
      secondary_cta_target: null,
      highlights: [],
      image_url: null,
    },
    about: {
      heading: "About Us",
      body: "Share your business story and who you serve.",
      audience_groups: [],
    },
    services: { items: [], categories: [] },
    products: { items: [], categories: [] },
    menu: { items: [], categories: [] },
    features: { items: [] },
    gallery: { images: [] },
    testimonials: { items: [] },
    team: { members: [] },
    pricing: { pricing_approach: "", items: [] },
    faq: { items: [] },
    opening_hours: { hours_text: "" },
    booking: {
      process_summary: "",
      action_label: "Book Now",
      action_target: "/contact",
    },
    contact: {
      intro: "Get in touch with us.",
      inquiry_channels: [],
    },
    location: {
      address: "",
      city: "",
      country: "",
      service_area: "",
    },
    cta: {
      heading: "Ready to get started?",
      description: "Reach out to our team today.",
      button_label: "Contact Us",
      button_target: "/contact",
    },
    footer: {
      business_name: "",
      tagline: "",
    },
  };

  return {
    section_id: uid(`sec_${type}`),
    type,
    title,
    subtitle: null,
    content: contentByType[type] ? structuredClone(contentByType[type]) : {},
    layout: {
      variant: type === "hero" ? "centered" : type === "cta" ? "banner" : "grid",
      columns: type === "hero" || type === "cta" || type === "footer" ? 1 : 3,
      alignment: type === "hero" || type === "cta" ? "center" : "left",
      padding: type === "hero" ? "spacious" : type === "footer" ? "compact" : "normal",
    },
    style: {
      surface: type === "cta" ? "primary" : type === "footer" ? "muted" : "default",
      emphasis: type === "hero" || type === "cta" ? "high" : "standard",
      show_divider: type === "footer",
    },
    visibility: true,
    ordering,
  };
}

/**
 * Deep-clone a section with a brand new unique section_id.
 */
export function duplicateSectionObject(section, ordering) {
  const clone = structuredClone(section);
  clone.section_id = uid(`sec_${section.type}`);
  clone.title = `${section.title} (Copy)`;
  clone.ordering = ordering;
  return clone;
}

/**
 * Create a new page with a unique slug and starter section.
 */
export function createDefaultPage(template, existingPages = [], websiteName = "Business") {
  const existingSlugs = new Set(existingPages.map((p) => p.slug));
  let slug = template.defaultSlug;
  let counter = 2;
  while (existingSlugs.has(slug)) {
    slug = `${template.defaultSlug}-${counter}`;
    counter += 1;
  }

  return {
    page_id: uid(`page_${template.page_type}`),
    title: template.title,
    slug,
    page_type: template.page_type,
    navigation_label: template.navigation_label,
    seo_title: `${websiteName} — ${template.title}`,
    seo_description: `${template.title} page for ${websiteName}.`,
    sections: [createDefaultSection(template.defaultSection, 0)],
  };
}
