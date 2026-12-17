import { useRendererEditor } from "@/components/website/renderer/useRendererEditor";
import { SectionShell } from "@/components/website/sections/SectionShell";
import { SiteImageFrame } from "@/components/website/sections/SiteImageFrame";
import { sanitizeSiteUrl } from "@/components/website/theme/themeUtils";
import { useWebsiteTheme } from "@/components/website/theme/useWebsiteTheme";

/**
 * Renders verified image assets with responsive aspect ratios and design-direction layouts.
 */
export function GallerySection({ section }) {
  const { theme } = useWebsiteTheme();
  const editor = useRendererEditor();
  const rawImages = section?.content?.images || section?.content?.items || [];
  const validImages = Array.isArray(rawImages)
    ? rawImages.filter((item) =>
        sanitizeSiteUrl(typeof item === "string" ? item : item?.url, null)
      )
    : [];

  if (validImages.length === 0 && !editor?.isEditing) return null;

  const isSpotlight =
    theme.direction_spec?.galleryLayout === "spotlight" && validImages.length >= 3;

  return (
    <SectionShell section={section} title={section?.title} subtitle={section?.subtitle}>
      {validImages.length === 0 ? (
        <div className="grid gap-4 @sm:grid-cols-2 @lg:grid-cols-3">
          <SiteImageFrame
            src={null}
            aspectClass="aspect-[4/3]"
            showPlaceholder
            placeholderLabel="Add business gallery photos in inspector"
          />
        </div>
      ) : isSpotlight ? (
        <div className="grid gap-4 @md:grid-cols-12">
          {validImages.map((item, idx) => (
            <figure
              key={idx}
              className={idx === 0 ? "@md:col-span-7" : "@md:col-span-5"}
            >
              <SiteImageFrame
                src={typeof item === "string" ? item : item?.url}
                alt={item?.caption || "Business gallery"}
                aspectClass={idx === 0 ? "aspect-[16/10]" : "aspect-[4/3]"}
              />
            </figure>
          ))}
        </div>
      ) : (
        <div className="grid gap-4 @sm:grid-cols-2 @lg:grid-cols-3">
          {validImages.map((item, idx) => (
            <figure key={idx}>
              <SiteImageFrame
                src={typeof item === "string" ? item : item?.url}
                alt={item?.caption || "Business gallery"}
                aspectClass="aspect-[4/3]"
              />
            </figure>
          ))}
        </div>
      )}
    </SectionShell>
  );
}
