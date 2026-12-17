import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  ArrowLeft,
  CheckCircle2,
  Eye,
  FileText,
  Globe,
  Layers,
  Loader2,
  Navigation,
  Paintbrush,
  RefreshCw,
} from "lucide-react";

import { ErrorAlert } from "@/components/common/ErrorAlert";
import { PageContainer } from "@/components/layout/PageContainer";
import { PublishSiteModal } from "@/components/publishing/PublishSiteModal";
import { ThemePreviewCard } from "@/components/website/ThemePreviewCard";
import { WebsiteImagesPanel } from "@/components/website/WebsiteImagesPanel";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { websiteService } from "@/services/websiteService";

const SECTION_LABELS = {
  hero: "Hero Banner",
  about: "About Us",
  services: "Services",
  products: "Products",
  menu: "Menu Highlights",
  features: "Key Differentiators",
  gallery: "Gallery",
  testimonials: "Testimonials",
  team: "Team & Doctors",
  pricing: "Pricing",
  faq: "Frequently Asked Questions",
  opening_hours: "Opening Hours",
  booking: "Booking & Appointments",
  contact: "Contact Details",
  location: "Location",
  cta: "Call to Action",
  footer: "Footer",
};

export function WebsiteDraftSummaryPage() {
  const { websiteId } = useParams();

  const [website, setWebsite] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isRegenerating, setIsRegenerating] = useState(false);
  const [loadError, setLoadError] = useState(null);
  const [actionError, setActionError] = useState(null);
  const [isPublishOpen, setIsPublishOpen] = useState(false);

  const loadWebsite = useCallback(async () => {
    if (!websiteId) return;
    setIsLoading(true);
    setLoadError(null);

    try {
      const fetched = await websiteService.getWebsite(websiteId);
      setWebsite(fetched);
    } catch (err) {
      setLoadError(err?.message || "Unable to load website draft.");
    } finally {
      setIsLoading(false);
    }
  }, [websiteId]);

  useEffect(() => {
    loadWebsite();
  }, [loadWebsite]);

  const handleRegenerate = async () => {
    if (!websiteId || isRegenerating) return;
    setIsRegenerating(true);
    setActionError(null);

    try {
      const regenerated = await websiteService.regenerateWebsite(websiteId);
      setWebsite(regenerated);
    } catch (err) {
      setActionError(err?.message || "Unable to regenerate website draft.");
    } finally {
      setIsRegenerating(false);
    }
  };

  const totalSections = website?.generation_metadata?.section_count ?? 0;
  const designSummary = website?.generation_metadata?.design_summary;
  const formatToken = (value) =>
    value ? String(value).replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase()) : "—";

  return (
    <PageContainer
      title={website?.website_name || "Website Draft Summary"}
      description="Review the generated pages, sections, navigation, and visual theme prepared from your business profile."
      isLoading={isLoading}
      loadingMessage="Loading your website draft..."
      error={loadError}
      onRetry={loadWebsite}
      actions={
        website && (
          <div className="flex flex-wrap items-center gap-2.5">
            <Button asChild variant="outline" size="sm">
              <Link to={`/website-generation/${encodeURIComponent(website.business_id)}`}>
                <ArrowLeft className="h-4 w-4" />
                Generation Settings
              </Link>
            </Button>
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={handleRegenerate}
              disabled={isRegenerating}
            >
              {isRegenerating ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Regenerating...
                </>
              ) : (
                <>
                  <RefreshCw className="h-4 w-4" />
                  Regenerate draft
                </>
              )}
            </Button>
            <Button asChild variant="outline" size="sm">
              <Link to={`/website-preview/${encodeURIComponent(website.website_id)}`}>
                <Eye className="h-4 w-4" />
                Live Preview
              </Link>
            </Button>
            <Button asChild variant="outline" size="sm">
              <Link to={`/website-editor/${encodeURIComponent(website.website_id)}`}>
                <Paintbrush className="h-4 w-4" />
                Edit Website
              </Link>
            </Button>
            <Button type="button" size="sm" onClick={() => setIsPublishOpen(true)}>
              <Globe className="h-4 w-4" />
              Publish
            </Button>
          </div>
        )
      }
    >
      {website && (
        <div className="space-y-6">
          {actionError && <ErrorAlert title="Regeneration failed" message={actionError} />}

          {/* Top summary metrics */}
          <Card className="border-border/90 shadow-2xs">
            <CardContent className="space-y-4 p-5 sm:p-6">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex flex-wrap items-center gap-2">
                  <Badge variant="success" className="gap-1">
                    <CheckCircle2 className="h-3 w-3" />
                    Status: {website.generation_status}
                  </Badge>
                  <Badge variant="outline">Draft v{website.version}</Badge>
                  <Badge variant="secondary">
                    Profile v{website.profile_version}
                  </Badge>
                </div>

                <p className="text-xs text-muted-foreground">
                  Ready for live preview, visual editing, and publishing
                </p>
              </div>

              <p className="text-sm leading-relaxed text-muted-foreground">
                {website.website_description}
              </p>

              <div className="grid gap-3 pt-1 sm:grid-cols-3">
                <div className="rounded-xl border bg-background p-3.5">
                  <p className="text-xs text-muted-foreground">Planned pages</p>
                  <p className="mt-1 text-xl font-semibold text-foreground">
                    {website.pages.length}
                  </p>
                </div>
                <div className="rounded-xl border bg-background p-3.5">
                  <p className="text-xs text-muted-foreground">Total sections</p>
                  <p className="mt-1 text-xl font-semibold text-foreground">
                    {totalSections}
                  </p>
                </div>
                <div className="rounded-xl border bg-background p-3.5">
                  <p className="text-xs text-muted-foreground">Design direction</p>
                  <p className="mt-1 text-base font-semibold text-foreground">
                    {designSummary?.design_direction_label || website.theme.preset_label}
                  </p>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Architectural Design Summary (Track B1 Inspection) */}
          {designSummary && (
            <Card className="border-border/90 shadow-2xs">
              <CardHeader className="border-b bg-secondary/20 pb-4">
                <CardTitle className="flex items-center gap-2 text-base font-semibold">
                  <Layers className="h-4 w-4 text-primary" />
                  Design &amp; Structure Decisions
                </CardTitle>
                <CardDescription className="text-xs">
                  {designSummary.design_reasoning}
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4 pt-5 text-xs">
                <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
                  <div className="rounded-xl border bg-background p-3">
                    <p className="text-muted-foreground">Direction</p>
                    <p className="mt-1 font-semibold text-foreground">
                      {designSummary.design_direction_label}
                    </p>
                  </div>
                  <div className="rounded-xl border bg-background p-3">
                    <p className="text-muted-foreground">Hero Composition</p>
                    <p className="mt-1 font-semibold text-foreground">
                      {formatToken(designSummary.hero_composition)}
                    </p>
                  </div>
                  <div className="rounded-xl border bg-background p-3">
                    <p className="text-muted-foreground">Typography Pairing</p>
                    <p className="mt-1 font-semibold text-foreground">
                      {designSummary.typography_pairing_label}
                    </p>
                  </div>
                  <div className="rounded-xl border bg-background p-3">
                    <p className="text-muted-foreground">Motion Profile</p>
                    <p className="mt-1 font-semibold text-foreground">
                      {formatToken(designSummary.motion_profile)} (reduced-motion safe)
                    </p>
                  </div>
                </div>

                {designSummary.section_variants &&
                  Object.keys(designSummary.section_variants).length > 0 && (
                    <div className="space-y-2">
                      <p className="font-medium text-muted-foreground">
                        Selected Section Layout Variants
                      </p>
                      <div className="flex flex-wrap gap-2">
                        {Object.entries(designSummary.section_variants).map(([sec, variant]) => (
                          <Badge key={sec} variant="outline" className="px-2.5 py-1 font-normal">
                            <span className="font-medium text-foreground">
                              {SECTION_LABELS[sec] || sec}:
                            </span>
                            <span className="ml-1.5 text-muted-foreground">{variant}</span>
                          </Badge>
                        ))}
                      </div>
                    </div>
                  )}
              </CardContent>
            </Card>
          )}

          <WebsiteImagesPanel
            website={website}
            onWebsiteUpdated={(updated) => setWebsite(updated)}
          />

          <ThemePreviewCard
            theme={website.theme}
            websiteName={website.website_name}
            ctaLabel={website.navigation?.cta_label}
          />

          {/* Navigation summary */}
          <Card className="border-border/90 shadow-2xs">
            <CardHeader className="border-b bg-secondary/20 pb-4">
              <CardTitle className="flex items-center gap-2 text-base font-semibold">
                <Navigation className="h-4 w-4 text-primary" />
                Site Navigation
              </CardTitle>
              <CardDescription className="text-xs">
                Primary header links and call-to-action button configured for your site.
              </CardDescription>
            </CardHeader>
            <CardContent className="flex flex-wrap items-center justify-between gap-3 pt-5">
              <div className="flex flex-wrap items-center gap-2">
                {website.navigation.items.map((item) => (
                  <Badge key={item.page_id} variant="outline" className="px-3 py-1">
                    {item.label} <span className="ml-1.5 text-muted-foreground">{item.slug}</span>
                  </Badge>
                ))}
              </div>
              <Badge variant="default">
                Header CTA: {website.navigation.cta_label}
              </Badge>
            </CardContent>
          </Card>

          {/* Planned pages and sections */}
          <div className="space-y-4">
            <h2 className="flex items-center gap-2 font-serif text-xl font-medium text-foreground">
              <Layers className="h-5 w-5 text-primary" />
              Planned Pages &amp; Sections
            </h2>

            <div className="grid gap-4 md:grid-cols-2">
              {website.pages.map((page) => (
                <Card key={page.page_id} className="border-border/90 shadow-2xs">
                  <CardHeader className="border-b bg-secondary/20 pb-3.5">
                    <div className="flex items-center justify-between gap-2">
                      <CardTitle className="flex items-center gap-2 text-base font-semibold">
                        <FileText className="h-4 w-4 text-primary" />
                        {page.title}
                      </CardTitle>
                      <Badge variant="outline" className="font-mono text-xs">
                        {page.slug}
                      </Badge>
                    </div>
                    <CardDescription className="text-xs">
                      {page.seo_title}
                    </CardDescription>
                  </CardHeader>

                  <CardContent className="space-y-2.5 pt-4">
                    <p className="text-xs font-medium text-muted-foreground">
                      {page.sections.length} section{page.sections.length === 1 ? "" : "s"}
                    </p>
                    <ol className="space-y-2">
                      {page.sections.map((section) => (
                        <li
                          key={section.section_id}
                          className="flex items-center justify-between gap-2 rounded-lg border bg-background px-3 py-2 text-xs"
                        >
                          <span className="font-medium text-foreground">{section.title}</span>
                          <Badge variant="secondary" className="shrink-0 font-normal">
                            {SECTION_LABELS[section.type] || section.type}
                          </Badge>
                        </li>
                      ))}
                    </ol>
                  </CardContent>
                </Card>
              ))}
            </div>
          </div>
        </div>
      )}

      <PublishSiteModal
        isOpen={isPublishOpen}
        websiteId={websiteId}
        onClose={() => setIsPublishOpen(false)}
      />
    </PageContainer>
  );
}
