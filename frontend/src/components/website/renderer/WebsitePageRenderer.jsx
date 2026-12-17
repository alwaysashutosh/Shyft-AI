import { SectionRenderer } from "@/components/website/renderer/SectionRenderer";
import { useWebsiteTheme } from "@/components/website/theme/useWebsiteTheme";

/**
 * Renders a single WebsitePage by sorting visible sections in configured order.
 */
export function WebsitePageRenderer({ page, navigation, onNavigate }) {
  const { theme } = useWebsiteTheme();

  if (!page) {
    return (
      <div
        className="mx-auto max-w-2xl px-4 py-16 text-center text-sm"
        style={{ color: theme.palette.text_secondary }}
      >
        This page could not be found in the website specification.
      </div>
    );
  }

  const orderedSections = [...(Array.isArray(page.sections) ? page.sections : [])]
    .filter((sec) => sec && sec.visibility !== false)
    .sort((a, b) => (a.ordering ?? 0) - (b.ordering ?? 0));

  if (orderedSections.length === 0) {
    return (
      <div
        className="mx-auto max-w-2xl px-4 py-16 text-center text-sm"
        style={{ color: theme.palette.text_secondary }}
      >
        No sections are currently configured for {page.title || "this page"}.
      </div>
    );
  }

  return (
    <div data-page-slug={page.slug}>
      {orderedSections.map((section, idx) => (
        <SectionRenderer
          key={section.section_id || `${section.type}-${idx}`}
          section={section}
          navigation={navigation}
          onNavigate={onNavigate}
        />
      ))}
    </div>
  );
}
