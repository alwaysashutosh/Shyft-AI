import { getSectionComponent } from "@/components/website/renderer/sectionRegistry";
import { useRendererEditor } from "@/components/website/renderer/useRendererEditor";
import { SECTION_FRIENDLY_LABELS } from "@/utils/editorDefaults";

/**
 * Resolves a single section from the controlled registry and renders it safely.
 * Adds selection highlighting when rendered inside the Visual Website Editor.
 */
export function SectionRenderer({ section, navigation, onNavigate }) {
  const editor = useRendererEditor();

  if (!section || section.visibility === false) {
    return null;
  }

  const SectionComponent = getSectionComponent(section.type);
  if (!SectionComponent) {
    return null;
  }

  if (!editor?.isEditing) {
    return (
      <SectionComponent
        section={section}
        navigation={navigation}
        onNavigate={onNavigate}
      />
    );
  }

  const isSelected = editor.selectedSectionId === section.section_id;
  const friendlyType = SECTION_FRIENDLY_LABELS[section.type] || section.type;

  return (
    <div
      role="region"
      aria-label={`${friendlyType} section`}
      data-editor-section-id={section.section_id}
      onClick={(e) => {
        e.stopPropagation();
        editor.onSelectSection?.(section.section_id);
      }}
      className={`group relative cursor-pointer transition-all ${
        isSelected
          ? "ring-2 ring-inset ring-primary"
          : "hover:ring-1 hover:ring-inset hover:ring-primary/50"
      }`}
    >
      <div
        className={`pointer-events-none absolute top-2 right-3 z-10 rounded-md px-2 py-0.5 text-[11px] font-medium shadow-2xs transition-opacity ${
          isSelected
            ? "bg-primary text-primary-foreground opacity-100"
            : "bg-foreground/80 text-background opacity-0 group-hover:opacity-100"
        }`}
      >
        {friendlyType}
      </div>

      <SectionComponent
        section={section}
        navigation={navigation}
        onNavigate={onNavigate}
      />
    </div>
  );
}
