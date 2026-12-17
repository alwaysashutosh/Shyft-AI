import heroBakeryImg from "@/assets/landing/hero-bakery-plate.webp";
import showcaseClinicImg from "@/assets/landing/showcase-clinic-plate.webp";
import showcaseStudioImg from "@/assets/landing/showcase-studio-plate.webp";
import turnOwnerImg from "@/assets/landing/turn-conversation-owner.webp";

export const TRADE_PHOTO_MEDIA = {
  verbena: {
    image: heroBakeryImg,
    alt: "Artisan baker dusting flour over warm crusty sourdough loaves on dark slate in golden morning window light",
    city: "Koregaon Park, Pune",
    loomInput: "Morning loaves, custom celebration cakes, and single-estate coffee.",
    loomOutput: "/site/verbena (Menu, Story, Visit)",
  },
  arogya: {
    image: showcaseClinicImg,
    alt: "Quiet modern dental clinic lounge with pale travertine reception desk, warm oak cabinetry, and morning sunlight",
    city: "Indiranagar, Bengaluru",
    loomInput: "Gentle family dentistry, pediatric visits, and clear care plans.",
    loomOutput: "/site/arogya-care (Clinic, Treatments, Book)",
  },
  kora: {
    image: showcaseStudioImg,
    alt: "Interior architecture worktable displaying natural limestone samples, brushed brass, oiled teak wood, and raw linen swatches",
    city: "Bandra West, Mumbai",
    loomInput: "Residential interiors in natural timber, lime plaster, and stone.",
    loomOutput: "/site/kora-studio (Studio, Practice, Inquire)",
  },
};

export const TURN_DOCUMENTARY_MEDIA = {
  image: turnOwnerImg,
  alt: "Neighborhood business owner sitting at an oiled wooden table speaking naturally beside an open notebook and ceramic cup",
};

export const PROBLEM_ARGUMENTS = [
  {
    id: "toggles",
    cue: "0 0.36 0 0.16",
    label: "Blank-canvas fatigue",
    line: "Most owners spend Sunday nights fighting hundreds of layout toggles.",
    detail: "Drag-and-drop tools assume you want to become a web designer after closing the shop.",
  },
  {
    id: "slop",
    cue: "0.28 0.68 0.18 0.16",
    label: "Invented claims",
    line: "Or staring at an empty prompt box that fabricates fake customer reviews.",
    detail: "Generic generators invent opening hours, phone numbers, and promises your business never made.",
  },
  {
    id: "relief",
    cue: "0.58 1 0.16 0.08",
    label: "Plain conversation",
    line: "You already know your business. Your tools should do the organizing.",
    detail: "Shyft interviews you one clear question at a time, then structures every page honestly.",
  },
];

export const JOURNEY_STAGES = [
  {
    id: "onboarding",
    title: "Onboarding",
    subtitle: "Business identity in three plain steps",
    summary: "Enter your trade category, neighborhood city, primary goal, and verified contact info. Zero jargon.",
    schemaBadge: "POST /api/v1/businesses",
    exampleNote: "Trade, City & Goal saved",
  },
  {
    id: "discovery",
    title: "AI Discovery",
    subtitle: "Adaptive interview with zero prompts",
    summary: "Shyft asks one calm question at a time tailored to your industry, remembering every prior answer.",
    schemaBadge: "Conversational interview",
    exampleNote: "Topics adapt per trade",
  },
  {
    id: "profile",
    title: "Business Profile",
    subtitle: "Verified facts with source provenance",
    summary: "Onboarding records and discovery replies merge into an owner-reviewed profile flagging any conflicts.",
    schemaBadge: "Provenance & readiness check",
    exampleNote: "Never fabricates numbers",
  },
  {
    id: "generation",
    title: "Website Generation",
    subtitle: "Pages, sections, and coherent theme tokens",
    summary: "Confirmed profile facts shape structured multi-page navigation, palette roles, and honest copy.",
    schemaBadge: "Approved section registry",
    exampleNote: "Multi-page draft created",
  },
  {
    id: "editor",
    title: "Visual Editor",
    subtitle: "Direct inline edits & real photo uploads",
    summary: "Click any headline to refine wording, reorder sections, swap imagery, undo mistakes, and restore snapshots.",
    schemaBadge: "Auto-save & version history",
    exampleNote: "Full control before launch",
  },
  {
    id: "publishing",
    title: "Publishing",
    subtitle: "Immutable live snapshots at your own slug",
    summary: "Publish to a clean shareable address while keeping future draft revisions safely private until republished.",
    schemaBadge: "/site/:slug",
    exampleNote: "Live site stays stable",
  },
];

export const OWNERSHIP_PILLARS = [
  {
    title: "Grounded strictly in owner facts",
    description:
      "Every phone line, service item, address, and opening hour traces directly back to what you entered or confirmed in discovery.",
    proofTag: "Zero invented testimonials or claims",
  },
  {
    title: "Shaped around how your trade operates",
    description:
      "A family dental clinic foregrounds treatments and appointments; a neighborhood bakery foregrounds fresh daily items and walk-in hours.",
    proofTag: "Adaptive structure across 7 trades",
  },
  {
    title: "Draft freely after going live",
    description:
      "Published addresses lock an immutable snapshot for visitors, letting you edit copy and photos privately in future drafts.",
    proofTag: "Versioned snapshots & instant unpublish",
  },
];
