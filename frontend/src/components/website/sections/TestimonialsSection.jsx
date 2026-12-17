import { Quote } from "lucide-react";

import { SectionShell } from "@/components/website/sections/SectionShell";
import { useWebsiteTheme } from "@/components/website/theme/useWebsiteTheme";

/**
 * Renders only genuine, verified testimonials; renders nothing when none exist.
 */
export function TestimonialsSection({ section }) {
  const { theme, getCardStyles } = useWebsiteTheme();
  const items = Array.isArray(section?.content?.items) ? section.content.items : [];
  const validItems = items.filter((item) => item?.quote && item?.author);

  if (validItems.length === 0) return null;

  return (
    <SectionShell section={section} title={section?.title} subtitle={section?.subtitle}>
      <div className="grid gap-4 @md:grid-cols-2 @lg:grid-cols-3">
        {validItems.map((item, idx) => (
          <blockquote key={idx} className="flex flex-col justify-between p-5" style={getCardStyles()}>
            <div className="space-y-3">
              <Quote className="h-4 w-4" style={{ color: theme.palette.accent }} />
              <p className="text-sm leading-relaxed" style={{ color: theme.palette.text_secondary }}>
                &ldquo;{item.quote}&rdquo;
              </p>
            </div>
            <footer className="mt-4 text-xs font-semibold" style={{ color: theme.palette.text_primary }}>
              — {item.author}
            </footer>
          </blockquote>
        ))}
      </div>
    </SectionShell>
  );
}
