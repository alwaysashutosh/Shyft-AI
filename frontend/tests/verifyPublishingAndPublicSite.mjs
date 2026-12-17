import assert from "node:assert/strict";
import React from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { createServer } from "vite";

async function main() {
  const server = await createServer({
    server: { middlewareMode: true },
    appType: "custom",
  });

  try {
    const pubSvcMod = await server.ssrLoadModule("/src/services/publishingService.js");
    const rendererMod = await server.ssrLoadModule(
      "/src/components/website/renderer/WebsiteRenderer.jsx"
    );

    const { normalizeClientSlug } = pubSvcMod;
    const { WebsiteRenderer } = rendererMod;

    // 1. Slug normalization checks
    assert.equal(normalizeClientSlug("  Sunrise Dental Clinic!! "), "sunrise-dental-clinic");
    assert.equal(normalizeClientSlug("A & B ___ Wellness"), "a-b-wellness");
    assert.equal(normalizeClientSlug("x".repeat(80)).length, 60);

    // 2. Public WebsiteRenderer snapshot check (zero studio editing controls)
    const publishedSnapshot = {
      slug: "sunrise-dental-clinic",
      website_name: "Sunrise Dental Clinic",
      website_description: "Modern dental care in Bengaluru.",
      published_version: 2,
      pages: [
        {
          page_id: "home",
          title: "Home",
          slug: "/",
          page_type: "home",
          navigation_label: "Home",
          seo_title: "Sunrise Dental Clinic — Home",
          seo_description: "Gentle dental care in Bengaluru.",
          sections: [
            {
              section_id: "hero_1",
              type: "hero",
              title: "Hero",
              subtitle: null,
              visibility: true,
              ordering: 0,
              layout: { variant: "centered", columns: 1 },
              style: { surface: "default", emphasis: "high", show_divider: false },
              content: {
                headline: "Healthy Smiles Start Here",
                subheadline: "Gentle dental care for families in Bengaluru.",
                primary_cta_label: "Book Appointment",
                primary_cta_target: "/contact",
              },
            },
          ],
        },
        {
          page_id: "contact",
          title: "Contact",
          slug: "/contact",
          page_type: "contact",
          navigation_label: "Contact",
          seo_title: "Sunrise Dental Clinic — Contact",
          seo_description: "Call or visit us on MG Road.",
          sections: [
            {
              section_id: "contact_1",
              type: "contact",
              title: "Visit Our Clinic",
              subtitle: null,
              visibility: true,
              ordering: 0,
              layout: { variant: "default", columns: 2 },
              style: { surface: "muted", emphasis: "standard", show_divider: false },
              content: {
                intro: "Call to book your visit.",
                phone: "+91 9876543210",
                email: "care@sunrisedental.example",
              },
            },
          ],
        },
      ],
      theme: {
        preset: "modern_minimal",
        preset_label: "Modern Minimal",
        palette: {
          primary: "#2D5A3C",
          secondary: "#EFECE4",
          accent: "#3A6B4A",
          background: "#FBF9F5",
          surface: "#FFFFFF",
          text_primary: "#1F2421",
          text_secondary: "#525B56",
          text_on_primary: "#FFFFFF",
          border: "#E5E0D5",
        },
        typography: {
          heading_font: "Fraunces",
          body_font: "Plus Jakarta Sans",
          scale: "balanced",
        },
        spacing_scale: "comfortable",
        border_radius: "md",
        button_style: "solid",
        card_style: "bordered",
        layout_width: "standard",
      },
      navigation: {
        logo_text: "Sunrise Dental Clinic",
        cta_label: "Book Now",
        cta_destination: "/contact",
        items: [
          { label: "Home", slug: "/" },
          { label: "Contact", slug: "/contact" },
        ],
        footer_links: [{ label: "Contact", slug: "/contact" }],
      },
    };

    const homeHtml = renderToStaticMarkup(
      React.createElement(WebsiteRenderer, {
        website: publishedSnapshot,
        activeSlug: "/",
        onNavigate: () => {},
      })
    );
    assert.ok(homeHtml.includes("Healthy Smiles Start Here"));
    assert.ok(!homeHtml.includes("data-editor-selected"));
    assert.ok(!homeHtml.includes("Edit Website"));

    const contactHtml = renderToStaticMarkup(
      React.createElement(WebsiteRenderer, {
        website: publishedSnapshot,
        activeSlug: "/contact",
        onNavigate: () => {},
      })
    );
    assert.ok(contactHtml.includes("+91 9876543210"));

    console.log("ALL PHASE 8 PUBLISHING & PUBLIC RENDERER CHECKS PASSED");
  } finally {
    await server.close();
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
