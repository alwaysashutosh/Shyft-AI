import { useEffect, useRef, useState } from "react";

import { LANDING_SHOWCASE_SPECS } from "@/data/landingShowcaseSpecs";
import { TRADE_PHOTO_MEDIA } from "@/data/scrollCraftContent";

const LOOM_STAMPS = [
  { id: "trade", label: "Trade", threshold: 0.0 },
  { id: "story", label: "Dialogue", threshold: 0.2 },
  { id: "profile", label: "Facts", threshold: 0.38 },
  { id: "layout", label: "Journey", threshold: 0.56 },
  { id: "live", label: "/site", threshold: 0.78 },
];

/**
 * Bespoke Signature Interaction: "The Living Conversation Loom".
 * Fixed desktop trace weaving owner dialogue into verified site tokens along scroll progress,
 * synchronized globally with the Hero and Showcase switcher, and stepping back cleanly at Close.
 */
export function SpecLoomBar({ selectedTradeId, onSelectTrade }) {
  const loomRef = useRef(null);
  const pathRef = useRef(null);
  const [activeIndex, setActiveIndex] = useState(0);
  const [hiddenAtClose, setHiddenAtClose] = useState(false);

  const activeSpec =
    LANDING_SHOWCASE_SPECS.find((s) => s.id === selectedTradeId) ||
    LANDING_SHOWCASE_SPECS[0];
  const tradeMeta = TRADE_PHOTO_MEDIA[activeSpec.id] || TRADE_PHOTO_MEDIA.verbena;

  useEffect(() => {
    let raf = 0;
    const totalLen = 220;

    const update = () => {
      raf = 0;
      const max = Math.max(document.documentElement.scrollHeight - window.innerHeight, 1);
      const pct = Math.max(0, Math.min(1, window.scrollY / max));

      if (pathRef.current) {
        pathRef.current.style.strokeDashoffset = (totalLen * (1 - pct)).toFixed(2);
      }

      let nextIdx = 0;
      for (let i = 0; i < LOOM_STAMPS.length; i++) {
        if (pct >= LOOM_STAMPS[i].threshold) nextIdx = i;
      }
      setActiveIndex((prev) => (prev === nextIdx ? prev : nextIdx));

      const nearClose = pct > 0.89;
      setHiddenAtClose((prev) => (prev === nearClose ? prev : nearClose));

      if (loomRef.current) {
        loomRef.current.setAttribute(
          "data-sc-verify-state",
          `${activeSpec.id}:${LOOM_STAMPS[nextIdx].id}:${Math.round(pct * 100)}`
        );
      }
    };

    const onScroll = () => {
      if (!raf) raf = requestAnimationFrame(update);
    };

    update();
    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onScroll, { passive: true });
    return () => {
      if (raf) cancelAnimationFrame(raf);
      window.removeEventListener("scroll", onScroll);
      window.removeEventListener("resize", onScroll);
    };
  }, [activeSpec.id]);

  return (
    <aside
      ref={loomRef}
      aria-label="Conversation to website progress trace"
      data-sc-verify-state={`${activeSpec.id}:trade:0`}
      className="shyft-loom transition-opacity duration-200"
      style={{
        opacity: hiddenAtClose ? 0 : 1,
        pointerEvents: hiddenAtClose ? "none" : "auto",
      }}
    >
      <div className="flex items-center justify-between gap-4 text-[11px]">
        {/* Trade Synchronizer */}
        <div className="flex items-center gap-1" role="group" aria-label="Active example business">
          {LANDING_SHOWCASE_SPECS.map((spec) => {
            const selected = spec.id === activeSpec.id;
            return (
              <button
                key={spec.id}
                type="button"
                onClick={() => onSelectTrade(spec.id)}
                className="cursor-pointer rounded-full px-2.5 py-1 font-medium transition-colors"
                style={{
                  background: selected ? "#D97A4B" : "transparent",
                  color: selected ? "#101512" : "#B2BEB6",
                }}
              >
                {spec.website.website_name.split(" ")[0]}
              </button>
            );
          })}
        </div>

        {/* SVG Scroll-Driven Loom Thread */}
        <div className="hidden items-center gap-3 lg:flex">
          <svg width="110" height="10" viewBox="0 0 220 10" aria-hidden="true">
            <line x1="0" y1="5" x2="220" y2="5" stroke="rgba(245,241,232,0.16)" strokeWidth="2" />
            <line
              ref={pathRef}
              x1="0"
              y1="5"
              x2="220"
              y2="5"
              stroke="#D97A4B"
              strokeWidth="2"
              strokeDasharray="220"
              strokeDashoffset="220"
            />
          </svg>
          <div className="flex items-center gap-2 font-mono">
            {LOOM_STAMPS.map((stamp, idx) => (
              <span
                key={stamp.id}
                style={{
                  color: idx <= activeIndex ? "#F5F1E8" : "#7A877E",
                }}
              >
                {stamp.label}
              </span>
            ))}
          </div>
        </div>

        {/* Grounded Output Target */}
        <span className="truncate font-mono text-[11px] text-[#B2BEB6]">
          {activeIndex >= 2 ? tradeMeta.loomOutput : tradeMeta.loomInput}
        </span>
      </div>
    </aside>
  );
}
