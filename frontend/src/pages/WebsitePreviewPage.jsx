import { useCallback, useEffect, useState } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import {
  ArrowLeft,
  ExternalLink,
  Globe,
  LayoutDashboard,
  Monitor,
  Paintbrush,
  Smartphone,
  Tablet,
} from "lucide-react";

import { ErrorAlert } from "@/components/common/ErrorAlert";
import { LoadingState } from "@/components/common/LoadingState";
import { PublishSiteModal } from "@/components/publishing/PublishSiteModal";
import { WebsiteRenderer } from "@/components/website/renderer/WebsiteRenderer";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { websiteService } from "@/services/websiteService";
import { cn } from "@/utils/cn";

const VIEWPORT_MODES = [
  { id: "desktop", label: "Desktop", widthClass: "max-w-[1280px] w-full", icon: Monitor, widthHint: "1280px" },
  { id: "tablet", label: "Tablet", widthClass: "max-w-[768px] w-full", icon: Tablet, widthHint: "768px" },
  { id: "mobile", label: "Mobile", widthClass: "max-w-[390px] w-full", icon: Smartphone, widthHint: "390px" },
];

export function WebsitePreviewPage() {
  const { websiteId } = useParams();
  const [searchParams] = useSearchParams();
  const requestedVersion = searchParams.get("version");

  const [website, setWebsite] = useState(null);
  const [activeSlug, setActiveSlug] = useState("/");
  const [viewportMode, setViewportMode] = useState("desktop");
  const [isLoading, setIsLoading] = useState(true);
  const [loadError, setLoadError] = useState(null);
  const [isPublishOpen, setIsPublishOpen] = useState(false);

  const loadWebsite = useCallback(async () => {
    if (!websiteId) return;
    setIsLoading(true);
    setLoadError(null);

    try {
      const fetched = await websiteService.getWebsite(websiteId, requestedVersion);
      setWebsite(fetched);
      const firstSlug = fetched?.pages?.[0]?.slug || "/";
      setActiveSlug(firstSlug);
    } catch (err) {
      setLoadError(err?.message || "Unable to load website preview.");
    } finally {
      setIsLoading(false);
    }
  }, [websiteId, requestedVersion]);

  useEffect(() => {
    loadWebsite();
  }, [loadWebsite]);

  const activeViewport =
    VIEWPORT_MODES.find((m) => m.id === viewportMode) || VIEWPORT_MODES[0];

  const standaloneUrl = `/site-preview/${encodeURIComponent(websiteId || "")}?page=${encodeURIComponent(activeSlug)}`;

  return (
    <div className="flex min-h-screen flex-col bg-[#EDEAE2]">
      {/* Studio Preview Toolbar */}
      <header className="sticky top-0 z-30 border-b bg-background/95 backdrop-blur">
        <div className="mx-auto flex max-w-[1440px] flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
          <div className="flex flex-wrap items-center gap-2.5">
            <Button asChild variant="outline" size="sm">
              <Link to={`/website-draft/${encodeURIComponent(websiteId || "")}`}>
                <ArrowLeft className="h-4 w-4" />
                Draft Summary
              </Link>
            </Button>
            <Button asChild variant="ghost" size="sm">
              <Link to="/dashboard">
                <LayoutDashboard className="h-4 w-4" />
                Dashboard
              </Link>
            </Button>

            {website && (
              <div className="hidden items-center gap-2 pl-2 sm:flex">
                <span className="text-sm font-semibold text-foreground">
                  {website.website_name}
                </span>
                <Badge variant="outline">Draft v{website.version}</Badge>
              </div>
            )}
          </div>

          {/* Viewport Switcher */}
          <div
            role="group"
            aria-label="Preview viewport size"
            className="flex items-center gap-1 rounded-lg border bg-secondary/60 p-1"
          >
            {VIEWPORT_MODES.map((mode) => {
              const Icon = mode.icon;
              const isSelected = viewportMode === mode.id;
              return (
                <button
                  key={mode.id}
                  type="button"
                  onClick={() => setViewportMode(mode.id)}
                  aria-pressed={isSelected}
                  className={cn(
                    "inline-flex cursor-pointer items-center gap-1.5 rounded-md px-2.5 py-1.5 text-xs font-medium transition-colors",
                    isSelected
                      ? "bg-card text-foreground shadow-2xs"
                      : "text-muted-foreground hover:text-foreground"
                  )}
                >
                  <Icon className="h-3.5 w-3.5" />
                  <span className="hidden sm:inline">{mode.label}</span>
                </button>
              );
            })}
          </div>

          <div className="flex items-center gap-2">
            {website && (
              <>
                <Button asChild variant="outline" size="sm">
                  <Link to={`/website-editor/${encodeURIComponent(website.website_id)}`}>
                    <Paintbrush className="h-3.5 w-3.5" />
                    Edit Website
                  </Link>
                </Button>
                <Button asChild variant="outline" size="sm">
                  <a href={standaloneUrl} target="_blank" rel="noopener noreferrer">
                    <ExternalLink className="h-3.5 w-3.5" />
                    Open in new tab
                  </a>
                </Button>
                <Button type="button" size="sm" onClick={() => setIsPublishOpen(true)}>
                  <Globe className="h-3.5 w-3.5" />
                  Publish
                </Button>
              </>
            )}
          </div>
        </div>

        {/* Page switcher bar */}
        {website?.pages?.length > 0 && (
          <div className="border-t bg-secondary/30 px-4 py-2 sm:px-6">
            <div className="mx-auto flex max-w-[1440px] flex-wrap items-center justify-between gap-2">
              <div className="flex flex-wrap items-center gap-1.5">
                <span className="pr-1 text-xs font-medium text-muted-foreground">
                  Pages:
                </span>
                {website.pages.map((page) => {
                  const isCurrent = page.slug === activeSlug;
                  return (
                    <button
                      key={page.page_id}
                      type="button"
                      onClick={() => setActiveSlug(page.slug)}
                      className={cn(
                        "cursor-pointer rounded-md px-2.5 py-1 text-xs font-medium transition-colors",
                        isCurrent
                          ? "bg-primary text-primary-foreground"
                          : "bg-card text-muted-foreground hover:text-foreground"
                      )}
                    >
                      {page.navigation_label || page.title}
                    </button>
                  );
                })}
              </div>

              <span className="text-[11px] font-medium text-muted-foreground">
                Viewport: {activeViewport.label} ({activeViewport.widthHint})
              </span>
            </div>
          </div>
        )}
      </header>

      {/* Browser Viewport Frame */}
      <main className="flex flex-1 flex-col items-center p-4 sm:p-6">
        {isLoading ? (
          <div className="w-full max-w-3xl pt-8">
            <LoadingState message="Loading live website preview..." />
          </div>
        ) : loadError ? (
          <div className="w-full max-w-3xl pt-8">
            <ErrorAlert
              title="Could not load website preview"
              message={loadError}
              onRetry={loadWebsite}
            />
          </div>
        ) : !website || !website.pages || website.pages.length === 0 ? (
          <div className="w-full max-w-2xl rounded-xl border bg-card p-8 text-center text-sm text-muted-foreground">
            This website specification has no pages configured yet.
          </div>
        ) : (
          <div
            data-testid="preview-viewport-frame"
            data-viewport={viewportMode}
            className={cn(
              "flex flex-col overflow-hidden rounded-xl border bg-card shadow-lg transition-all duration-300",
              activeViewport.widthClass
            )}
          >
            {/* Simulated browser chrome */}
            <div className="flex items-center justify-between border-b bg-muted/60 px-4 py-2.5">
              <div className="flex items-center gap-1.5">
                <span className="h-2.5 w-2.5 rounded-full bg-border" />
                <span className="h-2.5 w-2.5 rounded-full bg-border" />
                <span className="h-2.5 w-2.5 rounded-full bg-border" />
              </div>
              <div className="rounded-md border bg-background px-3 py-1 font-mono text-[11px] text-muted-foreground">
                preview.shyft.studio{activeSlug}
              </div>
              <span className="text-[11px] text-muted-foreground">
                {website.theme?.preset_label}
              </span>
            </div>

            {/* Rendered dynamic website */}
            <div className="min-h-[640px] w-full overflow-x-hidden">
              <WebsiteRenderer
                website={website}
                activeSlug={activeSlug}
                onNavigate={setActiveSlug}
              />
            </div>
          </div>
        )}
      </main>

      <PublishSiteModal
        isOpen={isPublishOpen}
        websiteId={websiteId}
        onClose={() => setIsPublishOpen(false)}
      />
    </div>
  );
}
