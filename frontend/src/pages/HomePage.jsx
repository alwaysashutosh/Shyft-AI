import { useEffect, useRef, useState } from "react";

import "@/lib/scrollcraft/scrollcraft";
import "@/styles/scrollcraft.scoped.css";
import "@/styles/landing-scrollcraft.css";

import { BenefitsSection } from "@/components/landing/BenefitsSection";
import { FinalCtaSection } from "@/components/landing/FinalCtaSection";
import { HeroSection } from "@/components/landing/HeroSection";
import { JourneyRailSection } from "@/components/landing/JourneyRailSection";
import { LandingNavbar } from "@/components/landing/LandingNavbar";
import { ProblemPinSection } from "@/components/landing/ProblemPinSection";
import { ShowcaseSection } from "@/components/landing/ShowcaseSection";
import { SpecLoomBar } from "@/components/landing/SpecLoomBar";
import { TurnRevealSection } from "@/components/landing/TurnRevealSection";
import { LANDING_SHOWCASE_SPECS } from "@/data/landingShowcaseSpecs";

/**
 * Shyft Studio public landing page powered by the unmodified Scroll-Craft engine.
 * Mounts cleanly inside `.sc-root` and destroys all listeners/loops on unmount so
 * application routes (/onboarding, /discovery, /dashboard, /site/:slug) stay isolated.
 */
export function HomePage() {
  const rootRef = useRef(null);
  const instanceRef = useRef(null);
  const [selectedTradeId, setSelectedTradeId] = useState(LANDING_SHOWCASE_SPECS[0].id);

  useEffect(() => {
    const el = rootRef.current;
    if (!el || typeof window.ScrollCraft?.mount !== "function") {
      return undefined;
    }

    const sc = window.ScrollCraft.mount(el);
    instanceRef.current = sc;

    const rafId = requestAnimationFrame(() => {
      sc.layout?.();
    });

    return () => {
      cancelAnimationFrame(rafId);
      sc.destroy?.();
      instanceRef.current = null;
      document.documentElement.style.removeProperty("--sc-canvas");
      document.documentElement.style.removeProperty("--sc-seg");
      document.documentElement.style.removeProperty("--sc-segp");
    };
  }, []);

  useEffect(() => {
    const rafId = requestAnimationFrame(() => {
      instanceRef.current?.layout?.();
    });
    return () => cancelAnimationFrame(rafId);
  }, [selectedTradeId]);

  return (
    <div ref={rootRef} className="sc-root">
      <span data-sc-progress aria-hidden="true" />
      <div className="sc-grain" aria-hidden="true" />

      <LandingNavbar />

      <main id="top">
        <HeroSection
          selectedTradeId={selectedTradeId}
          onSelectTrade={setSelectedTradeId}
        />
        <ProblemPinSection />
        <TurnRevealSection />
        <JourneyRailSection selectedTradeId={selectedTradeId} />
        <ShowcaseSection
          selectedTradeId={selectedTradeId}
          onSelectTrade={setSelectedTradeId}
        />
        <BenefitsSection />
        <FinalCtaSection />
      </main>

      <SpecLoomBar
        selectedTradeId={selectedTradeId}
        onSelectTrade={setSelectedTradeId}
      />
    </div>
  );
}
