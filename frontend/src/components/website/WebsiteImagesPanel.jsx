import { useCallback, useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertCircle,
  CheckCircle2,
  Image as ImageIcon,
  Info,
  Loader2,
  Paintbrush,
  Sparkles,
  Upload,
} from "lucide-react";

import { ErrorAlert } from "@/components/common/ErrorAlert";
import { sanitizeSiteUrl } from "@/components/website/theme/themeUtils";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Textarea } from "@/components/ui/textarea";
import { assetService } from "@/services/assetService";

const TERMINAL_JOB_STATES = new Set(["succeeded", "failed", "expired"]);
const TERMINAL_OVERALL_STATES = new Set([
  "ready",
  "partial_ready",
  "partial_failed",
  "failed",
  "unavailable",
]);

function formatSlotLabel(spec) {
  if (!spec) return "Website Image";
  return spec.image_role === "hero" ? "Homepage Hero Banner" : "Supporting Highlight";
}

function formatSlotDestination(spec) {
  if (!spec) return "";
  if (spec.image_role === "hero") return "Placed in your main Hero banner (16:9)";
  if (spec.target_slot === "library_only") {
    return "Saved to your Media Library for optional use (4:3)";
  }
  if (spec.target_section_type === "about") {
    return "Placed in your About section (4:3)";
  }
  return "Placed in your primary Offerings card (4:3)";
}

function formatJobBadge(status) {
  switch (status) {
    case "succeeded":
      return { label: "Ready", variant: "success" };
    case "failed":
    case "expired":
      return { label: "Could not finish", variant: "outline" };
    case "ingesting":
      return { label: "Saving to library...", variant: "secondary" };
    case "queued":
    case "submitted":
    case "waiting":
    case "generating":
      return { label: "Creating...", variant: "secondary" };
    default:
      return { label: "Pending", variant: "outline" };
  }
}

function getReadyAssetUrl(job, assets) {
  if (Array.isArray(assets) && assets.length > 0 && assets[0]?.url) {
    return sanitizeSiteUrl(assets[0].url, null);
  }
  if (job?.asset_urls && job.asset_urls.length > 0) {
    return sanitizeSiteUrl(job.asset_urls[0], null);
  }
  return null;
}

/**
 * Controlled two-image AI generation card on the Website Draft Summary page.
 * Handles grounded preview, unchecked explicit approval, 5s cooled polling,
 * page-refresh recovery, and non-destructive attachment to empty draft slots.
 */
