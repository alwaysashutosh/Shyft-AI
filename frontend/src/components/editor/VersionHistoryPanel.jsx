import { useState } from "react";
import { ExternalLink, History, RotateCcw } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

const SAVE_SOURCE_LABELS = {
  generated: "Initial AI draft",
  regenerated: "Regenerated draft",
  manual_save: "Saved manually",
  auto_save: "Auto-saved",
  restore: "Restored version",
};

/**
 * Displays saved website draft versions with preview and non-destructive restore.
 */
export function VersionHistoryPanel({
  websiteId,
  versions = [],
  isSaving,
  onRestore,
}) {
  const [confirmVersionId, setConfirmVersionId] = useState(null);

  return (
    <div className="space-y-4 p-4">
      <div className="border-b pb-3">
        <p className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-primary">
          <History className="h-3.5 w-3.5" />
          Version History
        </p>
        <p className="mt-0.5 text-xs text-muted-foreground">
          Restoring an earlier version creates a new current version so nothing is lost.
        </p>
      </div>

      {versions.length === 0 ? (
        <p className="text-xs text-muted-foreground">No saved versions found yet.</p>
      ) : (
        <div className="space-y-2.5">
          {versions.map((ver) => {
            const isConfirming = confirmVersionId === ver.version_id;
            const dateLabel = ver.updated_at
              ? new Date(ver.updated_at).toLocaleString()
              : "";

            return (
              <div
                key={ver.version_id}
                className="space-y-2 rounded-xl border bg-background p-3 text-xs"
              >
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-1.5">
                    <span className="font-semibold text-foreground">
                      Version {ver.version}
                    </span>
                    {ver.is_latest && <Badge variant="success">Current</Badge>}
                  </div>
                  <span className="text-[11px] text-muted-foreground">
                    {SAVE_SOURCE_LABELS[ver.save_source] || ver.save_source}
                  </span>
                </div>

                {ver.change_summary && (
                  <p className="text-muted-foreground">{ver.change_summary}</p>
                )}

                <p className="text-[11px] text-muted-foreground">{dateLabel}</p>

                <div className="flex flex-wrap items-center gap-2 pt-1">
                  <Button asChild variant="outline" size="sm" className="h-7 px-2.5 text-xs">
                    <a
                      href={`/website-preview/${encodeURIComponent(websiteId)}?version=${ver.version}`}
                      target="_blank"
                      rel="noopener noreferrer"
                    >
                      <ExternalLink className="h-3 w-3" />
                      Preview
                    </a>
                  </Button>

                  {!ver.is_latest && !isConfirming && (
                    <Button
                      type="button"
                      variant="ghost"
                      size="sm"
                      disabled={isSaving}
                      onClick={() => setConfirmVersionId(ver.version_id)}
                      className="h-7 px-2.5 text-xs text-primary"
                    >
                      <RotateCcw className="h-3 w-3" />
                      Restore
                    </Button>
                  )}
                </div>

                {isConfirming && (
                  <div className="flex items-center justify-between gap-2 rounded-lg border bg-card p-2">
                    <span className="text-[11px] font-medium">Restore v{ver.version}?</span>
                    <div className="flex gap-1.5">
                      <Button
                        type="button"
                        variant="ghost"
                        size="sm"
                        className="h-6 px-2 text-[11px]"
                        onClick={() => setConfirmVersionId(null)}
                      >
                        Cancel
                      </Button>
                      <Button
                        type="button"
                        size="sm"
                        className="h-6 px-2 text-[11px]"
                        disabled={isSaving}
                        onClick={() => {
                          onRestore(ver.version_id);
                          setConfirmVersionId(null);
                        }}
                      >
                        Confirm
                      </Button>
                    </div>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
