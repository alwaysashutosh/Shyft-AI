import { useState } from "react";
import { ImagePlus } from "lucide-react";

import { sanitizeSiteUrl } from "@/components/website/theme/themeUtils";
import { useWebsiteTheme } from "@/components/website/theme/useWebsiteTheme";
import { cn } from "@/utils/cn";

/**
 * Shared responsive image frame for generated websites.
 * Handles URL sanitization, loading shimmer, object-cover positioning,
 * graceful fallback, and intentional editor-only placeholders.
 */
export function SiteImageFrame({
  src,
  alt = "Business image",
  aspectClass = "aspect-[4/3]",
  className = "",
  showPlaceholder = false,
  placeholderLabel = "Upload a photo in the inspector",
}) {
  const { theme } = useWebsiteTheme();
  const { palette } = theme;
  const safeUrl = sanitizeSiteUrl(src, null);

  const [loadedUrl, setLoadedUrl] = useState(null);
  const [failedUrl, setFailedUrl] = useState(null);

  const isFailed = Boolean(safeUrl && failedUrl === safeUrl);
  const isLoaded = Boolean(safeUrl && loadedUrl === safeUrl);

  if (!safeUrl || isFailed) {
    if (!showPlaceholder) return null;
    return (
      <div
        className={cn(
          "flex flex-col items-center justify-center gap-2 border border-dashed px-4 py-6 text-center",
          aspectClass,
          className
        )}
        style={{
          borderRadius: "var(--site-radius)",
          borderColor: palette.border,
          backgroundColor: palette.secondary,
          color: palette.text_secondary,
        }}
      >
        <ImagePlus className="h-6 w-6 opacity-70" style={{ color: palette.primary }} />
        <p className="text-xs font-medium">{placeholderLabel}</p>
      </div>
    );
  }

  return (
    <div
      className={cn("relative overflow-hidden", aspectClass, className)}
      style={{
        borderRadius: "var(--site-radius)",
        border: `1px solid ${palette.border}`,
        backgroundColor: palette.secondary,
      }}
    >
      {!isLoaded && (
        <div
          aria-hidden="true"
          className="absolute inset-0 animate-pulse"
          style={{ backgroundColor: palette.secondary }}
        />
      )}
      <img
        src={safeUrl}
        alt={alt}
        loading="lazy"
        onLoad={() => setLoadedUrl(safeUrl)}
        onError={() => setFailedUrl(safeUrl)}
        className={cn(
          "h-full w-full object-cover object-center transition-opacity duration-300",
          isLoaded ? "opacity-100" : "opacity-0"
        )}
      />
    </div>
  );
}
