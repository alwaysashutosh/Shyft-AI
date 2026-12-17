import { MapPin, Users } from "lucide-react";

import { InlineEditableText } from "@/components/website/renderer/InlineEditableText";
import { useRendererEditor } from "@/components/website/renderer/useRendererEditor";
import { SectionShell } from "@/components/website/sections/SectionShell";
import { SiteImageFrame } from "@/components/website/sections/SiteImageFrame";
import { sanitizeSiteUrl } from "@/components/website/theme/themeUtils";
import { useWebsiteTheme } from "@/components/website/theme/useWebsiteTheme";

export function AboutSection({ section }) {
  const { theme, getCardStyles } = useWebsiteTheme();
  const editor = useRendererEditor();
  const { palette } = theme;
  const content = section?.content || {};

  const heading = content.heading || section?.title;
  const body = content.body;
  const audienceGroups = Array.isArray(content.audience_groups)
    ? content.audience_groups
    : [];
  const locationText = [content.city, content.country].filter(Boolean).join(", ");
  const safeImageUrl = sanitizeSiteUrl(content.image_url, null);
  const variant = section?.layout?.variant || "split";

  if (!body && audienceGroups.length === 0 && !safeImageUrl) return null;

  const hasSideColumn = Boolean(safeImageUrl || audienceGroups.length > 0);

  const renderEditableBody = () =>
    body && (
      <p
        className="text-sm leading-relaxed whitespace-pre-line @sm:text-base"
        style={{ color: palette.text_secondary }}
      >
        <InlineEditableText
          value={body}
          multiline
          onCommit={(val) =>
            editor?.onUpdateSection?.(
              section.section_id,
              { content: { body: val } },
              `section:${section.section_id}:about_body`
            )
          }
        />
      </p>
    );

  const renderAudienceCard = () =>
    audienceGroups.length > 0 && (
      <div className="p-5" style={getCardStyles()}>
        <div
          className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider"
          style={{ color: palette.accent }}
        >
          <Users className="h-3.5 w-3.5" />
          <span>Who We Serve</span>
        </div>
        <div className="mt-3 flex flex-wrap gap-2">
          {audienceGroups.map((group) => (
            <span
              key={group}
              className="px-3 py-1 text-xs font-medium"
              style={{
                backgroundColor: palette.secondary,
                color: palette.text_primary,
                borderRadius: "var(--site-btn-radius)",
              }}
            >
              {group}
            </span>
          ))}
        </div>
      </div>
    );

  return (
    <SectionShell
      section={section}
      title={heading}
      subtitle={section?.subtitle}
      onTitleCommit={(val) =>
        editor?.onUpdateSection?.(
          section.section_id,
          { content: { heading: val }, title: val },
          `section:${section.section_id}:about_heading`
        )
      }
    >
      {/* Variant 1: Editorial Story (wide story + full photo feature) */}
      {variant === "editorial_story" && (
        <div className="space-y-6">
          {safeImageUrl && (
            <SiteImageFrame
              src={safeImageUrl}
              alt={heading || "About our business"}
              aspectClass="aspect-[21/9]"
            />
          )}
          <div className="grid gap-6 @md:grid-cols-12">
            <div className="@md:col-span-8 space-y-4">{renderEditableBody()}</div>
            <div className="@md:col-span-4 space-y-4">
              {locationText && (
                <div className="p-4 text-xs font-medium" style={getCardStyles()}>
                  <p className="uppercase tracking-wider" style={{ color: palette.accent }}>
                    Location
                  </p>
                  <p className="mt-1 flex items-center gap-1.5 text-sm font-semibold">
                    <MapPin className="h-3.5 w-3.5" style={{ color: palette.primary }} />
                    {locationText}
                  </p>
                </div>
              )}
              {renderAudienceCard()}
            </div>
          </div>
        </div>
      )}

      {/* Variant 2: Timeline / Key Facts */}
      {variant === "timeline_facts" && (
        <div className="grid gap-6 @md:grid-cols-12">
          <div
            className="space-y-4 border-l-2 pl-5 @md:col-span-7"
            style={{ borderColor: palette.primary }}
          >
            {renderEditableBody()}
            {locationText && (
              <div
                className="inline-flex items-center gap-2 text-xs font-semibold"
                style={{ color: palette.primary }}
              >
                <MapPin className="h-3.5 w-3.5" />
                <span>Serving {locationText}</span>
              </div>
            )}
          </div>
          {hasSideColumn && (
            <div className="space-y-4 @md:col-span-5">
              {safeImageUrl && (
                <SiteImageFrame
                  src={safeImageUrl}
                  alt={heading || "About our business"}
                  aspectClass="aspect-[4/3]"
                />
              )}
              {renderAudienceCard()}
            </div>
          )}
        </div>
      )}

      {/* Variant 3: Standard Split */}
      {variant !== "editorial_story" && variant !== "timeline_facts" && (
        <div className="grid gap-6 @md:grid-cols-12 @md:items-start">
          <div className={hasSideColumn ? "@md:col-span-7 space-y-4" : "@md:col-span-12 space-y-4"}>
            {renderEditableBody()}
            {locationText && (
              <div
                className="inline-flex items-center gap-2 text-xs font-medium"
                style={{ color: palette.primary }}
              >
                <MapPin className="h-3.5 w-3.5" />
                <span>Proudly serving {locationText}</span>
              </div>
            )}
          </div>

          {hasSideColumn && (
            <div className="space-y-4 @md:col-span-5">
              {safeImageUrl && (
                <SiteImageFrame
                  src={safeImageUrl}
                  alt={heading || "About our business"}
                  aspectClass="aspect-[4/3]"
                />
              )}
              {renderAudienceCard()}
            </div>
          )}
        </div>
      )}
    </SectionShell>
  );
}
