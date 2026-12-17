import { TURN_DOCUMENTARY_MEDIA } from "@/data/scrollCraftContent";

/**
 * Beat 3 (Calm Relief / Authored Quiet Turn):
 * Warm alabaster contrast band introducing a wide documentary reveal before the horizontal Peak.
 */
export function TurnRevealSection() {
  return (
    <section
      id="turn"
      data-sc-act="flow"
      className="shyft-paper-band sc-section border-y border-black/10"
      aria-label="Grounded business discovery approach"
    >
      <div className="sc-wrap shyft-turn-grid">
        <div className="sc-stack" data-sc-in data-sc-stagger="65">
          <h2 className="sc-display sc-display--lg">
            One honest conversation replaces every blank template.
          </h2>
          <p className="sc-body">
            Instead of asking you to drag boxes or write clever AI prompts, Shyft interviews
            you one clear question at a time about your customers, services, and city.
          </p>
          <p className="sc-body">
            Every phone line, address, service item, and opening hour comes straight from your
            verified answers, never invented to fill empty layout slots.
          </p>
        </div>

        <figure
          data-sc-reveal="left"
          data-sc-reveal-at="0.10 0.56"
          className="overflow-hidden rounded-[20px] border border-black/10 shadow-[0_24px_60px_-20px_rgba(20,25,22,0.22)]"
        >
          <img
            src={TURN_DOCUMENTARY_MEDIA.image}
            alt={TURN_DOCUMENTARY_MEDIA.alt}
            width="1600"
            height="900"
            loading="lazy"
            className="aspect-video w-full object-cover"
          />
        </figure>
      </div>
    </section>
  );
}
