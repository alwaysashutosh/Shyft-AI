import { OWNERSHIP_PILLARS } from "@/data/scrollCraftContent";

/**
 * Beat 6 (Assurance): Asymmetric hairline ownership band on warm alabaster paper.
 * Intentionally avoids uniform 3-card grids per Scroll-Craft taste rules.
 */
export function BenefitsSection() {
  return (
    <section
      id="benefits"
      data-sc-act="flow"
      className="shyft-paper-band sc-section border-t border-black/10"
      aria-label="Why non-technical business owners choose Shyft Studio"
    >
      <div className="sc-wrap grid gap-12 lg:grid-cols-12 lg:gap-16">
        <div className="space-y-5 lg:col-span-5" data-sc-in>
          <h2 className="sc-display sc-display--lg">
            Built for owners, never web agencies.
          </h2>
          <p className="sc-body">
            Standard builders hand you an empty canvas and technical sidebars. Prompt tools
            guess facts you never gave them. Shyft keeps every detail anchored to your real
            business record.
          </p>
        </div>

        <div className="lg:col-span-7" data-sc-in data-sc-stagger="70">
          <div className="divide-y divide-black/15 border-y border-black/15">
            {OWNERSHIP_PILLARS.map((pillar) => (
              <div
                key={pillar.title}
                className="grid gap-3 py-6 sm:grid-cols-12 sm:items-baseline sm:gap-6"
              >
                <div className="sm:col-span-5">
                  <h3 className="font-serif text-xl font-medium tracking-tight text-[#141916]">
                    {pillar.title}
                  </h3>
                  <p className="mt-1 font-mono text-[11px] uppercase tracking-wider text-[#8C4A2F]">
                    {pillar.proofTag}
                  </p>
                </div>
                <p className="text-sm leading-relaxed text-[#4E5851] sm:col-span-7 sm:text-base">
                  {pillar.description}
                </p>
              </div>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}
