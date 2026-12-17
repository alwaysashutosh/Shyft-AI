import { useState } from "react";
import { Menu, X } from "lucide-react";

import { WebsiteNavigation } from "@/components/website/layout/WebsiteNavigation";
import { sanitizeSiteUrl } from "@/components/website/theme/themeUtils";
import { useWebsiteTheme } from "@/components/website/theme/useWebsiteTheme";

/**
 * Dynamic website header supporting desktop links, mobile drawer, CTA, and safe logo fallback.
 */
export function WebsiteHeader({
  navigation,
  websiteName,
  activeSlug,
  validSlugs,
  onNavigate,
}) {
  const { theme, getButtonStyles } = useWebsiteTheme();
  const { palette, responsive } = theme;
  const [mobileOpen, setMobileOpen] = useState(false);
  const [logoFailed, setLogoFailed] = useState(false);

  const logoText = navigation?.logo_text || websiteName || "Business";
  const safeLogoUrl = sanitizeSiteUrl(navigation?.logo_asset_url, null);
  const navItems = (navigation?.items || []).filter((i) => validSlugs?.has(i.slug));
  const ctaLabel = navigation?.cta_label;
  const ctaDest = validSlugs?.has(navigation?.cta_destination)
    ? navigation.cta_destination
    : "/";
  const headerLayout = theme.direction_spec?.headerLayout || "minimal";
  const isContrastBar = headerLayout === "contrast_bar";
  const isEditorial = headerLayout === "editorial";

  const handleNavClick = (slug) => {
    setMobileOpen(false);
    onNavigate?.(slug);
  };

  return (
    <header
      data-header-layout={headerLayout}
      className={`${responsive.header_style === "sticky" ? "sticky top-0 z-20" : "relative"} border-b`}
      style={{
        backgroundColor: isEditorial ? palette.background : palette.surface,
        borderColor: palette.border,
      }}
    >
      <div
        className={`mx-auto flex w-full items-center justify-between gap-4 px-4 @sm:px-6 @lg:px-8 ${
          isEditorial ? "h-18" : "h-16"
        }`}
        style={{ maxWidth: "var(--site-container-max)" }}
      >
        {/* Brand / Logo */}
        <button
          type="button"
          onClick={() => handleNavClick("/")}
          className="flex min-w-0 cursor-pointer items-center gap-2.5 text-left"
        >
          {safeLogoUrl && !logoFailed ? (
            <img
              src={safeLogoUrl}
              alt={logoText}
              onError={() => setLogoFailed(true)}
              className="h-8 w-8 shrink-0 object-contain"
            />
          ) : (
            <span
              className="flex h-8 w-8 shrink-0 items-center justify-center text-sm font-semibold"
              style={{
                backgroundColor: isContrastBar ? palette.accent : palette.primary,
                color: palette.text_on_primary,
                borderRadius: "var(--site-radius)",
              }}
            >
              {logoText.charAt(0).toUpperCase()}
            </span>
          )}
          <span
            className={`truncate font-semibold tracking-tight ${
              isEditorial ? "text-lg" : "text-base"
            }`}
            style={{
              fontFamily: "var(--site-font-heading)",
              color: palette.text_primary,
            }}
          >
            {logoText}
          </span>
        </button>

        {/* Desktop navigation */}
        <div className="hidden items-center gap-5 @md:flex">
          <WebsiteNavigation
            items={navItems}
            activeSlug={activeSlug}
            validSlugs={validSlugs}
            onNavigate={handleNavClick}
          />
          {ctaLabel && (
            <button
              type="button"
              onClick={() => handleNavClick(ctaDest)}
              className="site-btn-interactive cursor-pointer px-4 py-2 text-xs font-semibold hover:opacity-90"
              style={getButtonStyles("primary")}
            >
              {ctaLabel}
            </button>
          )}
        </div>

        {/* Mobile menu toggle (container-query responsive) */}
        {(navItems.length > 0 || ctaLabel) && (
          <button
            type="button"
            onClick={() => setMobileOpen((prev) => !prev)}
            aria-label={mobileOpen ? "Close site menu" : "Open site menu"}
            className="flex h-9 w-9 cursor-pointer items-center justify-center border @md:hidden"
            style={{
              borderColor: palette.border,
              borderRadius: "var(--site-radius)",
              color: palette.text_primary,
            }}
          >
            {mobileOpen ? <X className="h-4 w-4" /> : <Menu className="h-4 w-4" />}
          </button>
        )}
      </div>

      {/* Mobile navigation drawer */}
      {mobileOpen && (
        <div
          className="border-t px-4 py-4 @md:hidden"
          style={{
            backgroundColor: palette.surface,
            borderColor: palette.border,
          }}
        >
          <div className="space-y-3">
            <WebsiteNavigation
              items={navItems}
              activeSlug={activeSlug}
              validSlugs={validSlugs}
              onNavigate={handleNavClick}
              orientation="vertical"
            />
            {ctaLabel && (
              <button
                type="button"
                onClick={() => handleNavClick(ctaDest)}
                className="w-full cursor-pointer px-4 py-2.5 text-sm font-semibold"
                style={getButtonStyles("primary")}
              >
                {ctaLabel}
              </button>
            )}
          </div>
        </div>
      )}
    </header>
  );
}
