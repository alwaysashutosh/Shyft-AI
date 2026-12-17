import { ArrowRight } from "lucide-react";

import { InlineEditableText } from "@/components/website/renderer/InlineEditableText";
import { useRendererEditor } from "@/components/website/renderer/useRendererEditor";
import { SectionShell } from "@/components/website/sections/SectionShell";
import { useWebsiteTheme } from "@/components/website/theme/useWebsiteTheme";

/**
 * Call-to-action section supporting Track B1 variants:
 * banner (default), split_card, minimal_band.
 */
export function CTASection({ section, onNavigate }) {
  const { theme, getButtonStyles, getCardStyles } = useWebsiteTheme();
  const editor = useRendererEditor();
  const content = section?.content || {};
  const heading = content.heading || section?.title;
  const description = content.description || section?.subtitle;
  const buttonLabel = content.button_label;
  const buttonTarget = content.button_target || "/contact";
  const isPrimarySurface = section?.style?.surface === "primary" || section?.style?.surface === "accent";
  const variant = section?.layout?.variant || "banner";

  if (!heading && !buttonLabel) return null;

  const renderHeading = () =>
    heading && (
      <h2
        className="font-semibold leading-tight"
        style={{
          fontFamily: "var(--site-font-heading)",
          fontSize: "clamp(1.5rem, 3vw, var(--site-text-h2))",
          letterSpacing: "var(--site-heading-tracking)",
        }}
      >
        <InlineEditableText
          value={heading}
          onCommit={(val) =>
            editor?.onUpdateSection?.(
              section.section_id,
              { content: { heading: val }, title: val },
              `section:${section.section_id}:cta_heading`
            )
          }
        />
      </h2>
    );

  const renderDesc = () =>
    description && (
      <p
        className="text-sm leading-relaxed @sm:text-base"
        style={{
          color: isPrimarySurface
            ? theme.palette.text_on_primary
            : theme.palette.text_secondary,
          opacity: isPrimarySurface ? 0.92 : 1,
        }}
      >
        <InlineEditableText
          value={description}
          multiline
          onCommit={(val) =>
            editor?.onUpdateSection?.(
              section.section_id,
              { content: { description: val } },
              `section:${section.section_id}:cta_desc`
            )
          }
        />
      </p>
    );

  const renderBtn = () =>
    buttonLabel && (
      <button
        type="button"
        onClick={() => {
          if (!editor?.isEditing) onNavigate?.(buttonTarget);
        }}
        className="site-btn-interactive inline-flex shrink-0 cursor-pointer items-center gap-2 px-6 py-3 text-sm font-semibold hover:opacity-90"
        style={getButtonStyles(isPrimarySurface ? "onPrimary" : "primary")}
      >
        <InlineEditableText
          value={buttonLabel}
          onCommit={(val) =>
            editor?.onUpdateSection?.(
              section.section_id,
              { content: { button_label: val } },
              `section:${section.section_id}:cta_btn`
            )
          }
        />
        <ArrowRight className="h-4 w-4" />
      </button>
    );

  return (
    <SectionShell section={section} hideHeader>
      {variant === "split_card" ? (
        <div
          className="flex flex-col justify-between gap-6 p-7 @md:flex-row @md:items-center @md:p-9"
          style={
            isPrimarySurface
              ? { borderRadius: "var(--site-radius)", border: `1px solid ${theme.palette.border}` }
              : getCardStyles()
          }
        >
          <div className="max-w-xl space-y-2.5">
            {renderHeading()}
            {renderDesc()}
          </div>
          {renderBtn()}
        </div>
      ) : variant === "minimal_band" ? (
        <div
          className="flex flex-col justify-between gap-5 border-y py-8 @md:flex-row @md:items-center"
          style={{ borderColor: theme.palette.border }}
        >
          <div className="max-w-xl space-y-2">
            {renderHeading()}
            {renderDesc()}
          </div>
          {renderBtn()}
        </div>
      ) : (
        <div className="mx-auto max-w-2xl space-y-4 text-center">
          {renderHeading()}
          {renderDesc()}
          {buttonLabel && <div className="pt-2">{renderBtn()}</div>}
        </div>
      )}
    </SectionShell>
  );
}
