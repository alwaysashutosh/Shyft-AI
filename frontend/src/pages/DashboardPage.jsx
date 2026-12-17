import { useCallback, useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import {
  Archive,
  Check,
  Copy,
  ExternalLink,
  Eye,
  FileEdit,
  Globe,
  Layers,
  Paintbrush,
  Plus,
  PowerOff,
  RefreshCw,
  Settings2,
  Sparkles,
} from "lucide-react";

import { ErrorAlert } from "@/components/common/ErrorAlert";
import { PageContainer } from "@/components/layout/PageContainer";
import { ManageWebsiteModal } from "@/components/publishing/ManageWebsiteModal";
import { PublishSiteModal } from "@/components/publishing/PublishSiteModal";
import { sanitizeSiteUrl } from "@/components/website/theme/themeUtils";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { useAppContext } from "@/hooks/useAppContext";
import {
  buildPublicSiteUrl,
  publishingService,
} from "@/services/publishingService";
import { cn } from "@/utils/cn";

const STATUS_BADGE_MAP = {
  published: { label: "Published", variant: "success" },
  draft: { label: "Draft", variant: "warning" },
  unpublished: { label: "Unpublished", variant: "secondary" },
  archived: { label: "Archived", variant: "secondary" },
};

const CATEGORY_LABELS = {
  restaurant_cafe: "Restaurant / Cafe",
  salon_beauty: "Salon / Beauty",
  healthcare_clinic: "Healthcare / Clinic",
  retail_shop: "Retail / Shop",
  consultancy_agency: "Consultancy / Agency",
  education_coaching: "Education / Coaching",
  other: "Other",
};

function formatDate(ts) {
  if (!ts) return "—";
  try {
    return new Date(ts).toLocaleDateString(undefined, {
      month: "short",
      day: "numeric",
      year: "numeric",
    });
  } catch {
    return String(ts);
  }
}

export function DashboardPage() {
  const { currentBusinessId } = useAppContext();
  const [searchParams, setSearchParams] = useSearchParams();
  const initialBusinessFilter = searchParams.get("business_id") || currentBusinessId || "";

  const [selectedBusinessId, setSelectedBusinessId] = useState(initialBusinessFilter);
  const [includeArchived, setIncludeArchived] = useState(false);

  const [dashboardData, setDashboardData] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [loadError, setLoadError] = useState(null);
  const [actionError, setActionError] = useState(null);

  const [copiedId, setCopiedId] = useState(null);
  const [brokenThumbs, setBrokenThumbs] = useState({});
  const [confirmUnpublishId, setConfirmUnpublishId] = useState(null);
  const [unpublishingId, setUnpublishingId] = useState(null);

  const [publishWebsiteId, setPublishWebsiteId] = useState(null);
  const [manageWebsiteId, setManageWebsiteId] = useState(null);

  const loadDashboard = useCallback(async () => {
    setIsLoading(true);
    setLoadError(null);
    try {
      const data = selectedBusinessId
        ? await publishingService.getBusinessWebsites(selectedBusinessId)
        : await publishingService.getDashboardWebsites(null, true);
      setDashboardData(data);
    } catch (err) {
      setLoadError(err?.message || "Unable to load your dashboard right now.");
    } finally {
      setIsLoading(false);
    }
  }, [selectedBusinessId]);

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  const handleBusinessFilterChange = (nextBizId) => {
    setSelectedBusinessId(nextBizId);
    if (nextBizId) {
      setSearchParams({ business_id: nextBizId });
    } else {
      setSearchParams({});
    }
  };

  const handleCopyPublicUrl = async (websiteId, slug) => {
    const fullUrl = buildPublicSiteUrl(slug);
    if (!fullUrl || typeof navigator === "undefined" || !navigator.clipboard) return;
    try {
      await navigator.clipboard.writeText(fullUrl);
      setCopiedId(websiteId);
      window.setTimeout(() => setCopiedId(null), 2000);
    } catch {
      // Clipboard blocked
    }
  };

  const handleConfirmUnpublish = async (card) => {
    setUnpublishingId(card.website_id);
    setActionError(null);
    try {
      await publishingService.unpublishWebsite(card.website_id, card.business_id);
      setConfirmUnpublishId(null);
      await loadDashboard();
    } catch (err) {
      setActionError(err?.message || "Unable to unpublish website.");
    } finally {
      setUnpublishingId(null);
    }
  };

  const overview = dashboardData?.overview || {
    total_websites: 0,
    published_websites: 0,
    draft_websites: 0,
    unpublished_websites: 0,
    archived_websites: 0,
  };
  const allWebsites = dashboardData?.websites || [];
  const visibleWebsites = includeArchived
    ? allWebsites
    : allWebsites.filter((w) => w.publication_status !== "archived");

  const isSingleCard = visibleWebsites.length === 1;

  return (
    <>
    <PageContainer
      title="Business Dashboard"
      description="Manage your generated websites, open the visual editor, and publish updates."
      isLoading={isLoading}
      loadingMessage="Loading your websites and publishing status..."
      error={loadError}
      onRetry={loadDashboard}
      actions={
        <div className="flex flex-wrap items-center gap-2.5">
          {dashboardData?.businesses?.length > 0 && (
            <select
              aria-label="Filter by business"
              value={selectedBusinessId}
              onChange={(e) => handleBusinessFilterChange(e.target.value)}
              className="h-9 rounded-full border border-input bg-card px-3.5 text-xs font-medium text-foreground shadow-2xs focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
            >
              <option value="">All Businesses</option>
              {dashboardData.businesses.map((biz) => (
                <option key={biz.business_id} value={biz.business_id}>
                  {biz.business_name}
                </option>
              ))}
            </select>
          )}
          <Button asChild size="sm" className="rounded-full px-4">
            <Link to="/onboarding">
              <Plus className="h-4 w-4" />
              Create Website
            </Link>
          </Button>
        </div>
      }
    >
      {dashboardData && (
        <div className="space-y-6">
          {actionError && <ErrorAlert title="Action failed" message={actionError} />}

          {/* Unified Overview Bar */}
          <section aria-label="Website overview metrics">
            <div className="studio-card-shadow grid grid-cols-2 divide-y rounded-2xl border bg-card sm:grid-cols-4 sm:divide-x sm:divide-y-0">
              <div className="flex items-center justify-between p-4 sm:px-5">
                <div>
                  <p className="text-[11px] font-semibold uppercase tracking-wider text-muted-foreground">
                    Total Sites
                  </p>
                  <p className="mt-1 font-serif text-2xl font-medium text-foreground">
                    {overview.total_websites}
                  </p>
                </div>
                <Layers className="h-4 w-4 text-muted-foreground" />
              </div>

              <div className="flex items-center justify-between p-4 sm:px-5">
                <div>
                  <p className="text-[11px] font-semibold uppercase tracking-wider text-muted-foreground">
                    Published
                  </p>
                  <p className="mt-1 font-serif text-2xl font-medium text-primary">
                    {overview.published_websites}
                  </p>
                </div>
                <Globe className="h-4 w-4 text-primary" />
              </div>

              <div className="flex items-center justify-between p-4 sm:px-5">
                <div>
                  <p className="text-[11px] font-semibold uppercase tracking-wider text-muted-foreground">
                    Drafts
                  </p>
                  <p className="mt-1 font-serif text-2xl font-medium text-foreground">
                    {overview.draft_websites}
                  </p>
                </div>
                <FileEdit className="h-4 w-4 text-muted-foreground" />
              </div>

              <div className="flex items-center justify-between p-4 sm:px-5">
                <div>
                  <p className="text-[11px] font-semibold uppercase tracking-wider text-muted-foreground">
                    Unpublished
                  </p>
                  <p className="mt-1 font-serif text-2xl font-medium text-foreground">
                    {overview.unpublished_websites}
                  </p>
                </div>
                <PowerOff className="h-4 w-4 text-muted-foreground" />
              </div>
            </div>
          </section>

          {overview.archived_websites > 0 && (
            <div className="flex items-center justify-end">
              <Button
                type="button"
                variant="ghost"
                size="sm"
                onClick={() => setIncludeArchived((prev) => !prev)}
                className="text-xs text-muted-foreground"
              >
                <Archive className="h-3.5 w-3.5" />
                {includeArchived
                  ? "Hide archived websites"
                  : `Show archived (${overview.archived_websites})`}
              </Button>
            </div>
          )}

          {/* Empty State */}
          {visibleWebsites.length === 0 ? (
            <Card className="border-dashed border-border bg-card/80">
              <CardContent className="flex flex-col items-center justify-center px-6 py-16 text-center">
                <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-primary/10 text-primary">
                  <Sparkles className="h-6 w-6" />
                </div>
                <h2 className="mt-4 font-serif text-xl font-medium text-foreground">
                  {selectedBusinessId
                    ? "No websites created for this business yet"
                    : "Your website studio is ready"}
                </h2>
                <p className="mt-2 max-w-md text-sm text-muted-foreground">
                  Answer a few conversational questions about your business and Shyft Studio will
                  craft a tailored, editable website you can publish in one click.
                </p>
                <div className="mt-6 flex flex-wrap justify-center gap-3">
                  <Button asChild className="rounded-full px-6">
                    <Link to="/onboarding">
                      <Plus className="h-4 w-4" />
                      Create your first website
                    </Link>
                  </Button>
                  {selectedBusinessId && (
                    <Button
                      type="button"
                      variant="outline"
                      className="rounded-full"
                      onClick={() => handleBusinessFilterChange("")}
                    >
                      Show all businesses
                    </Button>
                  )}
                </div>
              </CardContent>
            </Card>
          ) : (
            <div
              className={cn(
                "grid gap-5",
                isSingleCard ? "grid-cols-1" : "md:grid-cols-2"
              )}
            >
              {visibleWebsites.map((card) => {
                const statusMeta =
                  STATUS_BADGE_MAP[card.publication_status] || STATUS_BADGE_MAP.draft;
                const safeThumb =
                  card.thumbnail_url && !brokenThumbs[card.website_id]
                    ? sanitizeSiteUrl(card.thumbnail_url)
                    : null;
                const isLive = card.publication_status === "published" && Boolean(card.public_path);

                return (
                  <Card
                    key={card.website_id}
                    className={cn(
                      "studio-card-shadow overflow-hidden rounded-2xl border-border/90 transition-shadow hover:shadow-md",
                      isSingleCard ? "grid lg:grid-cols-12" : "flex flex-col"
                    )}
                  >
                    {/* Crisp Miniature Browser Frame Preview (zero overlapping badges) */}
                    <div
                      className={cn(
                        "flex flex-col border-b p-4",
                        isSingleCard
                          ? "lg:col-span-5 lg:border-r lg:border-b-0"
                          : "h-48"
                      )}
                      style={{
                        backgroundColor: card.theme_palette?.background || "#FBF9F5",
                        borderColor: card.theme_palette?.border || "#E5E0D5",
                      }}
                    >
                      <div
                        className="flex flex-1 flex-col overflow-hidden rounded-xl border"
                        style={{
                          backgroundColor: card.theme_palette?.surface || "#FFFFFF",
                          borderColor: card.theme_palette?.border || "#E5E0D5",
                        }}
                      >
                        {/* Mini browser top bar */}
                        <div
                          className="flex items-center justify-between border-b px-3 py-2 text-[10px]"
                          style={{ borderColor: card.theme_palette?.border || "#E5E0D5" }}
                        >
                          <div className="flex items-center gap-1">
                            <span className="h-1.5 w-1.5 rounded-full bg-black/20" />
                            <span className="h-1.5 w-1.5 rounded-full bg-black/20" />
                            <span className="h-1.5 w-1.5 rounded-full bg-black/20" />
                          </div>
                          <span
                            className="truncate font-mono"
                            style={{ color: card.theme_palette?.text_secondary || "#5F635B" }}
                          >
                            {isLive ? card.public_path : `/site/${card.suggested_slug}`}
                          </span>
                        </div>

                        {safeThumb ? (
                          <div className="relative flex-1 overflow-hidden">
                            <img
                              src={safeThumb}
                              alt={`${card.website_name} preview`}
                              className="h-full w-full object-cover object-center"
                              onError={() =>
                                setBrokenThumbs((prev) => ({
                                  ...prev,
                                  [card.website_id]: true,
                                }))
                              }
                            />
                          </div>
                        ) : (
                          <div className="flex flex-1 flex-col justify-between p-4">
                            <div className="space-y-1.5">
                              <p
                                className="text-[10px] font-semibold uppercase tracking-wider"
                                style={{ color: card.theme_palette?.accent || "#2C684F" }}
                              >
                                {CATEGORY_LABELS[card.business_category] || card.business_category}
                              </p>
                              <p
                                className="line-clamp-1 font-serif text-base font-medium"
                                style={{ color: card.theme_palette?.text_primary || "#1F2421" }}
                              >
                                {card.website_name}
                              </p>
                              <p
                                className="line-clamp-2 text-xs leading-relaxed"
                                style={{ color: card.theme_palette?.text_secondary || "#525B56" }}
                              >
                                {card.website_description}
                              </p>
                            </div>

                            <div className="flex items-center justify-between pt-3">
                              <span
                                className="inline-flex rounded-full px-2.5 py-0.5 text-[10px] font-semibold"
                                style={{
                                  backgroundColor: card.theme_palette?.primary || "#173B2D",
                                  color: card.theme_palette?.text_on_primary || "#FFFFFF",
                                }}
                              >
                                {card.page_count} {card.page_count === 1 ? "page" : "pages"}
                              </span>
                              <span
                                className="text-[10px] font-medium"
                                style={{ color: card.theme_palette?.text_secondary || "#525B56" }}
                              >
                                {card.section_count} sections
                              </span>
                            </div>
                          </div>
                        )}
                      </div>
                    </div>

                    {/* Metadata & Actions */}
                    <CardContent
                      className={cn(
                        "flex flex-1 flex-col justify-between gap-4 p-5 sm:p-6",
                        isSingleCard && "lg:col-span-7"
                      )}
                    >
                      <div className="space-y-3">
                        <div className="flex flex-wrap items-start justify-between gap-2">
                          <div>
                            <h2 className="font-serif text-lg font-medium text-foreground sm:text-xl">
                              {card.website_name}
                            </h2>
                            <p className="mt-0.5 text-xs text-muted-foreground">
                              {card.business_name} ·{" "}
                              {CATEGORY_LABELS[card.business_category] || card.business_category}
                            </p>
                          </div>
                          <Badge variant={statusMeta.variant}>{statusMeta.label}</Badge>
                        </div>

                        <div className="flex flex-wrap items-center gap-2 text-xs">
                          <Badge variant="outline">Draft v{card.latest_version}</Badge>
                          {card.published_version && (
                            <Badge variant="secondary">Live v{card.published_version}</Badge>
                          )}
                          {card.has_unpublished_changes && card.publication_status === "published" && (
                            <Badge variant="warning">Unpublished draft edits</Badge>
                          )}
                          <span className="ml-auto text-muted-foreground">
                            Updated {formatDate(card.updated_at)}
                          </span>
                        </div>

                        {isLive ? (
                          <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-primary/20 bg-primary/5 px-3.5 py-2">
                            <span className="truncate font-mono text-xs text-primary">
                              {card.public_path}
                            </span>
                            <div className="flex items-center gap-1">
                              <Button
                                type="button"
                                variant="ghost"
                                size="sm"
                                className="h-7 px-2 text-xs"
                                onClick={() => handleCopyPublicUrl(card.website_id, card.slug)}
                              >
                                {copiedId === card.website_id ? (
                                  <>
                                    <Check className="h-3.5 w-3.5 text-primary" />
                                    Copied
                                  </>
                                ) : (
                                  <>
                                    <Copy className="h-3.5 w-3.5" />
                                    Copy
                                  </>
                                )}
                              </Button>
                              <Button asChild variant="ghost" size="sm" className="h-7 px-2 text-xs">
                                <a
                                  href={card.public_path}
                                  target="_blank"
                                  rel="noopener noreferrer"
                                >
                                  <ExternalLink className="h-3.5 w-3.5" />
                                  Visit
                                </a>
                              </Button>
                            </div>
                          </div>
                        ) : (
                          <div className="rounded-xl border bg-secondary/35 px-3.5 py-2 text-xs text-muted-foreground">
                            {card.publication_status === "archived"
                              ? "Archived — restore from Manage to edit or publish."
                              : card.slug
                                ? `Address reserved: /site/${card.slug} (not live yet)`
                                : `Suggested address: /site/${card.suggested_slug}`}
                          </div>
                        )}
                      </div>

                      {confirmUnpublishId === card.website_id && (
                        <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-amber-300 bg-amber-50 p-2.5 text-xs text-amber-950">
                          <span>Take site offline? Your drafts remain safe.</span>
                          <div className="flex gap-1.5">
                            <Button
                              type="button"
                              variant="outline"
                              size="sm"
                              className="h-7 px-2 text-xs"
                              onClick={() => setConfirmUnpublishId(null)}
                            >
                              Cancel
                            </Button>
                            <Button
                              type="button"
                              variant="destructive"
                              size="sm"
                              className="h-7 px-2 text-xs"
                              disabled={unpublishingId === card.website_id}
                              onClick={() => handleConfirmUnpublish(card)}
                            >
                              Confirm
                            </Button>
                          </div>
                        </div>
                      )}

                      {/* Grouped Card Actions */}
                      <div className="flex flex-wrap items-center justify-between gap-2 border-t pt-3.5">
                        <div className="flex flex-wrap items-center gap-2">
                          <Button asChild size="sm" variant="outline">
                            <Link to={`/website-editor/${encodeURIComponent(card.website_id)}`}>
                              <Paintbrush className="h-3.5 w-3.5" />
                              Edit
                            </Link>
                          </Button>
                          <Button asChild size="sm" variant="outline">
                            <Link to={`/website-preview/${encodeURIComponent(card.website_id)}`}>
                              <Eye className="h-3.5 w-3.5" />
                              Preview
                            </Link>
                          </Button>
                          {card.publication_status !== "archived" && (
                            <Button
                              type="button"
                              size="sm"
                              onClick={() => setPublishWebsiteId(card.website_id)}
                            >
                              {isLive ? (
                                <>
                                  <RefreshCw className="h-3.5 w-3.5" />
                                  Republish
                                </>
                              ) : (
                                <>
                                  <Globe className="h-3.5 w-3.5" />
                                  Publish
                                </>
                              )}
                            </Button>
                          )}
                        </div>

                        <div className="flex items-center gap-1">
                          {isLive && (
                            <Button
                              type="button"
                              size="sm"
                              variant="ghost"
                              onClick={() => setConfirmUnpublishId(card.website_id)}
                            >
                              <PowerOff className="h-3.5 w-3.5" />
                              Unpublish
                            </Button>
                          )}
                          <Button
                            type="button"
                            size="sm"
                            variant="ghost"
                            onClick={() => setManageWebsiteId(card.website_id)}
                          >
                            <Settings2 className="h-3.5 w-3.5" />
                            Manage
                          </Button>
                        </div>
                      </div>
                    </CardContent>
                  </Card>
                );
              })}
            </div>
          )}
        </div>
      )}
    </PageContainer>

    <PublishSiteModal
      isOpen={Boolean(publishWebsiteId)}
      websiteId={publishWebsiteId}
      onClose={() => setPublishWebsiteId(null)}
      onPublished={() => loadDashboard()}
    />

    <ManageWebsiteModal
      isOpen={Boolean(manageWebsiteId)}
      websiteId={manageWebsiteId}
      onClose={() => setManageWebsiteId(null)}
      onUpdated={() => loadDashboard()}
    />
    </>
  );
}
