import { useWebsiteTheme } from "@/components/website/theme/useWebsiteTheme";

/**
 * Renders navigation links for desktop or mobile containers, filtering invalid slugs.
 */
export function WebsiteNavigation({
  items = [],
  activeSlug,
  validSlugs,
  onNavigate,
  orientation = "horizontal",
}) {
  const { theme } = useWebsiteTheme();
  const { palette } = theme;

  const safeItems = Array.isArray(items)
    ? items.filter((item) => item?.slug && validSlugs?.has(item.slug))
    : [];

  if (safeItems.length === 0) return null;

  const isVertical = orientation === "vertical";

  return (
    <nav
      aria-label="Website navigation"
      className={isVertical ? "flex flex-col gap-1" : "flex flex-wrap items-center gap-1"}
    >
      {safeItems.map((item) => {
        const isActive = item.slug === activeSlug;
        return (
          <button
            key={`${item.page_id}-${item.slug}`}
            type="button"
            onClick={() => onNavigate?.(item.slug)}
            className={`cursor-pointer px-3 py-1.5 text-sm transition-colors ${
              isVertical ? "w-full text-left" : ""
            }`}
            style={{
              borderRadius: "var(--site-radius)",
              fontWeight: isActive ? 600 : 500,
              backgroundColor: isActive ? palette.secondary : "transparent",
              color: isActive ? palette.primary : palette.text_secondary,
            }}
          >
            {item.label}
          </button>
        );
      })}
    </nav>
  );
}
