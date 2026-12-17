import { Link } from "react-router-dom";
import { ArrowRight, Check } from "lucide-react";

import { LANDING_SHOWCASE_SPECS } from "@/data/landingShowcaseSpecs";
import { JOURNEY_STAGES } from "@/data/scrollCraftContent";

/**
 * Beat 4 (THE PEAK — 4.8vh):
 * Horizontal pan rail carrying all six Shyft Studio creation stages side by side.
 */
export function JourneyRailSection({ selectedTradeId }) {
  const activeSpec =
    LANDING_SHOWCASE_SPECS.find((s) => s.id === selectedTradeId) ||
    LANDING_SHOWCASE_SPECS[0];

  return (
    <section
      id="journey"
      data-sc-act="pan"
      data-sc-span="4.8"
      aria-label="Six stages from conversation to published site"
    >
      <div data-sc-stage className="shyft-pan-stage">
        <div className="shyft-rail" data-sc-pan="0.06">
          {/* Rail Lead */}
          <div className="shyft-rail__lead">
            <h2 className="sc-display sc-display--md text-[#F5F1E8]">
              From plain answers to a live public address.
            </h2>
            <p className="sc-body mt-4 text-sm sm:text-base">
              Six connected steps handle the thinking, structure, editing, and snapshot hosting
              for {activeSpec.website.website_name} and every trade you bring.
            </p>
          </div>

          {/* 6 Real Product Workflow Stages */}
          {JOURNEY_STAGES.map((stage, idx) => (
            <article
              key={stage.id}
              data-sc-tilt="5"
              data-staggered={idx > 0 ? "true" : undefined}
              style={{
                "--stage-offset": (idx * 0.11).toFixed(2),
              }}
              className="shyft-rail__card"
            >
              <div>
                <div className="flex items-center justify-between gap-2">
                  <h3 className="font-serif text-2xl font-medium tracking-tight text-[#F5F1E8]">
                    {stage.title}
                  </h3>
                  <span className="font-mono text-[11px] text-[#D97A4B]">
                    Stage {idx + 1}
                  </span>
                </div>
                <p className="mt-1.5 text-sm font-medium text-[#D0DCD4]">
                  {stage.subtitle}
                </p>
                <p className="mt-4 text-sm leading-relaxed text-[#A8B6AD]">
                  {stage.summary}
                </p>
              </div>

              <div className="border-t border-white/10 pt-3.5">
                <div className="flex items-center gap-2 text-xs text-[#F5F1E8]">
                  <span className="flex h-5 w-5 items-center justify-center rounded-full bg-[#D97A4B]/20 text-[#D97A4B]">
                    <Check className="h-3 w-3" aria-hidden="true" />
                  </span>
                  <span>{stage.exampleNote}</span>
                </div>
                <p className="mt-2 font-mono text-[11px] text-[#95A49B]">
                  {stage.schemaBadge}
                </p>
              </div>
            </article>
          ))}

          {/* Rail Resolution */}
          <div className="shyft-rail__end">
            <h3 className="font-serif text-2xl font-medium text-[#F5F1E8]">
              Begin your own in minutes.
            </h3>
            <p className="text-sm leading-relaxed text-[#B2BEB6]">
              Answer simple business questions once. Refine every word and image visually later.
            </p>
            <div>
              <Link to="/onboarding" className="shyft-cta">
                Create my website
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </Link>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
