import { UserCheck } from "lucide-react";

import { SectionShell } from "@/components/website/sections/SectionShell";
import { useWebsiteTheme } from "@/components/website/theme/useWebsiteTheme";

export function TeamSection({ section }) {
  const { theme, getCardStyles } = useWebsiteTheme();
  const members = Array.isArray(section?.content?.members)
    ? section.content.members
    : [];

  if (members.length === 0) return null;

  return (
    <SectionShell section={section} title={section?.title} subtitle={section?.subtitle}>
      <div className="grid gap-4 @sm:grid-cols-2">
        {members.map((member, idx) => (
          <div key={idx} className="flex items-start gap-4 p-5" style={getCardStyles()}>
            <div
              className="flex h-11 w-11 shrink-0 items-center justify-center"
              style={{
                backgroundColor: theme.palette.secondary,
                color: theme.palette.primary,
                borderRadius: "var(--site-radius)",
              }}
            >
              <UserCheck className="h-5 w-5" />
            </div>
            <div className="space-y-1">
              {member.role && (
                <p
                  className="text-xs font-semibold uppercase tracking-wider"
                  style={{ color: theme.palette.accent }}
                >
                  {member.role}
                </p>
              )}
              <p className="text-sm font-medium leading-relaxed" style={{ color: theme.palette.text_primary }}>
                {member.name_or_summary || member.name}
              </p>
            </div>
          </div>
        ))}
      </div>
    </SectionShell>
  );
}
