import assert from "node:assert/strict";
import test from "node:test";

import {
  buildThemeState,
  DIRECTION_CHARACTERISTICS,
  sanitizeCssSize,
  sanitizeFontStack,
  sanitizeHexColor,
  sanitizeSiteUrl,
} from "../src/components/website/theme/themeUtils.js";

test("all 8 design directions produce distinct structural direction specs", () => {
  const directions = [
    "minimal_modern",
    "warm_artisan",
    "editorial_luxury",
    "bold_contemporary",
    "clinical_calm",
    "professional_corporate",
    "playful_colorful",
    "nature_organic",
  ];

  const headerLayouts = new Set();
  const footerLayouts = new Set();

  for (const direction of directions) {
    const state = buildThemeState({
      design_direction: direction,
      hero_composition: "layered_depth",
      motion_profile: "editorial",
      typography: { heading_font: "Fraunces", body_font: "Inter" },
    });
    assert.equal(state.theme.design_direction, direction);
    assert.equal(state.theme.hero_composition, "layered_depth");
    assert.equal(state.theme.motion_profile, "editorial");
    assert.ok(DIRECTION_CHARACTERISTICS[direction]);
    assert.equal(state.theme.direction_spec.label, DIRECTION_CHARACTERISTICS[direction].label);
    headerLayouts.add(state.theme.direction_spec.headerLayout);
    footerLayouts.add(state.theme.direction_spec.footerLayout);
  }

  assert.ok(headerLayouts.size >= 4);
  assert.ok(footerLayouts.size >= 4);
});

test("sanitize tokens fall back safely on untrusted inputs and preserve asset paths", () => {
  assert.equal(sanitizeHexColor("#1f4d3a", "#000000"), "#1F4D3A");
  assert.equal(sanitizeHexColor("javascript:alert(1)", "#000000"), "#000000");
  assert.equal(sanitizeCssSize("2.5rem", "1rem"), "2.5rem");
  assert.equal(sanitizeCssSize("expression(evil())", "1rem"), "1rem");
  assert.match(sanitizeFontStack("Playfair Display", "DM Sans"), /Playfair Display/);
  assert.match(sanitizeFontStack("ArbitraryEvilFont", "DM Sans"), /DM Sans/);
  assert.equal(sanitizeSiteUrl("javascript:alert(1)", null), null);
  assert.equal(sanitizeSiteUrl("//evil.com/x", null), null);
  assert.equal(
    sanitizeSiteUrl("/api/v1/assets/ast_123", null),
    "http://localhost:8000/api/v1/assets/ast_123"
  );

  const fallbackState = buildThemeState({
    design_direction: "unknown_dir",
    motion_profile: "wild_spin",
  });
  assert.equal(fallbackState.theme.design_direction, null);
  assert.equal(fallbackState.theme.motion_profile, "restrained");
});
