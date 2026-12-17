import { useWebsiteTheme } from "@/components/website/theme/useWebsiteTheme";

/**
 * Dynamic website footer built from generated footer content, navigation links, and design direction.
 */
export function WebsiteFooter({
  footerContent,
  navigation,
  validSlugs,
  onNavigate,
}) {
  const { theme } = useWebsiteTheme();
  const { palette } = theme;

  const businessName =
    footerContent?.business_name || navigation?.logo_text || "Business";
  const tagline = footerContent?.tagline || navigation?.footer_tagline;
  const locationText = [footerContent?.city, footerContent?.country]
    .filter(Boolean)
    .join(", ");
  const phone = footerContent?.phone;
  const email = footerContent?.email;
  const links = (navigation?.footer_links || navigation?.items || []).filter((item) =>
    validSlugs ? validSlugs.has(item.slug) : Boolean(item?.slug)
  );
  const footerLayout = theme.direction_spec?.footerLayout || "clean_row";
  const isBold = footerLayout === "bold_block";

  const surfaceBg = isBold ? palette.primary : palette.secondary;
  const primaryText = isBold ? palette.text_on_primary : palette.text_primary;
  const mutedText = isBold ? palette.text_on_primary : palette.text_secondary;

  return (
    <footer
      data-footer-layout={footerLayout}
      className="border-t py-10"
      style={{
        backgroundColor: surfaceBg,
        borderColor: palette.border,
        color: primaryText,
      }}
    >
      <div
        className={`mx-auto flex w-full flex-col gap-6 px-4 @sm:px-6 @lg:px-8 ${
          footerLayout === "editorial_rule"
            ? "items-center text-center"
            : "@md:flex-row @md:items-start @md:justify-between"
        }`}
        style={{ maxWidth: "var(--site-container-max)" }}
      >
        <div className="space-y-2">
          <p
            className="text-base font-semibold"
            style={{ fontFamily: "var(--site-font-heading)" }}
          >
            {businessName}
          </p>
          {tagline && (
            <p
              className={`max-w-sm text-xs leading-relaxed ${
                footerLayout === "editorial_rule" ? "mx-auto" : ""
              }`}
              style={{ color: mutedText, opacity: isBold ? 0.9 : 1 }}
            >
              {tagline}
            </p>
          )}
          {(locationText || phone || email) && (
            <div
              className={`flex flex-wrap gap-x-4 gap-y-1 pt-1 text-xs ${
                footerLayout === "editorial_rule" ? "justify-center" : ""
              }`}
              style={{ color: mutedText, opacity: isBold ? 0.85 : 1 }}
            >
              {locationText && <span>{locationText}</span>}
              {phone && <span>{phone}</span>}
              {email && <span>{email}</span>}
            </div>
          )}
        </div>

        {links.length > 0 && (
          <nav
            aria-label="Footer navigation"
            className={`flex flex-wrap gap-4 text-xs font-medium ${
              footerLayout === "editorial_rule" ? "justify-center border-t pt-4" : ""
            }`}
            style={{ borderColor: palette.border }}
          >
            {links.map((link) => (
              <button
                key={`${link.page_id}-${link.slug}`}
                type="button"
                onClick={() => onNavigate?.(link.slug)}
                className="cursor-pointer transition-opacity hover:opacity-75"
                style={{ color: mutedText }}
              >
                {link.label}
              </button>
            ))}
          </nav>
        )}
      </div>
    </footer>
  );
}
