import assert from "node:assert/strict";
import path from "node:path";
import { fileURLToPath } from "node:url";
import React from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { createServer } from "vite";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const frontendRoot = path.resolve(__dirname, "..");

const vite = await createServer({
  root: frontendRoot,
  server: { middlewareMode: true },
  appType: "custom",
  logLevel: "silent",
});

try {
  const { buildThemeState, sanitizeHexColor, sanitizeSiteUrl, SAFE_DEFAULT_THEME } =
    await vite.ssrLoadModule("/src/components/website/theme/themeUtils.js");
  const { SECTION_REGISTRY, getSectionComponent } =
    await vite.ssrLoadModule("/src/components/website/renderer/sectionRegistry.js");
  const { WebsiteRenderer } =
    await vite.ssrLoadModule("/src/components/website/renderer/WebsiteRenderer.jsx");
  const { WebsitePageRenderer } =
    await vite.ssrLoadModule("/src/components/website/renderer/WebsitePageRenderer.jsx");

  // 1. Theme sanitization tests (invalid colors, CSS injection, unsafe URLs)
  assert.equal(sanitizeHexColor("red; background:url(x)", "#111111"), "#111111");
  assert.equal(sanitizeHexColor("#2d5a3c", "#111111"), "#2D5A3C");
  assert.equal(sanitizeSiteUrl("javascript:alert(1)", null), null);
  assert.equal(sanitizeSiteUrl("data:text/html,<script>", null), null);
  assert.equal(sanitizeSiteUrl("/menu", null), "/menu");
  assert.equal(sanitizeSiteUrl("https://example.com", null), "https://example.com");

  const brokenThemeState = buildThemeState({
    palette: { primary: "not-a-color", background: "expression(alert(1))" },
    typography: { heading_font: "EvilFont; }", font_sizes: { h1: "999;color:red" } },
    border_radius: "invalid_radius",
  });
  assert.equal(brokenThemeState.theme.palette.primary, SAFE_DEFAULT_THEME.palette.primary);
  assert.equal(brokenThemeState.theme.palette.background, SAFE_DEFAULT_THEME.palette.background);
  assert.equal(
    brokenThemeState.theme.typography.font_sizes.h1,
    SAFE_DEFAULT_THEME.typography.font_sizes.h1
  );
  assert.equal(brokenThemeState.theme.border_radius, SAFE_DEFAULT_THEME.border_radius);

  // 2. Registry contains all 17 approved section types and rejects unknown ones
  const expectedTypes = [
    "hero",
    "about",
    "services",
    "products",
    "menu",
    "features",
    "gallery",
    "testimonials",
    "team",
    "pricing",
    "faq",
    "opening_hours",
    "booking",
    "contact",
    "location",
    "cta",
    "footer",
  ];
  assert.equal(Object.keys(SECTION_REGISTRY).length, 17);
  for (const t of expectedTypes) {
    assert.ok(getSectionComponent(t), `Missing component for ${t}`);
  }
  assert.equal(getSectionComponent("arbitrary_script_component"), null);

  // 3. Render ALL 17 sections + unsupported section + empty gallery/testimonials + missing optional fields
  const comprehensiveSite = {
    website_id: "web_test_all",
    website_name: "Verbena Studio",
    theme: SAFE_DEFAULT_THEME,
    navigation: {
      logo_text: "Verbena Studio",
      logo_asset_url: "javascript:alert(1)", // unsafe URL must fall back to monogram
      items: [
        { label: "Home", slug: "/", page_id: "p_home" },
        { label: "About", slug: "/about", page_id: "p_about" },
      ],
      cta_label: "Book Now",
      cta_destination: "/nonexistent", // unavailable destination falls back safely
      footer_links: [{ label: "Home", slug: "/", page_id: "p_home" }],
      footer_tagline: "Serving Pune",
    },
    pages: [
      {
        page_id: "p_home",
        title: "Home",
        slug: "/",
        sections: [
          {
            section_id: "s1",
            type: "hero",
            title: "Welcome",
            ordering: 0,
            visibility: true,
            content: {
              headline: "Fresh Sourdough & Coffee",
              subheadline: "Baked daily in Pune",
              primary_cta_label: "Explore Menu",
              primary_cta_target: "/about",
              highlights: ["Stone-ground flour"],
            },
          },
          {
            section_id: "s2",
            type: "about",
            title: "About",
            ordering: 1,
            visibility: true,
            content: { heading: "Our Story", body: "Family bakery since day one.", audience_groups: ["Families"], city: "Pune", country: "India" },
          },
          {
            section_id: "s3",
            type: "services",
            title: "Services",
            ordering: 2,
            visibility: true,
            content: { items: [{ name: "Custom Cakes", description: "Made to order", pricing: "₹900" }] },
          },
          {
            section_id: "s4",
            type: "products",
            title: "Products",
            ordering: 3,
            visibility: true,
            content: { items: [{ name: "Sourdough Loaf" }], categories: ["Breads"] },
          },
          {
            section_id: "s5",
            type: "menu",
            title: "Menu",
            ordering: 4,
            visibility: true,
            content: { items: [{ name: "Almond Croissant", category: "Pastries" }] },
          },
          {
            section_id: "s6",
            type: "features",
            title: "Why Us",
            ordering: 5,
            visibility: true,
            content: { items: [{ title: "24-hour fermentation" }] },
          },
          {
            section_id: "s7",
            type: "gallery",
            title: "Gallery",
            ordering: 6,
            visibility: true,
            content: { images: [] }, // empty gallery must render nothing
          },
          {
            section_id: "s8",
            type: "testimonials",
            title: "Reviews",
            ordering: 7,
            visibility: true,
            content: { items: [] }, // empty testimonials must render nothing
          },
          {
            section_id: "s9",
            type: "team",
            title: "Team",
            ordering: 8,
            visibility: true,
            content: { members: [{ name_or_summary: "Chef Asha, Head Baker", role: "Team" }] },
          },
          {
            section_id: "s10",
            type: "pricing",
            title: "Pricing",
            ordering: 9,
            visibility: true,
            content: { pricing_approach: "Transparent per-loaf pricing" },
          },
          {
            section_id: "s11",
            type: "faq",
            title: "FAQ",
            ordering: 10,
            visibility: true,
            content: { items: [{ question: "Do you take cake orders?", answer: "Yes, 24 hours ahead." }] },
          },
          {
            section_id: "s12",
            type: "opening_hours",
            title: "Hours",
            ordering: 11,
            visibility: true,
            content: { hours_text: "8 AM - 9 PM daily" },
          },
          {
            section_id: "s13",
            type: "booking",
            title: "Booking",
            ordering: 12,
            visibility: true,
            content: { process_summary: "Call us to reserve", phone: "+91 98765 43210", action_label: "Reserve" },
          },
          {
            section_id: "s14",
            type: "contact",
            title: "Contact",
            ordering: 13,
            visibility: true,
            content: { intro: "Reach out anytime", phone: "+91 98765 43210", email: "hello@verbena.in", city: "Pune", country: "India" },
          },
          {
            section_id: "s15",
            type: "location",
            title: "Location",
            ordering: 14,
            visibility: true,
            content: { address: "Lane 6", city: "Pune", country: "India" },
          },
          {
            section_id: "s16",
            type: "cta",
            title: "CTA",
            ordering: 15,
            visibility: true,
            style: { surface: "primary" },
            content: { heading: "Visit Us Today", button_label: "Get Directions", button_target: "/about" },
          },
          {
            section_id: "s_unsupported",
            type: "evil_unknown_section",
            title: "Should Not Render",
            ordering: 16,
            visibility: true,
            content: {},
          },
          {
            section_id: "s_hidden",
            type: "cta",
            title: "Hidden Section",
            ordering: 17,
            visibility: false,
            content: { heading: "Hidden CTA" },
          },
          {
            section_id: "s17",
            type: "footer",
            title: "Footer",
            ordering: 18,
            visibility: true,
            content: { business_name: "Verbena Studio", tagline: "Serving Pune", city: "Pune", country: "India" },
          },
        ],
      },
      {
        page_id: "p_about",
        title: "About",
        slug: "/about",
        sections: [
          {
            section_id: "a1",
            type: "about",
            title: "About Verbena",
            ordering: 0,
            visibility: true,
            content: { body: "Second page content rendered dynamically." },
          },
        ],
      },
    ],
  };

  const homeHtml = renderToStaticMarkup(
    React.createElement(WebsiteRenderer, { website: comprehensiveSite, activeSlug: "/" })
  );
  assert.match(homeHtml, /Fresh Sourdough &amp; Coffee/);
  assert.match(homeHtml, /Chef Asha, Head Baker/);
  assert.match(homeHtml, /Transparent per-loaf pricing/);
  assert.match(homeHtml, /8 AM - 9 PM daily/);
  assert.doesNotMatch(homeHtml, /Should Not Render/);
  assert.doesNotMatch(homeHtml, /Hidden CTA/);
  assert.doesNotMatch(homeHtml, /javascript:/);
  assert.doesNotMatch(homeHtml, /data-section-type="gallery"/);
  assert.doesNotMatch(homeHtml, /data-section-type="testimonials"/);

  // 4. Multi-page switching
  const aboutHtml = renderToStaticMarkup(
    React.createElement(WebsiteRenderer, { website: comprehensiveSite, activeSlug: "/about" })
  );
  assert.match(aboutHtml, /Second page content rendered dynamically/);

  // 5. Empty page & missing page handling
  const emptyPageHtml = renderToStaticMarkup(
    React.createElement(WebsitePageRenderer, {
      page: { title: "Empty", slug: "/empty", sections: [] },
    })
  );
  assert.match(emptyPageHtml, /No sections are currently configured/);

  const missingPageHtml = renderToStaticMarkup(
    React.createElement(WebsitePageRenderer, { page: null })
  );
  assert.match(missingPageHtml, /could not be found/);

  // 6. All 7 category themes & sites render cleanly with zero hardcoded business assumptions
  for (const cat of [
    "Restaurant Cafe",
    "Salon Studio",
    "Healthcare Clinic",
    "Retail Shop",
    "Consultancy Firm",
    "Education Academy",
    "Other Trade",
  ]) {
    const html = renderToStaticMarkup(
      React.createElement(WebsiteRenderer, {
        website: {
          website_name: cat,
          theme: SAFE_DEFAULT_THEME,
          navigation: { logo_text: cat, items: [{ label: "Home", slug: "/", page_id: "h" }], cta_label: "Contact", cta_destination: "/" },
          pages: [
            {
              page_id: "h",
              title: "Home",
              slug: "/",
              sections: [
                { section_id: "h1", type: "hero", title: cat, ordering: 0, visibility: true, content: { headline: `${cat} Home` } },
              ],
            },
          ],
        },
      })
    );
    assert.match(html, new RegExp(`${cat} Home`));
  }

  console.log("ALL PHASE 6 RENDERER CHECKS PASSED");
} finally {
  await vite.close();
}
