import { Link } from "react-router-dom";
import { ArrowRight, MessageSquareText } from "lucide-react";

import { LANDING_SHOWCASE_SPECS } from "@/data/landingShowcaseSpecs";
import { TRADE_PHOTO_MEDIA } from "@/data/scrollCraftContent";

/**
 * Dimensional multi-plane marketing hero with independent parallax layers,
 * trade-synchronized photography, and dedicated portrait mobile art direction.
 */
export function HeroSection({ selectedTradeId, onSelectTrade }) {
  const activeSpec =
    LANDING_SHOWCASE_SPECS.find((s) => s.id === selectedTradeId) ||
    LANDING_SHOWCASE_SPECS[0];
  const photo = TRADE_PHOTO_MEDIA[activeSpec.id] || TRADE_PHOTO_MEDIA.verbena;
  const { website, conversation } = activeSpec;
  const { palette, typography } = website.theme;
  const heroSection = website.pages[0]?.sections[0]?.content || {};

  return (
    <section
      data-sc-act="flow"
      className="shyft-hero"
      aria-label="Shyft Studio overview"
    >
      {/* Plane 1: Far architectural light backdrop */}
      <div
        className="shyft-hero__far"
        data-sc-parallax="-0.65"
        aria-hidden="true"
      />

      {/* Plane 2: Cohesive 35mm documentary photograph for active business trade */}
      <div
        className="shyft-hero__media"
        data-sc-parallax="-0.28"
        aria-hidden="true"
      >
        <img
          src={photo.image}
          alt=""
          width="1600"
          height="900"
          className="shyft-hero__photo"
        />
      </div>

      {/* Sibling Scrim protecting left headline readability + bottom floor blend */}
      <div className="shyft-hero__scrim" aria-hidden="true" />

      <div className="sc-wrap relative z-10">
        {/* Independent Mobile Art Direction Frame (stacks naturally above headline on <=860px) */}
        <figure className="shyft-hero__mobile-frame">
          <img
            src={photo.image}
            alt={photo.alt}
            width="1600"
            height="900"
            loading="eager"
          />
        </figure>

        <div className="shyft-hero__grid">
          {/* Plane 3: Semantic Lead Typography (1x scroll rate, greet at y=0) */}
          <div>
            <h1 className="shyft-hero__title">
              Your business deserves a website that feels like you.
            </h1>

            <p className="shyft-hero__sub">
              Answer a few calm questions in plain words. We organize your offerings,
              write honest copy, and publish your site cleanly.
            </p>

            <div className="shyft-hero__actions">
              <Link
                to="/onboarding"
                className="shyft-cta"
                data-sc-magnet="0.22"
              >
                Create my website
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </Link>
              <a href="#showcase" className="shyft-cta shyft-cta--ghost">
                Inspect live sites
              </a>
            </div>
          </div>

          {/* Planes 4 & 5: Tactile Focal Product Plate & Overlapping Owner Note */}
          <div className="shyft-hero__planes">
            <div
              role="tablist"
              aria-label="Preview a business trade"
              className="shyft-hero__tabs"
            >
              {LANDING_SHOWCASE_SPECS.map((spec) => {
                const active = spec.id === activeSpec.id;
                return (
                  <button
                    key={spec.id}
                    type="button"
                    role="tab"
                    aria-selected={active}
                    onClick={() => onSelectTrade(spec.id)}
                    className="shyft-hero__tab"
                  >
                    {spec.website.website_name.split(" ")[0]}
                  </button>
                );
              })}
            </div>

            {/* Plane 4: Focal Generated Website Frame */}
            <div
              className="shyft-hero__plate"
              data-sc-parallax="0.32"
              style={{
                backgroundColor: palette.background,
                color: palette.text_primary,
              }}
            >
              <div
                className="flex items-center justify-between border-b px-4 py-2.5 text-[11px]"
                style={{
                  backgroundColor: palette.surface,
                  borderColor: palette.border,
                  color: palette.text_secondary,
                }}
              >
                <span className="font-semibold" style={{ color: palette.text_primary }}>
                  {website.navigation.logo_text}
                </span>
                <span className="font-mono opacity-80">{photo.city}</span>
              </div>

              <div className="p-5 sm:p-6">
                <p
                  className="text-[11px] font-semibold uppercase tracking-[0.14em]"
                  style={{ color: palette.accent }}
                >
                  {activeSpec.styleLabel}
                </p>
                <h2
                  className="mt-2 text-xl leading-[1.15] font-semibold sm:text-2xl"
                  style={{
                    fontFamily: typography.heading_font,
                    color: palette.text_primary,
                  }}
                >
                  {heroSection.headline}
                </h2>
                <p
                  className="mt-2.5 text-xs leading-relaxed sm:text-sm"
                  style={{ color: palette.text_secondary }}
                >
                  {heroSection.subheadline}
                </p>

                <div className="mt-4 flex flex-wrap items-center gap-2">
                  <span
                    className="rounded-full px-3.5 py-1.5 text-xs font-semibold"
                    style={{
                      backgroundColor: palette.primary,
                      color: palette.text_on_primary,
                    }}
                  >
                    {website.navigation.cta_label}
                  </span>
                  <span
                    className="rounded-full border px-3 py-1.5 text-xs"
                    style={{
                      borderColor: palette.border,
                      color: palette.text_secondary,
                    }}
                  >
                    {website.pages.length} tailored pages
                  </span>
                </div>
              </div>
            </div>

            {/* Plane 5: Spoken Discovery Source Annotation (foreground depth plane) */}
            <div
              className="shyft-hero__note"
              data-sc-parallax="0.62"
            >
              <div className="flex items-center gap-2 text-[11px] font-medium text-[#D97A4B]">
                <MessageSquareText className="h-3.5 w-3.5" aria-hidden="true" />
                <span>Spoken during 3-minute discovery</span>
              </div>
              <p className="mt-1.5 text-xs leading-relaxed text-[#E9ECE9]">
                &ldquo;{conversation.answer}&rdquo;
              </p>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
