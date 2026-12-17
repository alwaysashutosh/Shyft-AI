import { ArrowRight, CheckCircle2 } from "lucide-react";

import { InlineEditableText } from "@/components/website/renderer/InlineEditableText";
import { useRendererEditor } from "@/components/website/renderer/useRendererEditor";
import { SectionShell } from "@/components/website/sections/SectionShell";
import { SiteImageFrame } from "@/components/website/sections/SiteImageFrame";
import { sanitizeSiteUrl } from "@/components/website/theme/themeUtils";
import { useWebsiteTheme } from "@/components/website/theme/useWebsiteTheme";

function resolveHeroComposition(section, theme) {
  const variant = section?.layout?.variant;
  if (
    variant === "split_editorial" ||
    variant === "layered_depth" ||
    variant === "centered_statement" ||
    variant === "asymmetric_showcase" ||
    variant === "minimal_typographic"
  ) {
    return variant;
  }
  if (theme?.hero_composition) return theme.hero_composition;
  if (variant === "split") return "split_editorial";
  if (variant === "centered") return "centered_statement";
  return "split_editorial";
}

export function HeroSection({ section, onNavigate }) {
  const { theme, getButtonStyles, getCardStyles } = useWebsiteTheme();
  const editor = useRendererEditor();
  const { palette } = theme;
  const content = section?.content || {};

  const headline = content.headline || section?.title;
  const subheadline = content.subheadline || section?.subtitle;
  const primaryLabel = content.primary_cta_label;
  const primaryTarget = content.primary_cta_target || "/contact";
  const secondaryLabel = content.secondary_cta_label;
  const secondaryTarget = content.secondary_cta_target || "/about";
  const highlights = Array.isArray(content.highlights) ? content.highlights : [];
  const safeImageUrl = sanitizeSiteUrl(content.image_url, null);

  if (!headline && !subheadline) return null;

  const composition = resolveHeroComposition(section, theme);
  const showVisualSlot = Boolean(safeImageUrl || editor?.isEditing);
  const isCentered = composition === "centered_statement";

  const copyBlock = (alignCenter = false) => (
    <div className={`space-y-5 ${alignCenter ? "mx-auto max-w-3xl text-center" : ""}`}>
      {theme.design_direction_label && (
        <span
          className="inline-flex items-center px-3 py-1 text-[11px] font-semibold uppercase tracking-[0.14em]"
          style={{
            backgroundColor: palette.secondary,
            color: palette.primary,
            borderRadius: "var(--site-btn-radius)",
            border: `1px solid ${palette.border}`,
          }}
        >
          {section?.subtitle && content.subheadline && section.subtitle !== content.subheadline
            ? section.subtitle
            : theme.design_direction_label}
        </span>
      )}

      {headline && (
        <h1
          className="font-semibold leading-[1.09]"
          style={{
            fontFamily: "var(--site-font-heading)",
            fontSize:
              composition === "minimal_typographic"
                ? "clamp(2.25rem, 5vw, calc(var(--site-text-h1) * 1.12))"
                : "clamp(2rem, 4.4vw, var(--site-text-h1))",
            letterSpacing: "var(--site-heading-tracking)",
            color: palette.text_primary,
          }}
        >
          <InlineEditableText
            value={headline}
            onCommit={(val) =>
              editor?.onUpdateSection?.(
                section.section_id,
                { content: { headline: val } },
                `section:${section.section_id}:headline`
              )
            }
          />
        </h1>
      )}

      {subheadline && (
        <p
          className={`text-base leading-relaxed @sm:text-lg ${
            alignCenter ? "mx-auto max-w-2xl" : "max-w-xl"
          }`}
          style={{ color: palette.text_secondary }}
        >
          <InlineEditableText
            value={subheadline}
            multiline
            onCommit={(val) =>
              editor?.onUpdateSection?.(
                section.section_id,
                { content: { subheadline: val } },
                `section:${section.section_id}:subheadline`
              )
            }
          />
        </p>
      )}

      {(primaryLabel || secondaryLabel) && (
        <div
          className={`flex flex-wrap gap-3 pt-2 ${
            alignCenter ? "justify-center" : "justify-start"
          }`}
        >
          {primaryLabel && (
            <button
              type="button"
              onClick={() => {
                if (!editor?.isEditing) onNavigate?.(primaryTarget);
              }}
              className="site-btn-interactive inline-flex cursor-pointer items-center gap-2 px-5 py-2.5 text-sm font-semibold hover:opacity-90"
              style={getButtonStyles("primary")}
            >
              <InlineEditableText
                value={primaryLabel}
                onCommit={(val) =>
                  editor?.onUpdateSection?.(
                    section.section_id,
                    { content: { primary_cta_label: val } },
                    `section:${section.section_id}:primary_cta_label`
                  )
                }
              />
              <ArrowRight className="h-4 w-4" />
            </button>
          )}

          {secondaryLabel && (
            <button
              type="button"
              onClick={() => {
                if (!editor?.isEditing) onNavigate?.(secondaryTarget);
              }}
              className="site-btn-interactive inline-flex cursor-pointer items-center gap-2 px-5 py-2.5 text-sm font-medium hover:opacity-85"
              style={getButtonStyles("secondary")}
            >
              <InlineEditableText
                value={secondaryLabel}
                onCommit={(val) =>
                  editor?.onUpdateSection?.(
                    section.section_id,
                    { content: { secondary_cta_label: val } },
                    `section:${section.section_id}:secondary_cta_label`
                  )
                }
              />
            </button>
          )}
        </div>
      )}

      {highlights.length > 0 && (
        <div
          className={`flex flex-wrap gap-x-5 gap-y-2 pt-2 text-xs ${
            alignCenter ? "justify-center" : "justify-start"
          }`}
          style={{ color: palette.text_secondary }}
        >
          {highlights.map((item, idx) => (
            <span key={`${item}-${idx}`} className="inline-flex items-center gap-1.5">
              <CheckCircle2 className="h-3.5 w-3.5 shrink-0" style={{ color: palette.primary }} />
              <span>{item}</span>
            </span>
          ))}
        </div>
      )}
    </div>
  );

  // Composition 1: Minimal Typographic
  if (composition === "minimal_typographic") {
    return (
      <SectionShell section={section} hideHeader>
        <div
          className="space-y-8 border-t pt-6"
          style={{ borderColor: palette.border }}
        >
          <div className={showVisualSlot ? "grid items-end gap-8 @lg:grid-cols-12" : ""}>
            <div className={showVisualSlot ? "@lg:col-span-8" : "max-w-4xl"}>{copyBlock(false)}</div>
            {showVisualSlot && (
              <div className="@lg:col-span-4">
                <SiteImageFrame
                  src={safeImageUrl}
                  alt={headline || "Business highlight"}
                  aspectClass="aspect-[4/3]"
                  showPlaceholder={Boolean(editor?.isEditing)}
                  placeholderLabel="Optional compact visual"
                />
              </div>
            )}
          </div>
        </div>
      </SectionShell>
    );
  }

  // Composition 2: Centered Statement
  if (isCentered) {
    return (
      <SectionShell section={section} hideHeader>
        <div className="space-y-8">
          {copyBlock(true)}
          {showVisualSlot && (
            <div className="mx-auto max-w-4xl">
              <SiteImageFrame
                src={safeImageUrl}
                alt={headline || "Business hero showcase"}
                aspectClass="aspect-[16/9]"
                showPlaceholder={Boolean(editor?.isEditing)}
                placeholderLabel="Upload panoramic hero photo in inspector"
              />
            </div>
          )}
        </div>
      </SectionShell>
    );
  }

  // Composition 3: Asymmetric Showcase (visual weighted left, framed typographic panel right)
  if (composition === "asymmetric_showcase") {
    return (
      <SectionShell section={section} hideHeader>
        <div className="grid items-center gap-6 @lg:grid-cols-12">
          {showVisualSlot ? (
            <div className="@lg:col-span-7">
              <SiteImageFrame
                src={safeImageUrl}
                alt={headline || "Business showcase"}
                aspectClass="aspect-[16/10]"
                showPlaceholder={Boolean(editor?.isEditing)}
                placeholderLabel="Upload hero showcase photo"
              />
            </div>
          ) : null}
          <div
            className={`${showVisualSlot ? "@lg:col-span-5 p-6 @sm:p-8" : "@lg:col-span-12 p-6 @sm:p-10"}`}
            style={getCardStyles()}
          >
            {copyBlock(false)}
          </div>
        </div>
      </SectionShell>
    );
  }

  // Composition 4: Layered Depth (overlapping surface backplate + elevated frame)
  if (composition === "layered_depth") {
    return (
      <SectionShell section={section} hideHeader>
        <div className="grid items-center gap-10 @lg:grid-cols-12">
          <div className={showVisualSlot ? "@lg:col-span-6" : "@lg:col-span-10"}>
            {copyBlock(false)}
          </div>
          {showVisualSlot ? (
            <div className="relative @lg:col-span-6">
              <div
                aria-hidden="true"
                className="absolute -inset-2 translate-x-3 translate-y-3 opacity-80"
                style={{
                  backgroundColor: palette.secondary,
                  border: `1px solid ${palette.border}`,
                  borderRadius: "var(--site-radius)",
                }}
              />
              <div className="relative shadow-lg" style={{ borderRadius: "var(--site-radius)" }}>
                <SiteImageFrame
                  src={safeImageUrl}
                  alt={headline || "Business highlight"}
                  aspectClass="aspect-[16/10]"
                  showPlaceholder={Boolean(editor?.isEditing)}
                  placeholderLabel="Upload hero visual in inspector"
                />
              </div>
            </div>
          ) : highlights.length > 0 ? (
            <div className="@lg:col-span-12">
              <div className="grid gap-3 @sm:grid-cols-3">
                {highlights.slice(0, 3).map((item, idx) => (
                  <div key={idx} className="p-4 text-sm font-medium" style={getCardStyles()}>
                    {item}
                  </div>
                ))}
              </div>
            </div>
          ) : null}
        </div>
      </SectionShell>
    );
  }

  // Composition 5: Split Editorial (default & legacy split)
  return (
    <SectionShell section={section} hideHeader>
      <div
        className={`grid items-center gap-8 ${
          showVisualSlot ? "grid-cols-1 @lg:grid-cols-12" : "mx-auto max-w-3xl text-center"
        }`}
      >
        <div className={showVisualSlot ? "@lg:col-span-7" : ""}>
          {copyBlock(!showVisualSlot)}
        </div>

        {showVisualSlot && (
          <div className="@lg:col-span-5">
            <SiteImageFrame
              src={safeImageUrl}
              alt={headline || "Business highlight"}
              aspectClass="aspect-[4/3]"
              showPlaceholder={Boolean(editor?.isEditing)}
              placeholderLabel="Upload hero photo in inspector"
            />
          </div>
        )}
      </div>
    </SectionShell>
  );
}
