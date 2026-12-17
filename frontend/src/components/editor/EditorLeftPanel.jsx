import { useState } from "react";
import {
  ArrowDown,
  ArrowUp,
  Copy,
  Eye,
  EyeOff,
  FileText,
  GripVertical,
  Plus,
  Settings2,
  Trash2,
} from "lucide-react";

import { Button } from "@/components/ui/button";
import { cn } from "@/utils/cn";
import { PAGE_TEMPLATE_OPTIONS, SECTION_FRIENDLY_LABELS } from "@/utils/editorDefaults";

/**
 * Left editor panel: page switcher/creator and drag-and-drop section manager.
 */
export function EditorLeftPanel({
  pages,
  selectedPage,
  selectedSectionId,
  availableSectionTypes,
  onSelectPage,
  onAddPage,
  onOpenPageSettings,
  onSelectSection,
  onAddSection,
  onDuplicateSection,
  onDeleteSection,
  onToggleVisibility,
  onReorderSections,
}) {
  const [showAddPage, setShowAddPage] = useState(false);
  const [showAddSection, setShowAddSection] = useState(false);
  const [confirmDeleteId, setConfirmDeleteId] = useState(null);
  const [dragIndex, setDragIndex] = useState(null);
  const [dragOverIndex, setDragOverIndex] = useState(null);

  const sections = [...(selectedPage?.sections || [])].sort(
    (a, b) => (a.ordering ?? 0) - (b.ordering ?? 0)
  );

  const handleDrop = (targetIndex) => {
    if (dragIndex !== null && dragIndex !== targetIndex) {
      onReorderSections(dragIndex, targetIndex);
    }
    setDragIndex(null);
    setDragOverIndex(null);
  };

  return (
    <div className="flex h-full flex-col gap-5 overflow-y-auto p-4">
      {/* Pages Management */}
      <div className="space-y-2.5">
        <div className="flex items-center justify-between">
          <h2 className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
            Pages
          </h2>
          <Button
            type="button"
            variant="ghost"
            size="sm"
            className="h-7 px-2 text-xs"
            onClick={() => setShowAddPage((prev) => !prev)}
          >
            <Plus className="h-3.5 w-3.5" />
            Add page
          </Button>
        </div>

        {showAddPage && (
          <div className="space-y-1.5 rounded-xl border bg-background p-2.5">
            <p className="px-1 text-[11px] font-medium text-muted-foreground">
              Choose a page type:
            </p>
            <div className="grid grid-cols-2 gap-1.5">
              {PAGE_TEMPLATE_OPTIONS.map((tpl) => (
                <button
                  key={tpl.page_type}
                  type="button"
                  onClick={() => {
                    onAddPage(tpl);
                    setShowAddPage(false);
                  }}
                  className="cursor-pointer rounded-lg border bg-card px-2.5 py-1.5 text-left text-xs font-medium hover:border-primary/50 hover:bg-secondary/40"
                >
                  {tpl.title}
                </button>
              ))}
            </div>
          </div>
        )}

        <div className="space-y-1">
          {pages.map((page) => {
            const active = page.page_id === selectedPage?.page_id;
            return (
              <div
                key={page.page_id}
                className={cn(
                  "flex items-center justify-between rounded-lg border px-2.5 py-2 text-xs transition-colors",
                  active
                    ? "border-primary bg-primary/[0.06] font-semibold text-foreground"
                    : "border-transparent bg-background hover:border-border"
                )}
              >
                <button
                  type="button"
                  onClick={() => onSelectPage(page.page_id)}
                  className="flex min-w-0 flex-1 cursor-pointer items-center gap-2 text-left"
                >
                  <FileText className="h-3.5 w-3.5 shrink-0 text-primary" />
                  <span className="truncate">{page.title}</span>
                  <span className="truncate text-[10px] font-normal text-muted-foreground">
                    {page.slug}
                  </span>
                </button>
                {active && (
                  <button
                    type="button"
                    title="Edit page settings"
                    aria-label="Edit page settings"
                    onClick={onOpenPageSettings}
                    className="ml-1 cursor-pointer rounded p-1 text-muted-foreground hover:bg-secondary hover:text-foreground"
                  >
                    <Settings2 className="h-3.5 w-3.5" />
                  </button>
                )}
              </div>
            );
          })}
        </div>
      </div>

      {/* Sections Management */}
      <div className="space-y-2.5 border-t pt-4">
        <div className="flex items-center justify-between">
          <h2 className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
            Sections ({sections.length})
          </h2>
          <Button
            type="button"
            variant="ghost"
            size="sm"
            className="h-7 px-2 text-xs"
            onClick={() => setShowAddSection((prev) => !prev)}
          >
            <Plus className="h-3.5 w-3.5" />
            Add section
          </Button>
        </div>

        {showAddSection && (
          <div className="max-h-64 space-y-1.5 overflow-y-auto rounded-xl border bg-background p-2.5">
            <p className="px-1 text-[11px] font-medium text-muted-foreground">
              Add an approved section:
            </p>
            {availableSectionTypes.map((opt) => (
              <button
                key={opt.type}
                type="button"
                onClick={() => {
                  onAddSection(opt.type);
                  setShowAddSection(false);
                }}
                className="block w-full cursor-pointer rounded-lg border bg-card px-2.5 py-2 text-left transition-colors hover:border-primary/50 hover:bg-secondary/40"
              >
                <p className="text-xs font-semibold text-foreground">{opt.label}</p>
                <p className="text-[11px] text-muted-foreground">{opt.description}</p>
              </button>
            ))}
          </div>
        )}

        <div className="space-y-1.5">
          {sections.map((section, index) => {
            const isSelected = section.section_id === selectedSectionId;
            const isHidden = section.visibility === false;
            const friendlyType = SECTION_FRIENDLY_LABELS[section.type] || section.type;
            const isDeleting = confirmDeleteId === section.section_id;

            return (
              <div
                key={section.section_id}
                draggable
                onDragStart={() => setDragIndex(index)}
                onDragOver={(e) => {
                  e.preventDefault();
                  setDragOverIndex(index);
                }}
                onDragLeave={() => setDragOverIndex(null)}
                onDrop={() => handleDrop(index)}
                onDragEnd={() => {
                  setDragIndex(null);
                  setDragOverIndex(null);
                }}
                className={cn(
                  "rounded-lg border p-2 transition-colors",
                  isSelected
                    ? "border-primary bg-primary/[0.06]"
                    : "border-border bg-card hover:border-primary/40",
                  dragOverIndex === index && "ring-2 ring-primary/40",
                  isHidden && "opacity-65"
                )}
              >
                <div className="flex items-center gap-1.5">
                  <span
                    className="cursor-grab text-muted-foreground"
                    title="Drag to reorder"
                  >
                    <GripVertical className="h-3.5 w-3.5" />
                  </span>

                  <button
                    type="button"
                    onClick={() => onSelectSection(section.section_id)}
                    className="min-w-0 flex-1 cursor-pointer text-left"
                  >
                    <p className="truncate text-xs font-semibold text-foreground">
                      {section.title || friendlyType}
                    </p>
                    <p className="truncate text-[10px] text-muted-foreground">
                      {friendlyType}
                      {isHidden ? " · Hidden" : ""}
                    </p>
                  </button>

                  <div className="flex items-center gap-0.5">
                    <button
                      type="button"
                      title="Move up"
                      aria-label="Move section up"
                      disabled={index === 0}
                      onClick={() => onReorderSections(index, index - 1)}
                      className="cursor-pointer rounded p-1 text-muted-foreground hover:bg-secondary disabled:opacity-30"
                    >
                      <ArrowUp className="h-3 w-3" />
                    </button>
                    <button
                      type="button"
                      title="Move down"
                      aria-label="Move section down"
                      disabled={index === sections.length - 1}
                      onClick={() => onReorderSections(index, index + 1)}
                      className="cursor-pointer rounded p-1 text-muted-foreground hover:bg-secondary disabled:opacity-30"
                    >
                      <ArrowDown className="h-3 w-3" />
                    </button>
                    <button
                      type="button"
                      title={isHidden ? "Show section" : "Hide section"}
                      aria-label={isHidden ? "Show section" : "Hide section"}
                      onClick={() => onToggleVisibility(section.section_id)}
                      className="cursor-pointer rounded p-1 text-muted-foreground hover:bg-secondary"
                    >
                      {isHidden ? <EyeOff className="h-3 w-3" /> : <Eye className="h-3 w-3" />}
                    </button>
                    <button
                      type="button"
                      title="Duplicate section"
                      aria-label="Duplicate section"
                      onClick={() => onDuplicateSection(section.section_id)}
                      className="cursor-pointer rounded p-1 text-muted-foreground hover:bg-secondary"
                    >
                      <Copy className="h-3 w-3" />
                    </button>
                    <button
                      type="button"
                      title="Delete section"
                      aria-label="Delete section"
                      onClick={() =>
                        setConfirmDeleteId(isDeleting ? null : section.section_id)
                      }
                      className="cursor-pointer rounded p-1 text-muted-foreground hover:bg-destructive/10 hover:text-destructive"
                    >
                      <Trash2 className="h-3 w-3" />
                    </button>
                  </div>
                </div>

                {isDeleting && (
                  <div className="mt-2 flex items-center justify-between gap-2 rounded-md border border-destructive/30 bg-destructive/5 px-2.5 py-1.5 text-[11px]">
                    <span className="font-medium text-destructive">Delete this section?</span>
                    <div className="flex gap-1.5">
                      <button
                        type="button"
                        onClick={() => setConfirmDeleteId(null)}
                        className="cursor-pointer rounded px-2 py-0.5 text-muted-foreground hover:bg-secondary"
                      >
                        Cancel
                      </button>
                      <button
                        type="button"
                        onClick={() => {
                          onDeleteSection(section.section_id);
                          setConfirmDeleteId(null);
                        }}
                        className="cursor-pointer rounded bg-destructive px-2 py-0.5 font-medium text-destructive-foreground"
                      >
                        Delete
                      </button>
                    </div>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
