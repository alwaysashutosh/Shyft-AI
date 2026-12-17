import { AboutSection } from "@/components/website/sections/AboutSection";
import { BookingSection } from "@/components/website/sections/BookingSection";
import { ContactSection } from "@/components/website/sections/ContactSection";
import { CTASection } from "@/components/website/sections/CTASection";
import { FAQSection } from "@/components/website/sections/FAQSection";
import { FeaturesSection } from "@/components/website/sections/FeaturesSection";
import { FooterSection } from "@/components/website/sections/FooterSection";
import { GallerySection } from "@/components/website/sections/GallerySection";
import { HeroSection } from "@/components/website/sections/HeroSection";
import { LocationSection } from "@/components/website/sections/LocationSection";
import { MenuSection } from "@/components/website/sections/MenuSection";
import { OpeningHoursSection } from "@/components/website/sections/OpeningHoursSection";
import { PricingSection } from "@/components/website/sections/PricingSection";
import { ProductsSection } from "@/components/website/sections/ProductsSection";
import { ServicesSection } from "@/components/website/sections/ServicesSection";
import { TeamSection } from "@/components/website/sections/TeamSection";
import { TestimonialsSection } from "@/components/website/sections/TestimonialsSection";

/**
 * Controlled component registry mapping approved Phase 5 section types to React components.
 * Prevents arbitrary component imports or dynamic code execution.
 */
export const SECTION_REGISTRY = Object.freeze({
  hero: HeroSection,
  about: AboutSection,
  services: ServicesSection,
  products: ProductsSection,
  menu: MenuSection,
  features: FeaturesSection,
  gallery: GallerySection,
  testimonials: TestimonialsSection,
  team: TeamSection,
  pricing: PricingSection,
  faq: FAQSection,
  opening_hours: OpeningHoursSection,
  booking: BookingSection,
  contact: ContactSection,
  location: LocationSection,
  cta: CTASection,
  footer: FooterSection,
});

export function getSectionComponent(sectionType) {
  if (typeof sectionType !== "string") return null;
  return SECTION_REGISTRY[sectionType] || null;
}
