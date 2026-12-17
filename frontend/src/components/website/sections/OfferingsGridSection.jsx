import { InlineEditableText } from "@/components/website/renderer/InlineEditableText";
import { useRendererEditor } from "@/components/website/renderer/useRendererEditor";
import { SectionShell } from "@/components/website/sections/SectionShell";
import { SiteImageFrame } from "@/components/website/sections/SiteImageFrame";
import { useWebsiteTheme } from "@/components/website/theme/useWebsiteTheme";

/**
 * Shared responsive renderer for services, products, and menu items.
 * Supports Track B1 variants: grid, bento, editorial_list, featured_cards.
 */
export function OfferingsGridSection({ section, emptyFallback = false }) {
  const { theme, getCardStyles } = useWebsiteTheme();
  const editor = useRendererEditor();
  const { palette } = theme;
  const content = section?.content || {};
  const items = Array.isArray(content.items) ? content.items : [];
  const categories = Array.isArray(content.categories) ? content.categories : [];

  if (items.length === 0 && categories.length === 0 && !emptyFallback && !editor?.isEditing) {
    return null;
  }

  const updateItemField = (index, field, val) => {
    const nextItems = items.map((item, idx) =>
      idx === index ? { ...item, [field]: val } : item
    );
    editor?.onUpdateSection?.(
      section.section_id,
      { content: { items: nextItems } },
      `section:${section.section_id}:item:${index}:${field}`
    );
  };

  const cardStyle = getCardStyles();
  const variant = section?.layout?.variant || "grid";
  const cols = section?.layout?.columns || 3;
  const gridClass =
    cols <= 1
      ? "grid-cols-1"
      : cols === 2
        ? "grid-cols-1 @md:grid-cols-2"
        : "grid-cols-1 @sm:grid-cols-2 @lg:grid-cols-3";

  const renderCategoryPills = () =>
    categories.length > 0 && (
      <div className="mb-6 flex flex-wrap gap-2">
        {categories.map((cat) => (
          <span
            key={cat}
            className="px-3 py-1 text-xs font-medium"
            style={{
              backgroundColor: palette.secondary,
              color: palette.text_primary,
              borderRadius: "var(--site-btn-radius)",
              border: `1px solid ${palette.border}`,
            }}
          >
            {cat}
          </span>
        ))}
      </div>
    );

  const renderItemTitle = (item, idx) => (
    <div className="flex items-start justify-between gap-3">
      <h3
        className="text-base font-semibold leading-snug"
        style={{ fontFamily: "var(--site-font-heading)" }}
      >
        <InlineEditableText
          value={item.name}
          onCommit={(val) => updateItemField(idx, "name", val)}
        />
      </h3>
      {item.pricing && (
        <span className="shrink-0 text-sm font-semibold" style={{ color: palette.primary }}>
          {item.pricing}
        </span>
      )}
    </div>
  );

  const renderItemMeta = (item, idx) => (
    <>
      {item.category && (
        <p
          className="text-xs font-medium uppercase tracking-wider"
          style={{ color: palette.accent }}
        >
          {item.category}
        </p>
      )}
      {(item.description || editor?.isEditing) && (
        <p className="text-sm leading-relaxed" style={{ color: palette.text_secondary }}>
          <InlineEditableText
            value={item.description || ""}
            placeholder="Add description..."
            multiline
            onCommit={(val) => updateItemField(idx, "description", val)}
          />
        </p>
      )}
    </>
  );

  return (
    <SectionShell section={section} title={section?.title} subtitle={section?.subtitle}>
      {renderCategoryPills()}

      {/* Variant 1: Editorial List (clean horizontal rows) */}
      {items.length > 0 && variant === "editorial_list" && (
        <div
          className="divide-y border-y"
          style={{ borderColor: palette.border }}
        >
          {items.map((item, idx) => (
            <article
              key={`${item.name || "item"}-${idx}`}
              className="flex flex-col gap-4 py-5 @md:flex-row @md:items-center @md:justify-between"
            >
              <div className="flex flex-1 items-start gap-4">
                {item.image_url && (
                  <div className="w-24 shrink-0">
                    <SiteImageFrame
                      src={item.image_url}
                      alt={item.name || "Offering"}
                      aspectClass="aspect-square"
                    />
                  </div>
                )}
                <div className="flex-1 space-y-1">
                  <div className="flex items-baseline justify-between gap-4">
                    <h3
                      className="text-base font-semibold @sm:text-lg"
                      style={{ fontFamily: "var(--site-font-heading)" }}
                    >
                      <InlineEditableText
                        value={item.name}
                        onCommit={(val) => updateItemField(idx, "name", val)}
                      />
                    </h3>
                    {item.pricing && (
                      <span
                        className="shrink-0 text-sm font-semibold @md:hidden"
                        style={{ color: palette.primary }}
                      >
                        {item.pricing}
                      </span>
                    )}
                  </div>
                  {item.category && (
                    <p
                      className="text-[11px] font-medium uppercase tracking-wider"
                      style={{ color: palette.accent }}
                    >
                      {item.category}
                    </p>
                  )}
                  {(item.description || editor?.isEditing) && (
                    <p className="max-w-2xl text-sm leading-relaxed" style={{ color: palette.text_secondary }}>
                      <InlineEditableText
                        value={item.description || ""}
                        placeholder="Add description..."
                        multiline
                        onCommit={(val) => updateItemField(idx, "description", val)}
                      />
                    </p>
                  )}
                </div>
              </div>
              {item.pricing && (
                <span
                  className="hidden shrink-0 text-base font-semibold @md:inline-block"
                  style={{ color: palette.primary }}
                >
                  {item.pricing}
                </span>
              )}
            </article>
          ))}
        </div>
      )}

      {/* Variant 2: Bento Grid (first card highlighted wide) */}
      {items.length > 0 && variant === "bento" && (
        <div className="grid gap-4 @md:grid-cols-6 @md:gap-5">
          {items.map((item, idx) => {
            const isSpotlight = idx === 0 && items.length >= 2;
            return (
              <article
                key={`${item.name || "item"}-${idx}`}
                className={`site-card-interactive flex flex-col justify-between p-5 ${
                  isSpotlight ? "@md:col-span-4" : idx === 1 ? "@md:col-span-2" : "@md:col-span-3"
                }`}
                style={{
                  ...cardStyle,
                  ...(isSpotlight ? { backgroundColor: palette.secondary } : {}),
                }}
              >
                <div className="space-y-2.5">
                  {item.image_url && (
                    <SiteImageFrame
                      src={item.image_url}
                      alt={item.name || "Offering"}
                      aspectClass={isSpotlight ? "aspect-[16/9]" : "aspect-[16/10]"}
                      className="mb-3"
                    />
                  )}
                  {renderItemTitle(item, idx)}
                  {renderItemMeta(item, idx)}
                </div>
              </article>
            );
          })}
        </div>
      )}

      {/* Variant 3: Featured Cards (elevated top accent bar + spacious showcase) */}
      {items.length > 0 && variant === "featured_cards" && (
        <div className="grid gap-5 @sm:grid-cols-2">
          {items.map((item, idx) => (
            <article
              key={`${item.name || "item"}-${idx}`}
              className="site-card-interactive overflow-hidden"
              style={{
                ...cardStyle,
                borderTopWidth: "3px",
                borderTopColor: idx % 2 === 0 ? palette.primary : palette.accent,
              }}
            >
              {item.image_url && (
                <SiteImageFrame
                  src={item.image_url}
                  alt={item.name || "Offering"}
                  aspectClass="aspect-[16/10]"
                />
              )}
              <div className="space-y-2.5 p-6">
                {renderItemTitle(item, idx)}
                {renderItemMeta(item, idx)}
              </div>
            </article>
          ))}
        </div>
      )}

      {/* Variant 4: Standard Responsive Grid */}
      {items.length > 0 &&
        variant !== "editorial_list" &&
        variant !== "bento" &&
        variant !== "featured_cards" && (
          <div className={`grid gap-4 @md:gap-5 ${gridClass}`}>
            {items.map((item, idx) => (
              <article
                key={`${item.name || "item"}-${idx}`}
                className="site-card-interactive flex flex-col justify-between p-5"
                style={cardStyle}
              >
                <div className="space-y-2">
                  {item.image_url && (
                    <SiteImageFrame
                      src={item.image_url}
                      alt={item.name || "Offering"}
                      aspectClass="aspect-[16/10]"
                      className="mb-3"
                    />
                  )}
                  {renderItemTitle(item, idx)}
                  {renderItemMeta(item, idx)}
                </div>
              </article>
            ))}
          </div>
        )}
    </SectionShell>
  );
}
