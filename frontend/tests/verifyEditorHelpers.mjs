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
  const {
    createDefaultSection,
    duplicateSectionObject,
    createDefaultPage,
    sanitizePlainText,
  } = await vite.ssrLoadModule("/src/utils/editorDefaults.js");
  const { WebsiteRenderer } = await vite.ssrLoadModule(
    "/src/components/website/renderer/WebsiteRenderer.jsx"
  );
  const { SAFE_DEFAULT_THEME } = await vite.ssrLoadModule(
    "/src/components/website/theme/themeUtils.js"
  );

  // 1. Default section creation & deep-clone duplication isolation
  const hero = createDefaultSection("hero", 0);
  const dupHero = duplicateSectionObject(hero, 1);
  assert.notEqual(hero.section_id, dupHero.section_id);
  dupHero.content.headline = "Edited Duplicate Headline";
  assert.notEqual(hero.content.headline, dupHero.content.headline);

  // 2. Page creation guarantees unique slugs
  const pages = [{ page_id: "p1", title: "Home", slug: "/" }, { page_id: "p2", title: "About", slug: "/about" }];
  const newAbout = createDefaultPage(
    { page_type: "about", title: "About", navigation_label: "About", defaultSlug: "/about", defaultSection: "about" },
    pages,
    "Demo"
  );
  assert.equal(newAbout.slug, "/about-2");

  // 3. Plain text sanitization strips HTML/script tags
  assert.equal(sanitizePlainText("Hello <script>alert(1)</script>World"), "Hello alert(1)World");

  // 4. WebsiteRenderer renders cleanly in editorMode with selection outline & inline edit controls
  const html = renderToStaticMarkup(
    React.createElement(WebsiteRenderer, {
      website: {
        website_id: "web_ed_1",
        website_name: "Editor Demo",
        theme: SAFE_DEFAULT_THEME,
        navigation: {
          logo_text: "Editor Demo",
          items: [{ label: "Home", slug: "/", page_id: "p1" }],
          cta_label: "Contact",
          cta_destination: "/",
        },
        pages: [
          {
            page_id: "p1",
            title: "Home",
            slug: "/",
            sections: [hero],
          },
        ],
      },
      activeSlug: "/",
      editorConfig: {
        isEditing: true,
        selectedSectionId: hero.section_id,
        onSelectSection: () => {},
        onUpdateSection: () => {},
      },
    })
  );

  assert.match(html, /data-editor-section-id=/);
  assert.match(html, /ring-2 ring-inset ring-primary/);
  assert.match(html, /Click to edit inline/);

  console.log("ALL PHASE 7 EDITOR HELPER & CANVAS CHECKS PASSED");
} finally {
  await vite.close();
}
