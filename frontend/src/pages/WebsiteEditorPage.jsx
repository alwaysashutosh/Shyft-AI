import { useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { AlertTriangle, RefreshCw } from "lucide-react";

import { ErrorAlert } from "@/components/common/ErrorAlert";
import { LoadingState } from "@/components/common/LoadingState";
import { EditorLeftPanel } from "@/components/editor/EditorLeftPanel";
import { EditorRightPanel } from "@/components/editor/EditorRightPanel";
import { EditorToolbar } from "@/components/editor/EditorToolbar";
import { PublishSiteModal } from "@/components/publishing/PublishSiteModal";
import { Button } from "@/components/ui/button";
import { WebsiteRenderer } from "@/components/website/renderer/WebsiteRenderer";
import { useWebsiteEditor } from "@/hooks/useWebsiteEditor";
import { cn } from "@/utils/cn";

const VIEWPORT_WIDTHS = {
  desktop: "max-w-[1280px] w-full",
  tablet: "max-w-[768px] w-full",
  mobile: "max-w-[390px] w-full",
};

export function WebsiteEditorPage() {
  const { websiteId } = useParams();
  const navigate = useNavigate();
  const {
    state,
    dispatch,
    selectedPage,
    selectedSection,
    loadEditor,
    saveChanges,
    restoreVersion,
  } = useWebsiteEditor(websiteId);

  const [mobilePane, setMobilePane] = useState("canvas"); // "structure" | "canvas" | "inspector"
  const [pendingNavigationTarget, setPendingNavigationTarget] = useState(null);
  const [isPublishModalOpen, setIsPublishModalOpen] = useState(false);

  if (state.isLoading) {
    return (
      <div className="mx-auto max-w-2xl p-8">
        <LoadingState message="Loading Visual Website Editor..." />
      </div>
    );
  }

  if (state.loadError || !state.website) {
    return (
      <div className="mx-auto max-w-2xl p-8">
        <ErrorAlert
          title="Unable to open editor"
          message={state.loadError || "Website specification could not be loaded."}
          onRetry={loadEditor}
        />
      </div>
    );
  }

  const requestLeave = (targetUrl) => {
    if (state.isDirty) {
      setPendingNavigationTarget(targetUrl);
    } else {
      navigate(targetUrl);
    }
  };

  const editorConfig = {
    isEditing: true,
    selectedSectionId: state.selectedSectionId,
    onSelectSection: (sectionId) => dispatch({ type: "SELECT_SECTION", sectionId }),
    onUpdateSection: (sectionId, patch, groupKey) =>
      dispatch({
        type: "UPDATE_SECTION_FIELDS",
        sectionId,
        ...patch,
        groupKey,
      }),
  };

  return (
    <div className="flex h-screen flex-col overflow-hidden bg-muted/40">
      <EditorToolbar
        website={state.website}
        viewportMode={state.viewportMode}
        isDirty={state.isDirty}
        saveStatus={state.saveStatus}
        canUndo={state.undoStack.length > 0}
        canRedo={state.redoStack.length > 0}
        undidPastSave={state.undidPastSave}
        onExit={() => requestLeave(`/website-draft/${encodeURIComponent(websiteId)}`)}
        onViewportChange={(mode) => dispatch({ type: "SET_VIEWPORT", mode })}
        onUndo={() => dispatch({ type: "UNDO" })}
        onRedo={() => dispatch({ type: "REDO" })}
        onSave={() => saveChanges({ saveSource: "manual_save" })}
        onOpenHistory={() => {
          dispatch({ type: "SET_TARGET", target: "history" });
          setMobilePane("inspector");
        }}
        onOpenPreview={() => requestLeave(`/website-preview/${encodeURIComponent(websiteId)}`)}
        onOpenPublish={() => setIsPublishModalOpen(true)}
      />

      {/* Save Error or Concurrency Conflict Banner */}
      {state.saveStatus === "error" && state.saveError && (
        <div className="border-b bg-background px-4 py-2.5">
          <ErrorAlert
            title="Could not save changes"
            message={state.saveError}
            onRetry={() => saveChanges({ saveSource: "manual_save" })}
          />
        </div>
      )}

      {state.saveStatus === "conflict" && (
        <div
          role="alert"
          className="flex flex-wrap items-center justify-between gap-3 border-b border-amber-300 bg-amber-50 px-4 py-2.5 text-xs text-amber-950"
        >
          <div className="flex items-center gap-2">
            <AlertTriangle className="h-4 w-4 shrink-0 text-amber-700" />
            <span>{state.saveError}</span>
          </div>
          <div className="flex items-center gap-2">
            <Button type="button" variant="outline" size="sm" onClick={loadEditor}>
              <RefreshCw className="h-3.5 w-3.5" />
              Reload latest
            </Button>
            {state.conflictLatestVersion && (
              <Button
                type="button"
                size="sm"
                onClick={() =>
                  saveChanges({
                    saveSource: "manual_save",
                    changeSummary: "Resolved version conflict with editor changes",
                    overrideExpectedVersion: state.conflictLatestVersion,
                  })
                }
              >
                Save my edits as v{state.conflictLatestVersion + 1}
              </Button>
            )}
          </div>
        </div>
      )}

      {/* Mobile / Tablet Pane Switcher */}
      <div className="grid grid-cols-3 border-b bg-background p-1 lg:hidden">
        {[
          { id: "structure", label: "Pages & Sections" },
          { id: "canvas", label: "Canvas" },
          { id: "inspector", label: "Customize" },
        ].map((tab) => (
          <button
            key={tab.id}
            type="button"
            onClick={() => setMobilePane(tab.id)}
            className={cn(
              "cursor-pointer rounded-md py-1.5 text-xs font-medium",
              mobilePane === tab.id
                ? "bg-primary text-primary-foreground"
                : "text-muted-foreground"
            )}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Three-Panel Editor Body */}
      <div className="flex min-h-0 flex-1 overflow-hidden">
        {/* Left Panel */}
        <aside
          className={cn(
            "w-full shrink-0 border-r bg-card lg:block lg:w-72",
            mobilePane === "structure" ? "block" : "hidden"
          )}
        >
          <EditorLeftPanel
            pages={state.website.pages || []}
            selectedPage={selectedPage}
            selectedSectionId={state.selectedSectionId}
            availableSectionTypes={state.availableSectionTypes}
            onSelectPage={(pageId) => dispatch({ type: "SELECT_PAGE", pageId })}
            onAddPage={(template) => dispatch({ type: "ADD_PAGE", template })}
            onOpenPageSettings={() => {
              dispatch({ type: "SET_TARGET", target: "page" });
              setMobilePane("inspector");
            }}
            onSelectSection={(sectionId) => {
              dispatch({ type: "SELECT_SECTION", sectionId });
              setMobilePane("inspector");
            }}
            onAddSection={(sectionType) =>
              dispatch({ type: "ADD_SECTION", sectionType })
            }
            onDuplicateSection={(sectionId) =>
              dispatch({ type: "DUPLICATE_SECTION", sectionId })
            }
            onDeleteSection={(sectionId) =>
              dispatch({ type: "DELETE_SECTION", sectionId })
            }
            onToggleVisibility={(sectionId) =>
              dispatch({ type: "TOGGLE_SECTION_VISIBILITY", sectionId })
            }
            onReorderSections={(fromIndex, toIndex) =>
              dispatch({ type: "REORDER_SECTIONS", fromIndex, toIndex })
            }
          />
        </aside>

        {/* Center Canvas */}
        <main
          className={cn(
            "flex-1 overflow-auto bg-[#E8E4DA] p-4 sm:p-6 lg:block",
            mobilePane === "canvas" ? "block" : "hidden"
          )}
        >
          <div className="flex justify-center">
            <div
              className={cn(
                "overflow-hidden rounded-xl border bg-card shadow-lg transition-all duration-300",
                VIEWPORT_WIDTHS[state.viewportMode] || VIEWPORT_WIDTHS.desktop
              )}
            >
              <div className="flex items-center justify-between border-b bg-muted/70 px-4 py-2 text-[11px] text-muted-foreground">
                <span>
                  Editing: <strong className="text-foreground">{selectedPage?.title}</strong> (
                  {selectedPage?.slug})
                </span>
                <span>Click any section or text to edit</span>
              </div>

              <WebsiteRenderer
                website={state.website}
                activeSlug={selectedPage?.slug || "/"}
                onNavigate={(slug) => dispatch({ type: "SELECT_PAGE_BY_SLUG", slug })}
                editorConfig={editorConfig}
              />
            </div>
          </div>
        </main>

        {/* Right Contextual Inspector */}
        <aside
          className={cn(
            "w-full shrink-0 border-l bg-card lg:block lg:w-88",
            mobilePane === "inspector" ? "block" : "hidden"
          )}
        >
          <EditorRightPanel
            selectedTarget={state.selectedTarget}
            onSelectTarget={(target) => dispatch({ type: "SET_TARGET", target })}
            website={state.website}
            selectedPage={selectedPage}
            selectedSection={selectedSection}
            versions={state.versions}
            saveStatus={state.saveStatus}
            onUpdateSection={(sectionId, patch, groupKey) =>
              dispatch({
                type: "UPDATE_SECTION_FIELDS",
                sectionId,
                ...patch,
                groupKey,
              })
            }
            onUpdatePage={(pageId, fields, groupKey) =>
              dispatch({ type: "UPDATE_PAGE_META", pageId, fields, groupKey })
            }
            onUpdateNavigation={(fields, groupKey) =>
              dispatch({ type: "UPDATE_NAVIGATION", fields, groupKey })
            }
            onDeletePage={(pageId) => dispatch({ type: "DELETE_PAGE", pageId })}
            onUpdateTheme={(patch, groupKey) =>
              dispatch({ type: "UPDATE_THEME", ...patch, groupKey })
            }
            onResetTheme={() => dispatch({ type: "RESET_THEME" })}
            onRestoreVersion={restoreVersion}
          />
        </aside>
      </div>

      {/* Unsaved Changes Guard Modal */}
      {pendingNavigationTarget && (
        <div
          role="dialog"
          aria-modal="true"
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4"
        >
          <div className="w-full max-w-md space-y-4 rounded-2xl border bg-card p-6 shadow-xl">
            <h3 className="font-serif text-lg font-medium text-foreground">
              You have unsaved changes
            </h3>
            <p className="text-sm text-muted-foreground">
              Save your latest edits before leaving, or discard them and keep your previously saved version.
            </p>
            <div className="flex flex-wrap justify-end gap-2 pt-2">
              <Button
                type="button"
                variant="ghost"
                size="sm"
                onClick={() => setPendingNavigationTarget(null)}
              >
                Stay in editor
              </Button>
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={() => {
                  const target = pendingNavigationTarget;
                  setPendingNavigationTarget(null);
                  navigate(target);
                }}
              >
                Discard &amp; leave
              </Button>
              <Button
                type="button"
                size="sm"
                onClick={async () => {
                  const target = pendingNavigationTarget;
                  await saveChanges({ saveSource: "manual_save" });
                  setPendingNavigationTarget(null);
                  navigate(target);
                }}
              >
                Save &amp; leave
              </Button>
            </div>
          </div>
        </div>
      )}

      <PublishSiteModal
        isOpen={isPublishModalOpen}
        websiteId={websiteId}
        hasUnsavedEditorChanges={state.isDirty}
        onClose={() => setIsPublishModalOpen(false)}
      />
    </div>
  );
}
