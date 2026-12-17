import { useRef } from "react";
import { Link } from "react-router-dom";
import { ArrowRight } from "lucide-react";

/**
 * Beat 7 (Commitment Resolve — 1.25vh, final element on page):
 * Pinned spotlight stage holding a single "0.06" hold cue + magnetic CTA + resolved footer
 * so the closing frame never fades empty or leaves dead tail below it.
 */
export function FinalCtaSection() {
  const actRef = useRef(null);

  // Per Scroll-Craft verify.md: center pinned closing stage on keyboard focusin so focus
  // always lands cleanly on a visible control rather than barely above the pin threshold.
  const handleFocusIn = () => {
    const el = actRef.current;
    if (!el) return;
    const rect = el.getBoundingClientRect();
    const docTop = rect.top + window.scrollY;
    const targetY = docTop + Math.max(el.offsetHeight - window.innerHeight, 0) * 0.55;
    if (Math.abs(window.scrollY - targetY) > window.innerHeight * 0.25) {
      window.scrollTo({ top: targetY, behavior: "instant" });
    }
  };

  return (
    <section
      ref={actRef}
      data-sc-act="pin"
      data-sc-span="1.25"
      onFocus={handleFocusIn}
      aria-label="Start building your business website"
    >
      <div
        data-sc-stage
        data-sc-spotlight
        className="shyft-close-stage"
      >
        <div
          className="sc-wrap flex flex-1 flex-col items-start justify-center gap-7"
          data-sc-cue="0.06"
        >
          <h2 className="sc-display sc-display--lg max-w-3xl text-[#F5F1E8]">
            Give your business a calm, credible home online.
          </h2>
          <p className="sc-lede max-w-xl" style={{ color: "#B2BEB6" }}>
            Begin with guided business onboarding, review your extracted profile, and publish at
            your own pace.
          </p>

          <div className="flex flex-wrap items-center gap-3.5">
            <Link
              to="/onboarding"
              className="shyft-cta"
              data-sc-magnet="0.24"
              data-sc-rise="0"
            >
              Create my website
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </Link>
            <Link to="/dashboard" className="shyft-cta shyft-cta--ghost">
              Open Dashboard
            </Link>
          </div>
        </div>

        {/* Resolved Ground Footer integrated directly inside closing stage */}
        <footer className="border-t border-white/12 bg-[#0B110E]/80 py-6 text-xs text-[#9EABA2]">
          <div className="sc-wrap flex flex-col items-start justify-between gap-4 sm:flex-row sm:items-center">
            <div className="flex flex-wrap items-center gap-3">
              <span className="font-semibold text-[#F5F1E8]">Shyft Studio</span>
              <span>
                Websites crafted from verified owner conversations, without prompts or code.
              </span>
            </div>

            <nav aria-label="Footer navigation" className="flex flex-wrap items-center gap-6 font-medium">
              <Link to="/onboarding" className="transition-colors hover:text-[#F5F1E8]">
                Create my website
              </Link>
              <Link to="/discovery" className="transition-colors hover:text-[#F5F1E8]">
                Discovery
              </Link>
              <Link to="/dashboard" className="transition-colors hover:text-[#F5F1E8]">
                Dashboard
              </Link>
            </nav>
          </div>
        </footer>
      </div>
    </section>
  );
}
