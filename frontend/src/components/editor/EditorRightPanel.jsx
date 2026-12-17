import { FileText, History, Layers, Palette } from "lucide-react";

import { PageInspectorPanel } from "@/components/editor/PageInspectorPanel";
import { SectionInspectorPanel } from "@/components/editor/SectionInspectorPanel";
import { ThemeEditorPanel } from "@/components/editor/ThemeEditorPanel";
import { VersionHistoryPanel } from "@/components/editor/VersionHistoryPanel";
import { cn } from "@/utils/cn";

const TABS = [
  { id: "section", label: "Section", icon: Layers },
  { id: "page", label: "Page", icon: FileText },
  { id: "theme", label: "Theme", icon: Palette },
  { id: "history", label: "History", icon: History },
];

/**
 * Right contextual panel switching smoothly between Section, Page, Theme, and History.
 */
export function EditorRightPanel({
  selectedTarget,
  onSelectTarget,
  website,
  selectedPage,
  selectedSection,
  versions,
  saveStatus,
  onUpdateSection,
  onUpdatePage,
  onUpdateNavigation,
  onDeletePage,
  onUpdateTheme,
  onResetTheme,
  onRestoreVersion,
}) {
  return (
    <div className="flex h-full flex-col">
      <div className="grid grid-cols-4 border-b bg-secondary/35 p-1">
        {TABS.map((tab) => {
          const Icon = tab.icon;
          const active = selectedTarget === tab.id;
          return (
            <button
              key={tab.id}
              type="button"
              onClick={() => onSelectTarget(tab.id)}
              className={cn(
                "flex cursor-pointer items-center justify-center gap-1 rounded-md py-1.5 text-xs font-medium transition-colors",
                active
                  ? "bg-card text-foreground shadow-2xs"
                  : "text-muted-foreground hover:text-foreground"
              )}
            >
              <Icon className="h-3.5 w-3.5" />
              <span>{tab.label}</span>
            </button>
          );
        })}
      </div>

      <div className="flex-1 overflow-y-auto">
        {selectedTarget === "section" && (
          <SectionInspectorPanel
            section={selectedSection}
            pages={website?.pages || []}
            businessId={website?.business_id}
            websiteId={website?.website_id}
            onUpdateSection={onUpdateSection}
          />
        )}

        {selectedTarget === "page" && (
          <PageInspectorPanel
            page={selectedPage}
            allPages={website?.pages || []}
            navigation={website?.navigation}
            onUpdatePage={onUpdatePage}
            onUpdateNavigation={onUpdateNavigation}
            onDeletePage={onDeletePage}
          />
        )}

        {selectedTarget === "theme" && (
          <ThemeEditorPanel
            theme={website?.theme}
            onUpdateTheme={onUpdateTheme}
            onResetTheme={onResetTheme}
          />
        )}

        {selectedTarget === "history" && (
          <VersionHistoryPanel
            websiteId={website?.website_id}
            versions={versions}
            isSaving={saveStatus === "saving"}
            onRestore={onRestoreVersion}
          />
        )}
      </div>
    </div>
  );
}
