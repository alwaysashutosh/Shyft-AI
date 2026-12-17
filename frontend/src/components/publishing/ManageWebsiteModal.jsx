import { useCallback, useEffect, useState } from "react";
import {
  Archive,
  ArchiveRestore,
  Check,
  Clock,
  Globe,
  Loader2,
  PowerOff,
  X,
} from "lucide-react";

import { ErrorAlert } from "@/components/common/ErrorAlert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  normalizeClientSlug,
  publishingService,
} from "@/services/publishingService";

function formatTimestamp(ts) {
  if (!ts) return "";
  try {
    return new Date(ts).toLocaleString(undefined, {
      dateStyle: "medium",
      timeStyle: "short",
    });
  } catch {
    return String(ts);
  }
}

/**
 * Site management modal for custom slugs, publication history, unpublishing, and archiving.
 */
export function ManageWebsiteModal({ isOpen, websiteId, onClose, onUpdated }) {
  const [statusData, setStatusData] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);
  const [actionMessage, setActionMessage] = useState(null);

  const [slugInput, setSlugInput] = useState("");
  const [slugStatus, setSlugStatus] = useState(null);
  const [isWorking, setIsWorking] = useState(false);
  const [confirmAction, setConfirmAction] = useState(null); // "unpublish" | "archive"

  const loadStatus = useCallback(async () => {
    if (!websiteId) return;
    setIsLoading(true);
    setError(null);
    try {
      const data = await publishingService.getPublishStatus(websiteId);
      setStatusData(data);
      setSlugInput(data.slug || data.suggested_slug || "");
      setSlugStatus(null);
      setConfirmAction(null);
    } catch (err) {
      setError(err?.message || "Unable to load website settings.");
    } finally {
      setIsLoading(false);
    }
  }, [websiteId]);

  useEffect(() => {
    if (isOpen && websiteId) {
      setActionMessage(null);
      loadStatus();
    }
  }, [isOpen, websiteId, loadStatus]);

  if (!isOpen) return null;

  const normalized = normalizeClientSlug(slugInput);

  const handleCheckSlug = async () => {
    if (!normalized || !statusData) return;
    setIsWorking(true);
    setError(null);
    try {
      const res = await publishingService.updateSlug(websiteId, {
        slug: normalized,
        checkOnly: true,
        businessId: statusData.business_id,
      });
      setSlugInput(res.slug);
      setSlugStatus({ available: res.available, message: res.message });
    } catch (err) {
      setSlugStatus({
        available: false,
        message: err?.message || "Unable to validate slug.",
      });
    } finally {
      setIsWorking(false);
    }
  };

  const handleSaveSlug = async () => {
    if (!normalized || !statusData) return;
    setIsWorking(true);
    setError(null);
    setActionMessage(null);
    try {
      const res = await publishingService.updateSlug(websiteId, {
        slug: normalized,
        checkOnly: false,
        businessId: statusData.business_id,
      });
      setActionMessage(res.message);
      await loadStatus();
      onUpdated?.();
    } catch (err) {
      setError(err?.message || "Unable to save custom website address.");
    } finally {
      setIsWorking(false);
    }
  };

  const handleUnpublish = async () => {
    if (!statusData) return;
    setIsWorking(true);
    setError(null);
    setActionMessage(null);
    try {
      await publishingService.unpublishWebsite(websiteId, statusData.business_id);
      setActionMessage("Website unpublished. Your drafts and publication history remain saved.");
      await loadStatus();
      onUpdated?.();
    } catch (err) {
      setError(err?.message || "Unable to unpublish website.");
    } finally {
      setIsWorking(false);
    }
  };

  const handleArchiveToggle = async () => {
    if (!statusData) return;
    setIsWorking(true);
    setError(null);
    setActionMessage(null);
    try {
      if (statusData.publication_status === "archived") {
        await publishingService.unarchiveWebsite(websiteId, statusData.business_id);
        setActionMessage("Website restored from archive.");
      } else {
        await publishingService.archiveWebsite(websiteId, statusData.business_id);
        setActionMessage("Website archived and taken offline.");
      }
      await loadStatus();
      onUpdated?.();
    } catch (err) {
      setError(err?.message || "Unable to update archive status.");
    } finally {
      setIsWorking(false);
    }
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="manage-site-title"
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/45 p-4 backdrop-blur-[1px]"
    >
      <div className="max-h-[90vh] w-full max-w-xl overflow-y-auto rounded-2xl border bg-card p-6 shadow-xl">
        <div className="flex items-start justify-between gap-3">
          <div>
            <h2 id="manage-site-title" className="text-lg font-semibold text-foreground">
              Manage Website Settings
            </h2>
            <p className="mt-1 text-sm text-muted-foreground">
              Customize your public address, review publication history, or manage availability.
            </p>
          </div>
          <Button type="button" variant="ghost" size="icon" onClick={onClose} aria-label="Close settings">
            <X className="h-4 w-4" />
          </Button>
        </div>

        <div className="mt-5 space-y-5">
          {isLoading && (
            <div className="flex items-center gap-2 rounded-xl border bg-secondary/30 p-4 text-sm text-muted-foreground">
              <Loader2 className="h-4 w-4 animate-spin text-primary" />
              Loading website settings...
            </div>
          )}

          {error && <ErrorAlert title="Action failed" message={error} />}

          {actionMessage && (
            <div className="flex items-center gap-2 rounded-xl border border-primary/25 bg-primary/5 px-3.5 py-2.5 text-xs font-medium text-primary">
              <Check className="h-4 w-4 shrink-0" />
              {actionMessage}
            </div>
          )}

          {!isLoading && statusData && (
            <>
              {/* Custom Slug Section */}
              <div className="space-y-2.5 rounded-xl border bg-background p-4">
                <div className="flex items-center justify-between">
                  <Label htmlFor="manage-slug-input" className="text-sm font-semibold">
                    Website Address (Slug)
                  </Label>
                  <Badge variant="outline" className="capitalize">
                    {statusData.publication_status}
                  </Badge>
                </div>
                <p className="text-xs text-muted-foreground">
                  Visitors will reach your published site at{" "}
                  <span className="font-mono text-foreground">
                    /site/{normalized || statusData.suggested_slug}
                  </span>
                </p>
                <div className="flex flex-wrap gap-2">
                  <Input
                    id="manage-slug-input"
                    value={slugInput}
                    onChange={(e) => {
                      setSlugInput(e.target.value);
                      setSlugStatus(null);
                    }}
                    placeholder="your-business-name"
                    className="flex-1"
                  />
                  <Button
                    type="button"
                    variant="outline"
                    onClick={handleCheckSlug}
                    disabled={!normalized || isWorking}
                  >
                    <Globe className="h-4 w-4" />
                    Check
                  </Button>
                  <Button
                    type="button"
                    onClick={handleSaveSlug}
                    disabled={!normalized || isWorking || normalized === statusData.slug}
                  >
                    Save Slug
                  </Button>
                </div>
                {slugStatus && (
                  <p
                    className={`text-xs ${
                      slugStatus.available ? "text-primary" : "text-destructive"
                    }`}
                  >
                    {slugStatus.message}
                  </p>
                )}
              </div>

              {/* Publication History */}
              <div className="space-y-2.5 rounded-xl border bg-background p-4">
                <h3 className="flex items-center gap-1.5 text-sm font-semibold text-foreground">
                  <Clock className="h-4 w-4 text-muted-foreground" />
                  Publication History
                </h3>
                {statusData.publication_history.length === 0 ? (
                  <p className="text-xs text-muted-foreground">
                    This website has not been published yet.
                  </p>
                ) : (
                  <div className="space-y-2">
                    {statusData.publication_history.map((snap) => (
                      <div
                        key={snap.snapshot_id}
                        className="flex items-center justify-between rounded-lg border bg-secondary/20 px-3 py-2 text-xs"
                      >
                        <div>
                          <span className="font-semibold text-foreground">
                            Publish #{snap.publication_number} · Draft v{snap.published_version}
                          </span>
                          <p className="text-muted-foreground">
                            /site/{snap.slug} · {formatTimestamp(snap.published_at)}
                          </p>
                        </div>
                        {snap.is_current && statusData.publication_status === "published" && (
                          <Badge variant="success">Live</Badge>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </div>

              {/* Unpublish & Archive Actions */}
              <div className="space-y-2.5 rounded-xl border border-border/90 bg-secondary/15 p-4">
                <h3 className="text-sm font-semibold text-foreground">Visibility &amp; Lifecycle</h3>

                {confirmAction === "unpublish" && (
                  <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-amber-300 bg-amber-50 p-3 text-xs text-amber-950">
                    <span>Take this website offline? Drafts and history are preserved.</span>
                    <div className="flex gap-2">
                      <Button
                        type="button"
                        size="sm"
                        variant="outline"
                        onClick={() => setConfirmAction(null)}
                      >
                        Cancel
                      </Button>
                      <Button
                        type="button"
                        size="sm"
                        variant="destructive"
                        onClick={handleUnpublish}
                        disabled={isWorking}
                      >
                        Confirm Unpublish
                      </Button>
                    </div>
                  </div>
                )}

                {confirmAction === "archive" && (
                  <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-amber-300 bg-amber-50 p-3 text-xs text-amber-950">
                    <span>Archive this website? Any live public URL will be disabled.</span>
                    <div className="flex gap-2">
                      <Button
                        type="button"
                        size="sm"
                        variant="outline"
                        onClick={() => setConfirmAction(null)}
                      >
                        Cancel
                      </Button>
                      <Button
                        type="button"
                        size="sm"
                        variant="destructive"
                        onClick={handleArchiveToggle}
                        disabled={isWorking}
                      >
                        Confirm Archive
                      </Button>
                    </div>
                  </div>
                )}

                <div className="flex flex-wrap gap-2">
                  {statusData.publication_status === "published" && (
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      onClick={() => setConfirmAction("unpublish")}
                      disabled={isWorking}
                    >
                      <PowerOff className="h-4 w-4" />
                      Unpublish Website
                    </Button>
                  )}

                  {statusData.publication_status === "archived" ? (
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      onClick={handleArchiveToggle}
                      disabled={isWorking}
                    >
                      <ArchiveRestore className="h-4 w-4" />
                      Restore from Archive
                    </Button>
                  ) : (
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      onClick={() => setConfirmAction("archive")}
                      disabled={isWorking}
                    >
                      <Archive className="h-4 w-4" />
                      Archive Website
                    </Button>
                  )}
                </div>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
