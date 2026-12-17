import { useMemo } from "react";

import { RendererEditorContext } from "@/components/website/renderer/editorContextInstance";
import { WebsiteFooter } from "@/components/website/layout/WebsiteFooter";
import { WebsiteHeader } from "@/components/website/layout/WebsiteHeader";
import { WebsitePageRenderer } from "@/components/website/renderer/WebsitePageRenderer";
import { ThemeProvider } from "@/components/website/theme/ThemeProvider";

/**
 * Top-level dynamic renderer converting a Phase 5 WebsiteResponse into a live site.
 */
export function WebsiteRenderer({
  website,
  activeSlug = "/",
  onNavigate,
  editorConfig = null,
}) {
  const pages = useMemo(
    () => (Array.isArray(website?.pages) ? website.pages : []),
    [website?.pages]
  );

  const validSlugs = useMemo(
    () => new Set(pages.map((p) => p.slug).filter(Boolean)),
    [pages]
  );

  const activePage = useMemo(() => {
    if (pages.length === 0) return null;
    return pages.find((p) => p.slug === activeSlug) || pages[0];
  }, [pages, activeSlug]);

  const handleSafeNavigate = (targetSlug) => {
    const resolved = validSlugs.has(targetSlug)
      ? targetSlug
      : pages[0]?.slug || "/";
    onNavigate?.(resolved);
  };

  const hasFooterSection = Boolean(
    activePage?.sections?.some(
      (s) => s?.type === "footer" && s?.visibility !== false
    )
  );

  return (
    <RendererEditorContext.Provider value={editorConfig}>
      <ThemeProvider theme={website?.theme}>
        <div className="@container flex min-h-full w-full flex-col overflow-x-hidden">
          <WebsiteHeader
            navigation={website?.navigation}
            websiteName={website?.website_name}
            activeSlug={activePage?.slug || "/"}
            validSlugs={validSlugs}
            onNavigate={handleSafeNavigate}
          />

          <main className="flex-1">
            <WebsitePageRenderer
              page={activePage}
              navigation={website?.navigation}
              onNavigate={handleSafeNavigate}
            />
          </main>

          {!hasFooterSection && (
            <WebsiteFooter
              navigation={website?.navigation}
              validSlugs={validSlugs}
              onNavigate={handleSafeNavigate}
            />
          )}
        </div>
      </ThemeProvider>
    </RendererEditorContext.Provider>
  );
}
