import { useRef, useState } from "react";
import { useGSAP } from "@gsap/react";
import { gsap } from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import {
  Check,
  Compass,
  Globe,
  MessageSquareText,
  Paintbrush,
  Sparkles,
} from "lucide-react";

import { cn } from "@/utils/cn";

gsap.registerPlugin(ScrollTrigger, useGSAP);

const PIPELINE_STAGES = [
  {
    id: "business-info",
    step: "01",
    title: "Business information",
    subtitle: "Share your name, trade, city, and primary goal",
    description:
      "Start with plain details you already know by heart—no wireframes or technical jargon.",
    icon: Compass,
    previewTitle: "Verbena Sourdough & Cafe",
    previewMeta: "Restaurant / Cafe · Pune, India",
    previewItems: [
      { label: "Primary Goal", value: "Showcase offerings & receive orders" },
      { label: "Location", value: "Koregaon Park, Pune" },
      { label: "Contact", value: "Verified business phone & email" },
    ],
  },
  {
    id: "ai-discovery",
    step: "02",
    title: "AI discovery interview",
    subtitle: "Adaptive questions tailored to your industry",
    description:
      "Shyft asks one clear question at a time—following up on what makes your shop, clinic, or studio stand out.",
    icon: MessageSquareText,
    previewTitle: "Conversational Discovery",
    previewMeta: "Tailored to Restaurant / Cafe",
    previewItems: [
      { label: "Shyft asks", value: "What specialties do customers ask for first?" },
      { label: "Your reply", value: "24-hour fermented loaves and custom celebration cakes." },
      { label: "Extracted", value: "Verified Menu & USP Profile" },
    ],
  },
  {
    id: "website-generation",
    step: "03",
    title: "Website generation",
    subtitle: "Structured pages, grounded copy, and design tokens",
    description:
      "Your confirmed business profile is transformed into multi-page sections and a coherent palette without invented claims.",
    icon: Sparkles,
    previewTitle: "Generated Specification v1",
    previewMeta: "Warm Artisan Theme · 3 Pages",
    previewItems: [
      { label: "Planned Pages", value: "Home (/), Menu (/menu), Visit (/contact)" },
      { label: "Theme Tokens", value: "Fraunces + Plus Jakarta Sans · Terracotta & Ivory" },
      { label: "Fact Guard", value: "Zero fabricated testimonials, hours, or prices" },
    ],
  },
  {
    id: "visual-editing",
    step: "04",
    title: "Visual editing",
    subtitle: "Edit text inline, upload photos, and refine colors",
    description:
      "Click directly onto any headline to reword it, reorder or toggle sections, and upload real business photos anytime.",
    icon: Paintbrush,
    previewTitle: "Three-Panel Studio Editor",
    previewMeta: "Desktop · Tablet · Mobile Viewports",
    previewItems: [
      { label: "Inline Text", value: "Direct canvas editing with undo/redo" },
      { label: "Media Assets", value: "Verified PNG/JPG/WEBP photo uploads" },
      { label: "Safety", value: "Auto-save + version history restore" },
    ],
  },
  {
    id: "publishing",
    step: "05",
    title: "One-click publishing",
    subtitle: "Custom public slug and immutable live snapshots",
    description:
      "Go live at your shareable /site/:slug link while continuing to refine future drafts privately behind the scenes.",
    icon: Globe,
    previewTitle: "Live Published Website",
    previewMeta: "Snapshot #1 · /site/verbena-cafe",
    previewItems: [
      { label: "Public URL", value: "shyft.studio/site/verbena-cafe" },
      { label: "Snapshot Lock", value: "Draft edits stay private until republished" },
      { label: "SEO Metadata", value: "Per-page titles, descriptions & Open Graph" },
    ],
  },
];

/**
 * Interactive five-stage product pipeline visualization.
 */
