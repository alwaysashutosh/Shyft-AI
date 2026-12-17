import { useCallback, useEffect, useState } from "react";
import {
  AlertTriangle,
  Check,
  CheckCircle2,
  Copy,
  ExternalLink,
  Globe,
  Loader2,
  Sparkles,
  X,
} from "lucide-react";

import { ErrorAlert } from "@/components/common/ErrorAlert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  buildPublicSiteUrl,
  normalizeClientSlug,
  publishingService,
} from "@/services/publishingService";

/**
 * Confirmation modal shown before publishing or republishing a website live.
 */
export function PublishSiteModal({
  isOpen,
  websiteId,
  hasUnsavedEditorChanges = false,
  onClose,
  onPublished,
}) {
  const [statusData, setStatusData] = useState(null);
  const [isLoadingStatus, setIsLoadingStatus] = useState(false);
  const [loadError, setLoadError] = useState(null);

  const [slugInput, setSlugInput] = useState("");
  const [slugCheck, setSlugCheck] = useState(null); // { available, message }
  const [isCheckingSlug, setIsCheckingSlug] = useState(false);

  const [confirmed, setConfirmed] = useState(false);
  const [isPublishing, setIsPublishing] = useState(false);
  const [publishError, setPublishError] = useState(null);
  const [publishResult, setPublishResult] = useState(null);
  const [copied, setCopied] = useState(false);

  const loadStatus = useCallback(async () => {
    if (!websiteId) return;
    setIsLoadingStatus(true);
    setLoadError(null);
    setPublishError(null);
    try {
      const data = await publishingService.getPublishStatus(websiteId);
      setStatusData(data);
      setSlugInput(data.slug || data.suggested_slug || "");
      setSlugCheck(null);
    } catch (err) {
      setLoadError(err?.message || "Unable to load publishing status.");
    } finally {
      setIsLoadingStatus(false);
    }
  }, [websiteId]);

  useEffect(() => {
    if (isOpen && websiteId) {
      setConfirmed(false);
      setPublishResult(null);
      setCopied(false);
      loadStatus();
    }
  }, [isOpen, websiteId, loadStatus]);

  if (!isOpen) return null;

  const normalizedSlug = normalizeClientSlug(slugInput);
  const previewUrl = buildPublicSiteUrl(normalizedSlug || statusData?.suggested_slug || "");
  const isRepublish = statusData?.publication_status === "published";

  const handleCheckAvailability = async () => {
    if (!websiteId || !normalizedSlug) return;
    setIsCheckingSlug(true);
    setPublishError(null);
    try {
      const res = await publishingService.updateSlug(websiteId, {
        slug: normalizedSlug,
        checkOnly: true,
        businessId: statusData?.business_id,
      });
      setSlugInput(res.slug);
      setSlugCheck({ available: res.available, message: res.message });
    } catch (err) {
      setSlugCheck({
        available: false,
        message: err?.message || "Invalid website address.",
      });
    } finally {
      setIsCheckingSlug(false);
    }
  };

  const handlePublish = async () => {
    if (!websiteId || !statusData || !confirmed || isPublishing) return;
    setIsPublishing(true);
    setPublishError(null);
    try {
      const result = await publishingService.publishWebsite(websiteId, {
        version: statusData.latest_draft_version,
        slug: normalizedSlug || undefined,
        confirm_publish: true,
        business_id: statusData.business_id,
      });
      setPublishResult(result);
      onPublished?.(result);
    } catch (err) {
      setPublishError(err?.message || "Unable to publish your website right now.");
    } finally {
      setIsPublishing(false);
    }
  };

  const handleCopyUrl = async () => {
    const url = buildPublicSiteUrl(publishResult?.slug);
    if (!url || typeof navigator === "undefined" || !navigator.clipboard) return;
    try {
      await navigator.clipboard.writeText(url);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 2000);
    } catch {
      // Clipboard API blocked
    }
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="publish-modal-title"
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/45 p-4 backdrop-blur-[1px]"
    >
      <div className="w-full max-w-lg rounded-2xl border bg-card p-6 shadow-xl">
        <div className="flex items-start justify-between gap-3">
          <div>
            <h2 id="publish-modal-title" className="text-lg font-semibold text-foreground">
              {publishResult
                ? "Your website is live!"
                : isRepublish
                  ? "Republish Website"
                  : "Publish Website"}
            </h2>
            <p className="mt-1 text-sm text-muted-foreground">
              {publishResult
                ? "Your published snapshot is now accessible at its public web address."
                : "Review the details below before making this website version public."}
            </p>
          </div>
          <Button
            type="button"
            variant="ghost"
            size="icon"
            onClick={onClose}
            aria-label="Close publish dialog"
          >
            <X className="h-4 w-4" />
          </Button>
        </div>

        <div className="mt-5 space-y-4">
          {isLoadingStatus && (
            <div className="flex items-center gap-2 rounded-xl border bg-secondary/30 p-4 text-sm text-muted-foreground">
              <Loader2 className="h-4 w-4 animate-spin text-primary" />
              Checking latest draft and website address...
            </div>
          )}

          {loadError && (
            <ErrorAlert title="Unable to load status" message={loadError} onRetry={loadStatus} />
          )}

          {publishResult && (
            <div className="space-y-4">
              <div className="rounded-xl border border-primary/25 bg-primary/5 p-4">
                <div className="flex items-center gap-2 text-sm font-semibold text-primary">
                  <CheckCircle2 className="h-4 w-4" />
                  Published Version v{publishResult.published_version} (#{publishResult.publication_number})
                </div>
                <p className="mt-2 break-all rounded-lg border bg-background px-3 py-2 font-mono text-xs text-foreground">
                  {buildPublicSiteUrl(publishResult.slug)}
                </p>
              </div>

              <div className="flex flex-wrap items-center justify-end gap-2">
                <Button type="button" variant="outline" onClick={handleCopyUrl}>
                  {copied ? <Check className="h-4 w-4 text-primary" /> : <Copy className="h-4 w-4" />}
                  {copied ? "Copied link" : "Copy public URL"}
                </Button>
                <Button asChild>
                  <a
                    href={publishResult.public_path}
                    target="_blank"
                    rel="noopener noreferrer"
                  >
                    <ExternalLink className="h-4 w-4" />
                    Open Live Website
                  </a>
                </Button>
              </div>
            </div>
          )}

          {!isLoadingStatus && !loadError && statusData && !publishResult && (
            <>
              {publishError && <ErrorAlert title="Publishing failed" message={publishError} />}

              {hasUnsavedEditorChanges && (
                <div className="flex items-start gap-2.5 rounded-xl border border-amber-300 bg-amber-50 p-3.5 text-xs text-amber-950">
                  <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" />
                  <div>
                    <p className="font-semibold">Unsaved editor changes detected</p>
                    <p className="mt-0.5">
                      Publishing publishes your last saved draft (v{statusData.latest_draft_version}).
                      Save your edits first if you want your newest changes included.
                    </p>
                  </div>
                </div>
              )}

              <div className="rounded-xl border bg-secondary/20 p-4 space-y-2.5 text-sm">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-muted-foreground">Website</span>
                  <span className="font-semibold text-foreground">{statusData.website_name}</span>
                </div>
                <div className="flex items-center justify-between gap-2">
                  <span className="text-muted-foreground">Version to publish</span>
                  <div className="flex items-center gap-1.5">
                    <Badge variant="outline">Draft v{statusData.latest_draft_version}</Badge>
                    {statusData.published_version && (
                      <Badge variant="secondary">
                        Currently Live: v{statusData.published_version}
                      </Badge>
                    )}
                  </div>
                </div>
                <div className="flex items-center justify-between gap-2">
                  <span className="text-muted-foreground">Target public URL</span>
                  <span className="max-w-[260px] truncate font-mono text-xs text-primary">
                    {previewUrl || `/site/${normalizedSlug}`}
                  </span>
                </div>
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="publish-slug-input">Public Website Slug</Label>
                <div className="flex gap-2">
                  <Input
                    id="publish-slug-input"
                    value={slugInput}
                    onChange={(e) => {
                      setSlugInput(e.target.value);
                      setSlugCheck(null);
                    }}
                    placeholder="your-business-name"
                    maxLength={60}
                  />
                  <Button
                    type="button"
                    variant="outline"
                    onClick={handleCheckAvailability}
                    disabled={!normalizedSlug || isCheckingSlug}
                  >
                    {isCheckingSlug ? (
                      <Loader2 className="h-4 w-4 animate-spin" />
                    ) : (
                      <Globe className="h-4 w-4" />
                    )}
                    Check
                  </Button>
                </div>
                {slugCheck && (
                  <p
                    className={`text-xs ${
                      slugCheck.available ? "text-primary" : "text-destructive"
                    }`}
                  >
                    {slugCheck.message}
                  </p>
                )}
              </div>

              <label className="flex cursor-pointer items-start gap-2.5 rounded-xl border bg-background p-3.5 text-xs text-foreground">
                <input
                  type="checkbox"
                  checked={confirmed}
                  onChange={(e) => setConfirmed(e.target.checked)}
                  className="mt-0.5 h-4 w-4 rounded border-input accent-primary"
                />
                <span>
                  I confirm I want to publish{" "}
                  <strong>{statusData.website_name}</strong> (v{statusData.latest_draft_version})
                  publicly at <strong>/site/{normalizedSlug || statusData.suggested_slug}</strong>.
                </span>
              </label>

              <div className="flex items-center justify-end gap-2 pt-1">
                <Button type="button" variant="outline" onClick={onClose} disabled={isPublishing}>
                  Cancel
                </Button>
                <Button
                  type="button"
                  onClick={handlePublish}
                  disabled={!confirmed || isPublishing || slugCheck?.available === false}
                >
                  {isPublishing ? (
                    <>
                      <Loader2 className="h-4 w-4 animate-spin" />
                      Publishing...
                    </>
                  ) : (
                    <>
                      <Sparkles className="h-4 w-4" />
                      {isRepublish ? "Confirm & Republish" : "Confirm & Publish Live"}
                    </>
                  )}
                </Button>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
