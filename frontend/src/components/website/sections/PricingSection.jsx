import { Tag } from "lucide-react";

import { SectionShell } from "@/components/website/sections/SectionShell";
import { useWebsiteTheme } from "@/components/website/theme/useWebsiteTheme";

export function PricingSection({ section }) {
  const { theme, getCardStyles } = useWebsiteTheme();
  const content = section?.content || {};
  const pricingApproach = content.pricing_approach;
  const items = Array.isArray(content.items) ? content.items : [];

  if (!pricingApproach && items.length === 0) return null;

  return (
    <SectionShell section={section} title={section?.title} subtitle={section?.subtitle}>
      <div className="space-y-4">
        {pricingApproach && (
          <div className="flex items-center gap-3 p-4 text-sm" style={getCardStyles()}>
            <Tag className="h-4 w-4 shrink-0" style={{ color: theme.palette.primary }} />
            <span>{pricingApproach}</span>
          </div>
        )}

        {items.length > 0 && (
          <div className="grid gap-3 @sm:grid-cols-2 @lg:grid-cols-3">
            {items.map((item, idx) => (
              <div key={`${item.name}-${idx}`} className="flex items-center justify-between p-4" style={getCardStyles()}>
                <span className="text-sm font-medium">{item.name}</span>
                <span className="text-sm font-semibold" style={{ color: theme.palette.primary }}>
                  {item.pricing}
                </span>
              </div>
            ))}
          </div>
        )}
      </div>
    </SectionShell>
  );
}
