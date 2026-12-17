import { useEffect, useRef, useState } from "react";

import { InlineEditableText } from "@/components/website/renderer/InlineEditableText";
import { useRendererEditor } from "@/components/website/renderer/useRendererEditor";
import { useWebsiteTheme } from "@/components/website/theme/useWebsiteTheme";

const PADDING_MULTIPLIER = {
  compact: "0.65",
  normal: "1",
  spacious: "1.3",
};

/**
 * Shared responsive container, surface wrapper, and lightweight IntersectionObserver reveal.
 */
export function SectionShell({
  section,
  title,
  subtitle,
  hideHeader = false,
  onTitleCommit,
  onSubtitleCommit,
  children,
}) {
  const { theme } = useWebsiteTheme();
  const editor = useRendererEditor();
  const { palette } = theme;
  const surface = section?.style?.surface || "default";
  const padding = section?.layout?.padding || "normal";
  const alignCenter = section?.layout?.alignment === "center";
  const showDivider = Boolean(section?.style?.show_divider);

  const sectionRef = useRef(null);
  const [observedVisible, setObservedVisible] = useState(
    () => typeof window.IntersectionObserver !== "function"
  );
  const isVisible =
    observedVisible || theme.motion_profile === "none" || Boolean(editor?.isEditing);

  useEffect(() => {
    if (theme.motion_profile === "none" || editor?.isEditing || observedVisible) {
      return undefined;
    }
    const el = sectionRef.current;
    if (!el || typeof window.IntersectionObserver !== "function") {
      return undefined;
    }
    const observer = new window.IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          if (entry.isIntersecting) {
            setObservedVisible(true);
            observer.disconnect();
            break;
          }
        }
      },
      { threshold: 0.08, rootMargin: "0px 0px -24px 0px" }
    );
    observer.observe(el);
    return () => observer.disconnect();
  }, [theme.motion_profile, editor?.isEditing, observedVisible, section?.section_id]);

  const surfaceStyles =
    surface === "primary"
      ? { backgroundColor: palette.primary, color: palette.text_on_primary }
      : surface === "accent"
        ? { backgroundColor: palette.accent, color: palette.text_on_primary }
        : surface === "muted"
          ? { backgroundColor: palette.secondary, color: palette.text_primary }
          : { backgroundColor: palette.background, color: palette.text_primary };

  const mutedTextColor =
    surface === "primary" || surface === "accent"
      ? palette.text_on_primary
      : palette.text_secondary;

  const multiplier = PADDING_MULTIPLIER[padding] || "1";
  const isEditorial =
    theme.design_direction === "editorial_luxury" ||
    theme.design_direction === "warm_artisan" ||
    theme.design_direction === "nature_organic";

  return (
    <section
      ref={sectionRef}
      data-section-type={section?.type}
      data-layout-variant={section?.layout?.variant || "default"}
      style={{
        ...surfaceStyles,
        paddingTop: `calc(var(--site-section-py) * ${multiplier})`,
        paddingBottom: `calc(var(--site-section-py) * ${multiplier})`,
        borderTop: showDivider ? `1px solid ${palette.border}` : undefined,
      }}
    >
      <div
        className="site-reveal mx-auto w-full px-4 @sm:px-6 @lg:px-8"
        data-visible={isVisible ? "true" : "false"}
        style={{ maxWidth: "var(--site-container-max)" }}
      >
        {!hideHeader && (title || subtitle) && (
          <div
            className={`mb-8 space-y-2.5 ${
              alignCenter ? "mx-auto max-w-2xl text-center" : "max-w-2xl text-left"
            }`}
          >
            {isEditorial && section?.type && section.type !== "hero" && (
              <p
                className="text-[11px] font-semibold uppercase tracking-[0.16em]"
                style={{
                  color:
                    surface === "primary" || surface === "accent"
                      ? palette.text_on_primary
                      : palette.accent,
                  opacity: surface === "primary" || surface === "accent" ? 0.85 : 1,
                }}
              >
                {section.type.replace(/_/g, " ")}
              </p>
            )}
            {title && (
              <h2
                className="font-semibold leading-tight"
                style={{
                  fontFamily: "var(--site-font-heading)",
                  fontSize: "clamp(1.5rem, 3vw, var(--site-text-h2))",
                  letterSpacing: "var(--site-heading-tracking)",
                }}
              >
                <InlineEditableText
                  value={title}
                  onCommit={(val) =>
                    onTitleCommit
                      ? onTitleCommit(val)
                      : editor?.onUpdateSection?.(
                          section?.section_id,
                          { title: val },
                          `section:${section?.section_id}:title`
                        )
                  }
                />
              </h2>
            )}
            {subtitle && (
              <p
                className="text-sm leading-relaxed @sm:text-base"
                style={{ color: mutedTextColor, opacity: surface === "primary" ? 0.9 : 1 }}
              >
                <InlineEditableText
                  value={subtitle}
                  onCommit={(val) =>
                    onSubtitleCommit
                      ? onSubtitleCommit(val)
                      : editor?.onUpdateSection?.(
                          section?.section_id,
                          { subtitle: val },
                          `section:${section?.section_id}:subtitle`
                        )
                  }
                />
              </p>
            )}
          </div>
        )}

        {children}
      </div>
    </section>
  );
}