export function HowItWorksSection() {
  const sectionRef = useRef(null);
  const [activeIndex, setActiveIndex] = useState(0);
  const activeStage = PIPELINE_STAGES[activeIndex];
  const ActiveIcon = activeStage.icon;

  useGSAP(
    () => {
      if (window.matchMedia?.("(prefers-reduced-motion: reduce)").matches) return;
      gsap.from(".pipeline-reveal", {
        y: 22,
        opacity: 0,
        duration: 0.7,
        stagger: 0.08,
        ease: "power3.out",
        clearProps: "transform,opacity",
        scrollTrigger: {
          trigger: sectionRef.current,
          start: "top 82%",
          once: true,
        },
      });
    },
    { scope: sectionRef }
  );

  return (
    <section
      id="how-it-works"
      ref={sectionRef}
      className="border-b border-border/80 bg-background py-20 sm:py-28"
    >
      <div className="mx-auto max-w-[78rem] px-4 sm:px-6 lg:px-8">
        <div className="pipeline-reveal max-w-2xl space-y-3">
          <p className="text-xs font-semibold uppercase tracking-[0.18em] text-primary">
            How It Works
          </p>
          <h2 className="font-serif text-[clamp(2rem,3.6vw,3rem)] leading-[1.1] font-medium tracking-tight text-foreground">
            From your answers to a live address, in five calm steps.
          </h2>
        </div>

        <div className="mt-12 grid items-start gap-8 lg:grid-cols-12 lg:gap-12">
          {/* Left Interactive Step Selector */}
          <div className="pipeline-reveal relative space-y-2 lg:col-span-6">
            {PIPELINE_STAGES.map((stage, idx) => {
              const isSelected = idx === activeIndex;
              const Icon = stage.icon;
              return (
                <button
                  key={stage.id}
                  type="button"
                  onClick={() => setActiveIndex(idx)}
                  aria-current={isSelected ? "step" : undefined}
                  className={cn(
                    "group flex w-full cursor-pointer items-start gap-4 rounded-2xl border p-4 text-left transition-all duration-200",
                    isSelected
                      ? "border-primary/40 bg-card shadow-sm"
                      : "border-transparent bg-transparent hover:border-border/80 hover:bg-card/60"
                  )}
                >
                  <div
                    className={cn(
                      "flex h-10 w-10 shrink-0 items-center justify-center rounded-xl transition-colors",
                      isSelected
                        ? "bg-primary text-primary-foreground"
                        : "bg-secondary text-muted-foreground group-hover:text-foreground"
                    )}
                  >
                    <Icon className="h-4 w-4" />
                  </div>
                  <div className="min-w-0 flex-1">
                    <div className="flex items-center justify-between gap-2">
                      <h3 className="text-sm font-semibold text-foreground sm:text-base">
                        {stage.title}
                      </h3>
                      <span className="font-mono text-[11px] font-medium text-muted-foreground">
                        {stage.step}
                      </span>
                    </div>
                    <p className="mt-0.5 text-xs text-muted-foreground sm:text-sm">
                      {stage.subtitle}
                    </p>
                    {isSelected && (
                      <p className="mt-2.5 text-xs leading-relaxed text-foreground/85 sm:text-sm">
                        {stage.description}
                      </p>
                    )}
                  </div>
                </button>
              );
            })}
          </div>

          {/* Right Synchronized Product Stage Panel */}
          <div className="pipeline-reveal lg:sticky lg:top-24 lg:col-span-6">
            <div className="studio-frame-shadow overflow-hidden rounded-[1.375rem] border bg-card">
              <div className="flex items-center justify-between border-b bg-secondary/45 px-5 py-3.5">
                <div className="flex items-center gap-2.5">
                  <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary text-primary-foreground">
                    <ActiveIcon className="h-4 w-4" />
                  </div>
                  <div>
                    <p className="text-xs font-semibold text-foreground">
                      Stage {activeStage.step} · {activeStage.title}
                    </p>
                    <p className="text-[11px] text-muted-foreground">
                      {activeStage.previewMeta}
                    </p>
                  </div>
                </div>
                <div className="flex gap-1">
                  {PIPELINE_STAGES.map((st, idx) => (
                    <span
                      key={st.id}
                      className={cn(
                        "h-1.5 rounded-full transition-all duration-300",
                        idx === activeIndex ? "w-5 bg-primary" : "w-1.5 bg-border"
                      )}
                    />
                  ))}
                </div>
              </div>

              <div className="space-y-4 p-6 sm:p-8">
                <h3 className="font-serif text-2xl font-medium text-foreground">
                  {activeStage.previewTitle}
                </h3>

                <div className="space-y-2.5">
                  {activeStage.previewItems.map((item) => (
                    <div
                      key={item.label}
                      className="flex items-start gap-3 rounded-xl border bg-background px-4 py-3"
                    >
                      <span className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-accent text-primary">
                        <Check className="h-3 w-3" />
                      </span>
                      <div className="min-w-0">
                        <p className="text-[11px] font-semibold uppercase tracking-wider text-muted-foreground">
                          {item.label}
                        </p>
                        <p className="mt-0.5 text-sm font-medium text-foreground">
                          {item.value}
                        </p>
                      </div>
                    </div>
                  ))}
                </div>

                {/* Progress Indicator Footer */}
                <div className="flex items-center justify-between border-t pt-4 text-xs text-muted-foreground">
                  <span>Click any step on the left to inspect</span>
                  <span className="font-mono font-medium text-primary">
                    {activeIndex + 1} / {PIPELINE_STAGES.length}
                  </span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
