import { CalendarCheck, Mail, Phone } from "lucide-react";

import { SectionShell } from "@/components/website/sections/SectionShell";
import { useWebsiteTheme } from "@/components/website/theme/useWebsiteTheme";

export function BookingSection({ section, onNavigate }) {
  const { theme, getCardStyles, getButtonStyles } = useWebsiteTheme();
  const content = section?.content || {};
  const processSummary = content.process_summary;
  const phone = content.phone;
  const email = content.email;
  const actionLabel = content.action_label;
  const actionTarget = content.action_target || "/contact";

  if (!processSummary && !phone && !email && !actionLabel) return null;

  return (
    <SectionShell section={section} title={section?.title} subtitle={section?.subtitle}>
      <div
        className="flex flex-col justify-between gap-6 p-6 @md:flex-row @md:items-center"
        style={getCardStyles()}
      >
        <div className="space-y-3">
          <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider" style={{ color: theme.palette.primary }}>
            <CalendarCheck className="h-4 w-4" />
            <span>How to Book or Get Started</span>
          </div>
          {processSummary && (
            <p className="max-w-xl text-sm leading-relaxed" style={{ color: theme.palette.text_secondary }}>
              {processSummary}
            </p>
          )}
          {(phone || email) && (
            <div className="flex flex-wrap gap-4 pt-1 text-xs font-medium" style={{ color: theme.palette.text_primary }}>
              {phone && (
                <a href={`tel:${phone}`} className="inline-flex items-center gap-1.5 hover:underline">
                  <Phone className="h-3.5 w-3.5" style={{ color: theme.palette.primary }} />
                  {phone}
                </a>
              )}
              {email && (
                <a href={`mailto:${email}`} className="inline-flex items-center gap-1.5 hover:underline">
                  <Mail className="h-3.5 w-3.5" style={{ color: theme.palette.primary }} />
                  {email}
                </a>
              )}
            </div>
          )}
        </div>

        {actionLabel && (
          <button
            type="button"
            onClick={() => onNavigate?.(actionTarget)}
            className="inline-flex shrink-0 cursor-pointer items-center justify-center px-5 py-2.5 text-sm font-semibold transition-opacity hover:opacity-90"
            style={getButtonStyles("primary")}
          >
            {actionLabel}
          </button>
        )}
      </div>
    </SectionShell>
  );
}
