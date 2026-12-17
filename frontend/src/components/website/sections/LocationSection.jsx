import { MapPin } from "lucide-react";

import { SectionShell } from "@/components/website/sections/SectionShell";
import { useWebsiteTheme } from "@/components/website/theme/useWebsiteTheme";

export function LocationSection({ section }) {
  const { theme, getCardStyles } = useWebsiteTheme();
  const content = section?.content || {};
  const parts = [content.address, content.city, content.state, content.country].filter(Boolean);

  if (parts.length === 0 && !content.service_area) return null;

  return (
    <SectionShell section={section} title={section?.title} subtitle={section?.subtitle}>
      <div className="flex items-start gap-4 p-5" style={getCardStyles()}>
        <div
          className="flex h-10 w-10 shrink-0 items-center justify-center"
          style={{
            backgroundColor: theme.palette.secondary,
            color: theme.palette.primary,
            borderRadius: "var(--site-radius)",
          }}
        >
          <MapPin className="h-5 w-5" />
        </div>
        <div className="space-y-1">
          {parts.length > 0 && (
            <p className="text-sm font-semibold" style={{ color: theme.palette.text_primary }}>
              {parts.join(", ")}
            </p>
          )}
          {content.service_area && (
            <p className="text-xs" style={{ color: theme.palette.text_secondary }}>
              Service area: {content.service_area}
            </p>
          )}
        </div>
      </div>
    </SectionShell>
  );
}
