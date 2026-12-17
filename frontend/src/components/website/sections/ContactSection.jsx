import { Globe, Mail, MapPin, Phone } from "lucide-react";

import { SectionShell } from "@/components/website/sections/SectionShell";
import { sanitizeSiteUrl } from "@/components/website/theme/themeUtils";
import { useWebsiteTheme } from "@/components/website/theme/useWebsiteTheme";

/**
 * Contact details section adapting cleanly across structured grid and editorial story-split directions.
 */
export function ContactSection({ section }) {
  const { theme, getCardStyles } = useWebsiteTheme();
  const { palette } = theme;
  const content = section?.content || {};

  const intro = content.intro;
  const phone = content.phone;
  const email = content.email;
  const safeWebsite = sanitizeSiteUrl(content.existing_website, null);
  const locationText = [content.address, content.city, content.country]
    .filter(Boolean)
    .join(", ");
  const inquiryChannels = Array.isArray(content.inquiry_channels)
    ? content.inquiry_channels
    : [];

  if (!phone && !email && !locationText && !safeWebsite && !intro) return null;

  const isStorySplit = theme.direction_spec?.contactLayout === "story_split";

  const cardsBlock = (
    <div className="grid gap-4 @sm:grid-cols-2">
      {phone && (
        <div className="site-card-interactive flex items-start gap-3.5 p-5" style={getCardStyles()}>
          <Phone className="mt-0.5 h-4 w-4 shrink-0" style={{ color: palette.primary }} />
          <div>
            <p className="text-xs font-medium" style={{ color: palette.text_secondary }}>
              Phone
            </p>
            <a href={`tel:${phone}`} className="mt-0.5 block text-sm font-semibold hover:underline">
              {phone}
            </a>
          </div>
        </div>
      )}

      {email && (
        <div className="site-card-interactive flex items-start gap-3.5 p-5" style={getCardStyles()}>
          <Mail className="mt-0.5 h-4 w-4 shrink-0" style={{ color: palette.primary }} />
          <div>
            <p className="text-xs font-medium" style={{ color: palette.text_secondary }}>
              Email
            </p>
            <a
              href={`mailto:${email}`}
              className="mt-0.5 block text-sm font-semibold break-all hover:underline"
            >
              {email}
            </a>
          </div>
        </div>
      )}

      {locationText && (
        <div className="site-card-interactive flex items-start gap-3.5 p-5" style={getCardStyles()}>
          <MapPin className="mt-0.5 h-4 w-4 shrink-0" style={{ color: palette.primary }} />
          <div>
            <p className="text-xs font-medium" style={{ color: palette.text_secondary }}>
              Location
            </p>
            <p className="mt-0.5 text-sm font-semibold">{locationText}</p>
          </div>
        </div>
      )}

      {safeWebsite && (
        <div className="site-card-interactive flex items-start gap-3.5 p-5" style={getCardStyles()}>
          <Globe className="mt-0.5 h-4 w-4 shrink-0" style={{ color: palette.primary }} />
          <div>
            <p className="text-xs font-medium" style={{ color: palette.text_secondary }}>
              Website
            </p>
            <a
              href={safeWebsite}
              target="_blank"
              rel="noopener noreferrer"
              className="mt-0.5 block text-sm font-semibold break-all hover:underline"
            >
              {safeWebsite}
            </a>
          </div>
        </div>
      )}
    </div>
  );

  return (
    <SectionShell
      section={section}
      title={section?.title}
      subtitle={!isStorySplit ? intro || section?.subtitle : section?.subtitle}
    >
      {isStorySplit && intro ? (
        <div className="grid gap-6 @md:grid-cols-12 @md:items-start">
          <div className="@md:col-span-5 p-6" style={getCardStyles()}>
            <p
              className="text-xs font-semibold uppercase tracking-[0.14em]"
              style={{ color: palette.accent }}
            >
              Visit &amp; Connect
            </p>
            <p className="mt-3 text-sm leading-relaxed @sm:text-base" style={{ color: palette.text_primary }}>
              {intro}
            </p>
          </div>
          <div className="@md:col-span-7">{cardsBlock}</div>
        </div>
      ) : (
        cardsBlock
      )}

      {inquiryChannels.length > 0 && (
        <div className="mt-4 flex flex-wrap items-center gap-2 text-xs">
          <span style={{ color: palette.text_secondary }}>Inquiry options:</span>
          {inquiryChannels.map((ch) => (
            <span
              key={ch}
              className="px-2.5 py-1 font-medium"
              style={{
                backgroundColor: palette.secondary,
                color: palette.text_primary,
                borderRadius: "var(--site-btn-radius)",
              }}
            >
              {ch}
            </span>
          ))}
        </div>
      )}
    </SectionShell>
  );
}
