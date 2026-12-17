import { PROBLEM_ARGUMENTS } from "@/data/scrollCraftContent";

/**
 * Beat 2 (Tension): Pinned 2.6vh thesis stage obeying the Scroll-Craft cue contract:
 * first statement greets (0 0.36 0), middle crossfades (0.28 0.70), closing exits at 1 (0.60 1).
 */
export function ProblemPinSection() {
  return (
    <section
      data-sc-act="pin"
      data-sc-span="2.6"
      aria-label="Why traditional website builders fail small businesses"
    >
      <div data-sc-stage className="shyft-pin-stage">
        {PROBLEM_ARGUMENTS.map((arg, index) => (
          <article
            key={arg.id}
            data-sc-cue={arg.cue}
            className="shyft-pin-cue"
          >
            <p className="sc-label" style={{ color: "#D97A4B" }}>
              {arg.label}
            </p>
            <h2
              className="sc-display sc-display--lg mt-3"
              data-sc-kinetic={index === 0 ? "lines" : undefined}
              style={{ color: "#F5F1E8" }}
            >
              {arg.line}
            </h2>
            <p className="sc-lede mt-5" style={{ color: "#B2BEB6" }}>
              {arg.detail}
            </p>
          </article>
        ))}
      </div>
    </section>
  );
}
