import { Clock } from "lucide-react";

import { SectionShell } from "@/components/website/sections/SectionShell";
import { useWebsiteTheme } from "@/components/website/theme/useWebsiteTheme";

export function OpeningHoursSection({ section }) {
  const { theme, getCardStyles } = useWebsiteTheme();
  const hoursText = section?.content?.hours_text;

  if (!hoursText) return null;

  return (
    <SectionShell section={section} title={section?.title} subtitle={section?.subtitle}>
      <div className="flex max-w-xl items-center gap-4 p-5" style={getCardStyles()}>
        <div
          className="flex h-10 w-10 shrink-0 items-center justify-center"
          style={{
            backgroundColor: theme.palette.secondary,
            color: theme.palette.primary,
            borderRadius: "var(--site-radius)",
          }}
        >
          <Clock className="h-5 w-5" />
        </div>
        <div>
          <p className="text-xs font-medium uppercase tracking-wider" style={{ color: theme.palette.text_secondary }}>
            Business Hours
          </p>
          <p className="mt-1 text-sm font-semibold" style={{ color: theme.palette.text_primary }}>
            {hoursText}
          </p>
        </div>
      </div>
    </SectionShell>
  );
}