export function WebsiteImagesPanel({ website, onWebsiteUpdated }) {
  const websiteId = website?.website_id;
  const businessId = website?.business_id;
  const versionRef = useRef(website?.version || 1);
  versionRef.current = website?.version || 1;

  const [plan, setPlan] = useState(null);
  const [statusData, setStatusData] = useState(null);
  const [heroPrompt, setHeroPrompt] = useState("");
  const [supportingPrompt, setSupportingPrompt] = useState("");
  const [approved, setApproved] = useState(false);
  const [dismissed, setDismissed] = useState(false);

  const [isLoading, setIsLoading] = useState(true);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isApplying, setIsApplying] = useState(false);
  const [applyResult, setApplyResult] = useState(null);
  const [error, setError] = useState(null);

  const autoAppliedRef = useRef(false);
  const pollTimerRef = useRef(null);

  const clearPollTimer = useCallback(() => {
    if (pollTimerRef.current !== null) {
      window.clearTimeout(pollTimerRef.current);
      pollTimerRef.current = null;
    }
  }, []);

  const handleApplyToDraft = useCallback(
    async ({ silent = false } = {}) => {
      if (!websiteId || !businessId) return;
      setIsApplying(true);
      if (!silent) setError(null);
      try {
        const result = await assetService.applyWebsiteImages(websiteId, {
          businessId,
          expectedVersion: versionRef.current,
        });
        setApplyResult(result);
        if (result?.website) {
          versionRef.current = result.website.version;
          onWebsiteUpdated?.(result.website);
        }
      } catch (err) {
        if (!silent) {
          setError(err?.message || "Could not attach images to the website draft.");
        }
      } finally {
        setIsApplying(false);
      }
    },
    [websiteId, businessId, onWebsiteUpdated]
  );

  // Initial load: prepare non-billing specs + inspect any existing website jobs (supports browser refresh)
  useEffect(() => {
    if (!websiteId || !businessId) return undefined;
    let active = true;

    async function loadInitial() {
      setIsLoading(true);
      setError(null);
      try {
        const [planRes, statusRes] = await Promise.all([
          assetService.prepareWebsiteImages(websiteId, { businessId }),
          assetService.getWebsiteImagesStatus(websiteId, { businessId }),
        ]);
        if (!active) return;
        setPlan(planRes);
        setStatusData(statusRes);

        const hSpec = planRes?.specs?.find((s) => s.image_role === "hero");
        const sSpec = planRes?.specs?.find((s) => s.image_role === "supporting");
        setHeroPrompt(hSpec?.prompt || "");
        setSupportingPrompt(sSpec?.prompt || "");
      } catch (err) {
        if (active) {
          setError(err?.message || "Could not load website image options.");
        }
      } finally {
        if (active) setIsLoading(false);
      }
    }

    loadInitial();
    return () => {
      active = false;
      clearPollTimer();
    };
  }, [websiteId, businessId, clearPollTimer]);

  // Controlled polling while any website image job is active, honoring >= 5s backend cooldown
  useEffect(() => {
    clearPollTimer();
    if (!statusData || !websiteId || !businessId) return undefined;

    const overall = statusData.overall_status;
    const hasJobs = Boolean(statusData.hero_job || statusData.supporting_job);
    const hasActiveJob = [statusData.hero_job, statusData.supporting_job]
      .filter(Boolean)
      .some((job) => !TERMINAL_JOB_STATES.has(job.status));

    if (!hasJobs || !hasActiveJob || TERMINAL_OVERALL_STATES.has(overall)) {
      return undefined;
    }

    const delayMs = Math.max(5000, Math.round((statusData.poll_cooldown_seconds || 5) * 1000));
    let cancelled = false;

    pollTimerRef.current = window.setTimeout(async () => {
      try {
        const nextStatus = await assetService.getWebsiteImagesStatus(websiteId, {
          businessId,
        });
        if (!cancelled) {
          setStatusData(nextStatus);
        }
      } catch (err) {
        if (!cancelled) {
          setError(err?.message || "Could not refresh image generation status.");
        }
      }
    }, delayMs);

    return () => {
      cancelled = true;
      clearPollTimer();
    };
  }, [statusData, websiteId, businessId, clearPollTimer]);

  // Auto-attach ready AI images into empty draft slots once completion is reached
  useEffect(() => {
    if (!statusData || autoAppliedRef.current) return;
    const hasReadyAsset =
      statusData.hero_job?.status === "succeeded" ||
      statusData.supporting_job?.status === "succeeded";

    if (hasReadyAsset && statusData.overall_status !== "generating") {
      autoAppliedRef.current = true;
      handleApplyToDraft({ silent: true });
    }
  }, [statusData, handleApplyToDraft]);

  const handleSubmitApproval = async () => {
    if (!approved || !websiteId || !businessId) return;
    setIsSubmitting(true);
    setError(null);
    autoAppliedRef.current = false;

    try {
      const nextStatus = await assetService.submitWebsiteImages(websiteId, {
        businessId,
        preferredModelId: plan?.model_id || null,
        heroPrompt: heroPrompt.trim() || null,
        supportingPrompt: supportingPrompt.trim() || null,
        explicitApproval: true,
      });
      setStatusData(nextStatus);
    } catch (err) {
      setError(err?.message || "Unable to start website image generation.");
    } finally {
      setIsSubmitting(false);
    }
  };

  if (isLoading) {
    return (
      <Card className="border-border/90 shadow-2xs">
        <CardContent className="flex items-center gap-3 p-5 text-sm text-muted-foreground">
          <Loader2 className="h-4 w-4 animate-spin text-primary" />
          <span>Preparing image recommendations for your website...</span>
        </CardContent>
      </Card>
    );
  }

  const hasExistingJobs = Boolean(statusData?.hero_job || statusData?.supporting_job);

  if (dismissed && !hasExistingJobs) {
    return (
      <Card className="border-border/90 shadow-2xs">
        <CardContent className="flex flex-wrap items-center justify-between gap-3 p-5">
          <div className="space-y-0.5">
            <p className="text-sm font-medium text-foreground">
              Continuing without AI-generated images
            </p>
            <p className="text-xs text-muted-foreground">
              You can upload your own business photos anytime inside the visual editor.
            </p>
          </div>
          <Button type="button" variant="outline" size="sm" onClick={() => setDismissed(false)}>
            Review AI image option
          </Button>
        </CardContent>
      </Card>
    );
  }

  const heroSpec = plan?.specs?.find((s) => s.image_role === "hero");
  const supportingSpec = plan?.specs?.find((s) => s.image_role === "supporting");
  const generationAvailable = Boolean(plan?.generation_available);

  return (
    <Card className="border-border/90 shadow-2xs" data-testid="website-images-panel">
      <CardHeader className="border-b bg-secondary/20 pb-4">
        <div className="flex flex-wrap items-start justify-between gap-2">
          <div>
            <CardTitle className="flex items-center gap-2 text-base font-semibold">
              <ImageIcon className="h-4 w-4 text-primary" />
              Website Images (2 Custom Visuals)
            </CardTitle>
            <CardDescription className="mt-1 text-xs">
              Generate up to two custom, illustrative images tailored to your business, or upload
              your own photos in the visual editor.
            </CardDescription>
          </div>
          {plan?.model_display_name && (
            <Badge variant="outline" className="text-xs font-normal">
              Model: {plan.model_display_name}
            </Badge>
          )}
        </div>
      </CardHeader>

      <CardContent className="space-y-5 pt-5">
        {error && <ErrorAlert title="Website images notice" message={error} />}

        {/* State A: Generation unavailable or disabled on server */}
        {!hasExistingJobs && !generationAvailable && (
          <div className="rounded-xl border border-border bg-secondary/30 p-4 text-xs text-muted-foreground space-y-2">
            <div className="flex items-center gap-2 font-medium text-foreground">
              <Info className="h-4 w-4 text-primary" />
              <span>AI image generation is currently paused</span>
            </div>
            <p>
              {plan?.unavailable_reason ||
                "Your website text, layout, and theme are ready. Upload your own business photos in the visual editor whenever you like."}
            </p>
            <div className="pt-1">
              <Button asChild size="sm" variant="outline">
                <Link to={`/website-editor/${encodeURIComponent(websiteId)}`}>
                  <Upload className="h-3.5 w-3.5" />
                  Upload photos in editor
                </Link>
              </Button>
            </div>
          </div>
        )}

        {/* State B: Pre-approval review (no jobs submitted yet & feature enabled) */}
        {!hasExistingJobs && generationAvailable && (
          <div className="space-y-4">
            <div className="grid gap-4 md:grid-cols-2">
              {[
                {
                  spec: heroSpec,
                  value: heroPrompt,
                  onChange: setHeroPrompt,
                  inputId: "hero-image-prompt",
                },
                {
                  spec: supportingSpec,
                  value: supportingPrompt,
                  onChange: setSupportingPrompt,
                  inputId: "supporting-image-prompt",
                },
              ].map(({ spec, value, onChange, inputId }) => (
                <div
                  key={inputId}
                  className="flex flex-col justify-between rounded-xl border bg-background p-4 space-y-3"
                >
                  <div className="space-y-2">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span className="text-sm font-semibold text-foreground">
                        {formatSlotLabel(spec)}
                      </span>
                      <Badge variant="outline" className="text-[11px]">
                        {spec?.aspect_ratio || "4:3"} ·{" "}
                        {spec?.estimated_credits != null
                          ? `~${spec.estimated_credits} credits`
                          : "Estimate unavailable"}
                      </Badge>
                    </div>
                    <p className="text-xs text-muted-foreground">{formatSlotDestination(spec)}</p>
                    <label htmlFor={inputId} className="block text-xs font-medium text-foreground">
                      Illustrative scene description
                    </label>
                    <Textarea
                      id={inputId}
                      rows={3}
                      value={value}
                      onChange={(e) => onChange(e.target.value)}
                      disabled={isSubmitting}
                      className="text-xs leading-relaxed"
                    />
                  </div>
                  <p className="text-[11px] text-muted-foreground">
                    Illustrative business concept — does not claim to show real staff or premises.
                  </p>
                </div>
              ))}
            </div>

            {/* Credit estimate & explicit owner confirmation */}
            <div className="rounded-xl border border-border bg-secondary/25 p-4 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <p className="text-sm font-medium text-foreground">
                  Estimated total for both images:{" "}
                  <span className="font-semibold text-primary">
                    {plan?.total_estimated_credits != null
                      ? `~${plan.total_estimated_credits} credits`
                      : "Unavailable"}
                  </span>
                </p>
                <Badge variant="secondary" className="text-xs">
                  Maximum 2 AI images per website
                </Badge>
              </div>
              <p className="text-xs text-muted-foreground">{plan?.pricing_disclaimer}</p>

              <label className="flex items-start gap-2.5 pt-1 text-xs text-foreground cursor-pointer select-none">
                <input
                  type="checkbox"
                  checked={approved}
                  onChange={(e) => setApproved(e.target.checked)}
                  disabled={isSubmitting}
                  className="mt-0.5 h-4 w-4 rounded border-border text-primary accent-primary"
                />
                <span>
                  I approve creating these 2 custom illustrative images for my website draft (indicative
                  estimate:{" "}
                  {plan?.total_estimated_credits != null
                    ? `~${plan.total_estimated_credits} credits`
                    : "see estimate above"}
                  ).
                </span>
              </label>

              <div className="flex flex-wrap items-center justify-between gap-3 pt-2">
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  onClick={() => setDismissed(true)}
                  disabled={isSubmitting}
                >
                  Continue without AI images
                </Button>

                <Button
                  type="button"
                  size="sm"
                  onClick={handleSubmitApproval}
                  disabled={!approved || isSubmitting}
                >
                  {isSubmitting ? (
                    <>
                      <Loader2 className="h-4 w-4 animate-spin" />
                      Starting generation...
                    </>
                  ) : (
                    <>
                      <Sparkles className="h-4 w-4" />
                      Create 2 website images
                    </>
                  )}
                </Button>
              </div>
            </div>
          </div>
        )}

        {/* State C: Jobs created — show real progress / results & attachment summary */}
        {hasExistingJobs && statusData && (
          <div className="space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border bg-secondary/20 px-4 py-3 text-xs">
              <div className="flex items-center gap-2 font-medium text-foreground">
                {statusData.overall_status === "generating" ? (
                  <Loader2 className="h-4 w-4 animate-spin text-primary" />
                ) : statusData.overall_status === "ready" ? (
                  <CheckCircle2 className="h-4 w-4 text-primary" />
                ) : (
                  <AlertCircle className="h-4 w-4 text-muted-foreground" />
                )}
                <span>{statusData.status_message}</span>
              </div>
              <Badge variant="outline" className="text-[11px]">
                Limited to 2 website images
              </Badge>
            </div>

            <div className="grid gap-4 md:grid-cols-2">
              {[
                {
                  role: "hero",
                  title: "Homepage Hero Banner",
                  job: statusData.hero_job,
                  assets: statusData.hero_assets,
                  spec: heroSpec,
                },
                {
                  role: "supporting",
                  title: "Supporting Highlight",
                  job: statusData.supporting_job,
                  assets: statusData.supporting_assets,
                  spec: supportingSpec,
                },
              ].map(({ role, title, job, assets, spec }) => {
                const badge = formatJobBadge(job?.status);
                const imgUrl = getReadyAssetUrl(job, assets);

                return (
                  <div key={role} className="rounded-xl border bg-background p-4 space-y-3">
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-sm font-semibold text-foreground">{title}</span>
                      <Badge variant={badge.variant}>{badge.label}</Badge>
                    </div>

                    {imgUrl ? (
                      <div className="overflow-hidden rounded-lg border bg-secondary/30 aspect-[16/10]">
                        <img
                          src={imgUrl}
                          alt={title}
                          className="h-full w-full object-cover object-center"
                        />
                      </div>
                    ) : (
                      <div className="flex aspect-[16/10] items-center justify-center rounded-lg border border-dashed bg-secondary/20 px-4 text-center text-xs text-muted-foreground">
                        {job?.status === "failed" || job?.status === "expired"
                          ? job?.error_message || "Could not finish creating this image."
                          : "Creating your custom visual..."}
                      </div>
                    )}

                    <p className="text-xs text-muted-foreground line-clamp-2">
                      {job?.prompt || spec?.prompt}
                    </p>
                  </div>
                );
              })}
            </div>

            {applyResult && (
              <div className="rounded-xl border border-primary/25 bg-primary/[0.04] px-4 py-3 text-xs text-foreground">
                <p className="font-medium">{applyResult.message}</p>
                {applyResult.supporting_outcome === "retained_in_library" && (
                  <p className="mt-1 text-muted-foreground">
                    Your supporting image was saved in your Media Library and can be placed in any section inside the visual editor.
                  </p>
                )}
              </div>
            )}

            <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
              {(statusData.hero_job?.status === "succeeded" ||
                statusData.supporting_job?.status === "succeeded") && (
                <Button
                  type="button"
                  size="sm"
                  variant="outline"
                  onClick={() => handleApplyToDraft({ silent: false })}
                  disabled={isApplying}
                >
                  {isApplying ? (
                    <>
                      <Loader2 className="h-3.5 w-3.5 animate-spin" />
                      Updating draft...
                    </>
                  ) : (
                    "Attach ready images to draft"
                  )}
                </Button>
              )}

              <div className="flex flex-wrap items-center gap-2 ml-auto">
                <Button asChild size="sm" variant="outline">
                  <Link to={`/website-editor/${encodeURIComponent(websiteId)}`}>
                    <Paintbrush className="h-3.5 w-3.5" />
                    Customize in Visual Editor
                  </Link>
                </Button>
              </div>
            </div>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
