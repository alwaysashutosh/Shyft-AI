import { Check } from "lucide-react";

import { InlineEditableText } from "@/components/website/renderer/InlineEditableText";
import { useRendererEditor } from "@/components/website/renderer/useRendererEditor";
import { SectionShell } from "@/components/website/sections/SectionShell";
import { useWebsiteTheme } from "@/components/website/theme/useWebsiteTheme";

/**
 * Key differentiators renderer supporting Track B1 variants:
 * icon_grid (default), alternating_rows, editorial_columns.
 */
export function FeaturesSection({ section }) {
  const { theme, getCardStyles } = useWebsiteTheme();
  const editor = useRendererEditor();
  const { palette } = theme;
  const items = Array.isArray(section?.content?.items) ? section.content.items : [];
  const variant = section?.layout?.variant || "icon_grid";

  if (items.length === 0 && !editor?.isEditing) return null;

  const updateTitle = (idx, val) => {
    const next = items.map((it, i) => (i === idx ? { ...it, title: val } : it));
    editor?.onUpdateSection?.(
      section.section_id,
      { content: { items: next } },
      `section:${section.section_id}:feature:${idx}`
    );
  };

  return (
    <SectionShell section={section} title={section?.title} subtitle={section?.subtitle}>
      {/* Variant 1: Alternating Rows */}
      {variant === "alternating_rows" && (
        <div className="space-y-3">
          {items.map((item, idx) => (
            <div
              key={`${item.title || "feat"}-${idx}`}
              className="site-card-interactive flex flex-col gap-3 p-5 @md:flex-row @md:items-center @md:justify-between"
              style={{
                ...getCardStyles(),
                backgroundColor: idx % 2 === 0 ? palette.surface : palette.secondary,
              }}
            >
              <div className="flex items-start gap-4">
                <span
                  className="font-mono text-xs font-semibold"
                  style={{ color: palette.accent }}
                >
                  {String(idx + 1).padStart(2, "0")}
                </span>
                <div className="space-y-1">
                  <h3
                    className="text-sm font-semibold leading-snug @sm:text-base"
                    style={{ fontFamily: "var(--site-font-heading)" }}
                  >
                    <InlineEditableText
                      value={item.title}
                      onCommit={(val) => updateTitle(idx, val)}
                    />
                  </h3>
                  {item.description && (
                    <p className="max-w-2xl text-xs leading-relaxed @sm:text-sm" style={{ color: palette.text_secondary }}>
                      {item.description}
                    </p>
                  )}
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Variant 2: Editorial Columns */}
      {variant === "editorial_columns" && (
        <div className="grid gap-6 @sm:grid-cols-2 @lg:grid-cols-3">
          {items.map((item, idx) => (
            <div
              key={`${item.title || "feat"}-${idx}`}
              className="space-y-2.5 border-t-2 pt-4"
              style={{ borderColor: palette.primary }}
            >
              <span className="text-[11px] font-semibold uppercase tracking-[0.14em]" style={{ color: palette.accent }}>
                {String(idx + 1).padStart(2, "0")}
              </span>
              <h3
                className="text-base font-semibold leading-snug"
                style={{ fontFamily: "var(--site-font-heading)" }}
              >
                <InlineEditableText
                  value={item.title}
                  onCommit={(val) => updateTitle(idx, val)}
                />
              </h3>
              {item.description && (
                <p className="text-xs leading-relaxed @sm:text-sm" style={{ color: palette.text_secondary }}>
                  {item.description}
                </p>
              )}
            </div>
          ))}
        </div>
      )}

      {/* Variant 3: Icon Grid (default) */}
      {variant !== "alternating_rows" && variant !== "editorial_columns" && (
        <div className="grid gap-4 @sm:grid-cols-2 @lg:grid-cols-3">
          {items.map((item, idx) => (
            <div
              key={`${item.title || "feat"}-${idx}`}
              className="site-card-interactive flex items-start gap-3.5 p-5"
              style={getCardStyles()}
            >
              <div
                className="flex h-8 w-8 shrink-0 items-center justify-center"
                style={{
                  backgroundColor: palette.secondary,
                  color: palette.primary,
                  borderRadius: "var(--site-radius)",
                }}
              >
                <Check className="h-4 w-4" />
              </div>
              <div className="space-y-1">
                <h3
                  className="text-sm font-semibold leading-snug"
                  style={{ fontFamily: "var(--site-font-heading)" }}
                >
                  <InlineEditableText
                    value={item.title}
                    onCommit={(val) => updateTitle(idx, val)}
                  />
                </h3>
                {item.description && (
                  <p className="text-xs leading-relaxed" style={{ color: palette.text_secondary }}>
                    {item.description}
                  </p>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </SectionShell>
  );
}
