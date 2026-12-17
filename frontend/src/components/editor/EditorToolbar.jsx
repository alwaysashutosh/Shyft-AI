import {
  AlertTriangle,
  ArrowLeft,
  Check,
  Eye,
  Globe,
  History,
  Loader2,
  Monitor,
  Redo2,
  Save,
  Smartphone,
  Tablet,
  Undo2,
} from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { cn } from "@/utils/cn";

const VIEWPORTS = [
  { id: "desktop", label: "Desktop", icon: Monitor },
  { id: "tablet", label: "Tablet", icon: Tablet },
  { id: "mobile", label: "Mobile", icon: Smartphone },
];

/**
 * Top editor toolbar with navigation guard, viewport controls, undo/redo, and save status.
 */
export function EditorToolbar({
  website,
  viewportMode,
  isDirty,
  saveStatus,
  canUndo,
  canRedo,
  undidPastSave,
  onExit,
  onViewportChange,
  onUndo,
  onRedo,
  onSave,
  onOpenHistory,
  onOpenPreview,
  onOpenPublish,
}) {
  const renderSaveStatus = () => {
    if (saveStatus === "saving") {
      return (
        <span className="inline-flex items-center gap-1.5 text-xs font-medium text-muted-foreground">
          <Loader2 className="h-3.5 w-3.5 animate-spin text-primary" />
          Saving...
        </span>
      );
    }
    if (saveStatus === "conflict") {
      return (
        <span className="inline-flex items-center gap-1.5 text-xs font-medium text-amber-700">
          <AlertTriangle className="h-3.5 w-3.5" />
          Version conflict
        </span>
      );
    }
    if (saveStatus === "error") {
      return (
        <span className="inline-flex items-center gap-1.5 text-xs font-medium text-destructive">
          <AlertTriangle className="h-3.5 w-3.5" />
          Save failed
        </span>
      );
    }
    if (isDirty) {
      return (
        <span className="text-xs font-medium text-amber-700">
          {undidPastSave ? "Restored earlier edit — unsaved" : "Unsaved changes"}
        </span>
      );
    }
    return (
      <span className="inline-flex items-center gap-1 text-xs font-medium text-primary">
        <Check className="h-3.5 w-3.5" />
        Saved
      </span>
    );
  };

  return (
    <header className="sticky top-0 z-30 border-b bg-background/95 backdrop-blur">
      <div className="flex flex-wrap items-center justify-between gap-3 px-4 py-2.5">
        {/* Left: Exit + Website identity */}
        <div className="flex items-center gap-2.5">
          <Button type="button" variant="outline" size="sm" onClick={onExit}>
            <ArrowLeft className="h-4 w-4" />
            <span className="hidden sm:inline">Exit Editor</span>
          </Button>

          {website && (
            <div className="flex items-center gap-2">
              <span className="max-w-[180px] truncate text-sm font-semibold text-foreground">
                {website.website_name}
              </span>
              <Badge variant="outline">v{website.version}</Badge>
            </div>
          )}
        </div>

        {/* Center: Viewport + Undo/Redo */}
        <div className="flex items-center gap-2">
          <div
            role="group"
            aria-label="Preview viewport"
            className="flex items-center gap-0.5 rounded-lg border bg-secondary/60 p-0.5"
          >
            {VIEWPORTS.map((vp) => {
              const Icon = vp.icon;
              const active = viewportMode === vp.id;
              return (
                <button
                  key={vp.id}
                  type="button"
                  title={`${vp.label} preview`}
                  aria-pressed={active}
                  onClick={() => onViewportChange(vp.id)}
                  className={cn(
                    "inline-flex cursor-pointer items-center gap-1 rounded-md px-2 py-1 text-xs font-medium transition-colors",
                    active
                      ? "bg-card text-foreground shadow-2xs"
                      : "text-muted-foreground hover:text-foreground"
                  )}
                >
                  <Icon className="h-3.5 w-3.5" />
                  <span className="hidden md:inline">{vp.label}</span>
                </button>
              );
            })}
          </div>

          <div className="flex items-center gap-1">
            <Button
              type="button"
              variant="ghost"
              size="icon"
              disabled={!canUndo}
              onClick={onUndo}
              title="Undo (Ctrl+Z)"
              aria-label="Undo"
            >
              <Undo2 className="h-4 w-4" />
            </Button>
            <Button
              type="button"
              variant="ghost"
              size="icon"
              disabled={!canRedo}
              onClick={onRedo}
              title="Redo (Ctrl+Shift+Z)"
              aria-label="Redo"
            >
              <Redo2 className="h-4 w-4" />
            </Button>
          </div>
        </div>

        {/* Right: Save status, Save, History, Preview */}
        <div className="flex items-center gap-2.5">
          <div className="hidden sm:block">{renderSaveStatus()}</div>

          <Button
            type="button"
            variant="ghost"
            size="sm"
            onClick={onOpenHistory}
            title="Version history"
          >
            <History className="h-4 w-4" />
            <span className="hidden md:inline">History</span>
          </Button>

          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={onOpenPreview}
          >
            <Eye className="h-4 w-4" />
            <span className="hidden md:inline">Preview</span>
          </Button>

          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={onSave}
            disabled={saveStatus === "saving" || (!isDirty && saveStatus === "saved")}
          >
            {saveStatus === "saving" ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Save className="h-4 w-4" />
            )}
            <span>Save</span>
          </Button>

          <Button
            type="button"
            size="sm"
            onClick={onOpenPublish}
          >
            <Globe className="h-4 w-4" />
            <span>Publish</span>
          </Button>
        </div>
      </div>
    </header>
  );
}
