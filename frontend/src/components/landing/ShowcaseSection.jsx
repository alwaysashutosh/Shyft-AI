import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, Monitor, Smartphone } from "lucide-react";

import { WebsiteRenderer } from "@/components/website/renderer/WebsiteRenderer";
import { LANDING_SHOWCASE_SPECS } from "@/data/landingShowcaseSpecs";
import { publishingService } from "@/services/publishingService";
import { websiteService } from "@/services/websiteService";
import { cn } from "@/utils/cn";

/**
 * Beat 5 (Proof): Live interactive showcase using Shyft Studio's real Phase 6 WebsiteRenderer.
 * Automatically stays synchronized with the visitor's trade selection in the Hero/Loom.
 */
export function ShowcaseSection({ selectedTradeId, onSelectTrade }) {
  const [specs, setSpecs] = useState(LANDING_SHOWCASE_SPECS);
  const [localSelectionId, setLocalSelectionId] = useState(null);
  const [activePageSlug, setActivePageSlug] = useState("/");
  const [viewport, setViewport] = useState("desktop");

  // Synchronize whenever user changes trade globally unless manually viewing a workspace item
  const activeId = localSelectionId || selectedTradeId || specs[0].id;

  useEffect(() => {
    setLocalSelectionId(null);
    setActivePageSlug("/");
  }, [selectedTradeId]);

  useEffect(() => {
    let mounted = true;
    async function loadLiveWorkspaceExample() {
      try {
        const dash = await publishingService.getDashboardWebsites(null, false);
        const firstCard = dash?.websites?.[0];
        if (!mounted || !firstCard) return;
        const fullWebsite = await websiteService.getWebsite(firstCard.website_id);
        if (!mounted || !fullWebsite?.pages?.length) return;

        setSpecs((prev) => {
          if (prev.some((p) => p.id === fullWebsite.website_id)) return prev;
          return [
            ...prev,
            {
              id: fullWebsite.website_id,
              styleLabel: fullWebsite.theme?.preset_label || "Workspace Site",
              industryLabel: `${firstCard.business_name} (Live Workspace)`,
              website: fullWebsite,
            },
          ];
        });
      } catch {
        // Offline or unseeded workspace falls back silently to bundled trade specs
      }
    }
    loadLiveWorkspaceExample();
    return () => {
      mounted = false;
    };
  }, []);

  const activeSpec = specs.find((s) => s.id === activeId) || specs[0];

  const handleSelectSpec = (id) => {
    const isCoreTrade = LANDING_SHOWCASE_SPECS.some((s) => s.id === id);
    if (isCoreTrade) {
      setLocalSelectionId(null);
      onSelectTrade?.(id);
    } else {
      setLocalSelectionId(id);
    }
    const nextSpec = specs.find((s) => s.id === id);
    setActivePageSlug(nextSpec?.website?.pages?.[0]?.slug || "/");
  };

  return (
    <section
      id="showcase"
      data-sc-act="flow"
      className="sc-section border-t border-white/10 bg-[#0E1512] text-[#F5F1E8]"
      aria-label="Interactive live website showcase"
    >
      <div className="sc-wrap">
        <div
          className="flex flex-col justify-between gap-6 lg:flex-row lg:items-end"
          data-sc-in
          data-sc-stagger="60"
        >
          <div className="max-w-2xl space-y-3">
            <p className="sc-label" style={{ color: "#D97A4B" }}>
              Live Showcase
            </p>
            <h2 className="sc-display sc-display--lg text-[#F5F1E8]">
              Real generated websites, shaped per trade.
            </h2>
            <p className="sc-body">
              Switch between industries below, click internal pages inside the live preview,
              and compare desktop against phone layouts rendered by Shyft Studio.
            </p>
          </div>

          <div
            role="group"
            aria-label="Showcase preview device"
            className="inline-flex items-center gap-1 self-start rounded-full border border-white/15 bg-white/5 p-1 lg:self-auto"
          >
            <button
              type="button"
              onClick={() => setViewport("desktop")}
              className={cn(
                "inline-flex cursor-pointer items-center gap-1.5 rounded-full px-3.5 py-1.5 text-xs font-medium transition-colors",
                viewport === "desktop"
                  ? "bg-[#F5F1E8] text-[#101512]"
                  : "text-[#B2BEB6] hover:text-[#F5F1E8]"
              )}
            >
              <Monitor className="h-3.5 w-3.5" aria-hidden="true" />
              Desktop
            </button>
            <button
              type="button"
              onClick={() => setViewport("mobile")}
              className={cn(
                "inline-flex cursor-pointer items-center gap-1.5 rounded-full px-3.5 py-1.5 text-xs font-medium transition-colors",
                viewport === "mobile"
                  ? "bg-[#F5F1E8] text-[#101512]"
                  : "text-[#B2BEB6] hover:text-[#F5F1E8]"
              )}
            >
              <Smartphone className="h-3.5 w-3.5" aria-hidden="true" />
              Mobile
            </button>
          </div>
        </div>

        {/* Trade Tabs */}
        <div className="mt-8 flex flex-wrap gap-2.5" data-sc-in>
          {specs.map((spec) => {
            const active = spec.id === activeSpec.id;
            return (
              <button
                key={spec.id}
                type="button"
                onClick={() => handleSelectSpec(spec.id)}
                className={cn(
                  "cursor-pointer rounded-2xl border px-4 py-3 text-left transition-colors duration-200",
                  active
                    ? "border-[#D97A4B]/80 bg-[#1B2721]"
                    : "border-white/12 bg-[#141D19] hover:border-white/25"
                )}
              >
                <p className="font-mono text-[11px] uppercase tracking-wider text-[#D97A4B]">
                  {spec.styleLabel}
                </p>
                <p className="mt-0.5 text-sm font-semibold text-[#F5F1E8]">
                  {spec.website.website_name}
                </p>
                <p className="mt-0.5 text-xs text-[#B2BEB6]">{spec.industryLabel}</p>
              </button>
            );
          })}
        </div>

        {/* Rendered Website Frame */}
        <div className="mt-8 flex justify-center">
          <div
            className={cn(
              "overflow-hidden rounded-[20px] border border-white/15 bg-card text-foreground shadow-[0_32px_80px_-24px_rgba(0,0,0,0.65)] transition-[max-width] duration-300",
              viewport === "mobile" ? "w-full max-w-[390px]" : "w-full"
            )}
          >
            <div className="flex flex-wrap items-center justify-between gap-2 border-b bg-muted/60 px-4 py-2.5 text-xs text-muted-foreground">
              <div className="flex items-center gap-1.5" aria-hidden="true">
                <span className="h-2.5 w-2.5 rounded-full bg-black/15" />
                <span className="h-2.5 w-2.5 rounded-full bg-black/15" />
                <span className="h-2.5 w-2.5 rounded-full bg-black/15" />
              </div>

              <span className="font-mono text-[11px]">
                /site/{activeSpec.id}
                {activePageSlug !== "/" ? `?page=${activePageSlug}` : ""}
              </span>

              <Link
                to="/onboarding"
                className="inline-flex items-center gap-1 rounded-full border border-border bg-card px-3 py-1 text-[11px] font-semibold text-foreground transition-colors hover:bg-secondary"
              >
                Create my website
                <ArrowRight className="h-3 w-3" aria-hidden="true" />
              </Link>
            </div>

            <div className="h-[520px] overflow-x-hidden overflow-y-auto">
              <WebsiteRenderer
                website={activeSpec.website}
                activeSlug={activePageSlug}
                onNavigate={setActivePageSlug}
              />
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
