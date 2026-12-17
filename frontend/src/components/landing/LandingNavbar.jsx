import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, Menu, X } from "lucide-react";

import { cn } from "@/utils/cn";

const LANDING_LINKS = [
  { label: "Method", href: "#turn" },
  { label: "Journey", href: "#journey" },
  { label: "Showcase", href: "#showcase" },
];

/**
 * Architectural top navigation bar scoped for the Scroll-Craft marketing page.
 */
export function LandingNavbar() {
  const [mobileOpen, setMobileOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);

  useEffect(() => {
    const onScroll = () => {
      setScrolled(window.scrollY > 24);
    };
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  useEffect(() => {
    if (!mobileOpen) return undefined;
    const onKeyDown = (e) => {
      if (e.key === "Escape") setMobileOpen(false);
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [mobileOpen]);

  return (
    <header className={cn("shyft-nav", scrolled && "shyft-nav--scrolled")}>
      <div className="mx-auto flex h-16 max-w-[82rem] items-center justify-between px-5 sm:px-8">
        <Link
          to="/"
          className="inline-flex items-center gap-2.5 text-sm font-semibold tracking-tight text-[#F5F1E8] transition-opacity hover:opacity-85"
        >
          <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-[#D97A4B] text-sm font-bold text-[#101512]">
            S
          </span>
          <span className="text-base tracking-tight">
            Shyft <span className="font-normal text-[#B2BEB6]">Studio</span>
          </span>
        </Link>

        <nav
          aria-label="Landing navigation"
          className="hidden items-center gap-8 md:flex"
        >
          {LANDING_LINKS.map((item) => (
            <a
              key={item.href}
              href={item.href}
              className="py-1 text-sm font-medium text-[#B2BEB6] transition-colors hover:text-[#F5F1E8]"
            >
              {item.label}
            </a>
          ))}
        </nav>

        <div className="hidden items-center gap-3 md:flex">
          <Link
            to="/dashboard"
            className="rounded-full px-3 py-1.5 text-sm font-medium text-[#C5D0C9] transition-colors hover:text-[#F5F1E8]"
          >
            Dashboard
          </Link>
          <Link to="/onboarding" className="shyft-cta">
            Create my website
            <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
          </Link>
        </div>

        <button
          type="button"
          className="inline-flex h-10 w-10 items-center justify-center rounded-lg border border-white/15 bg-white/5 text-[#F5F1E8] md:hidden"
          onClick={() => setMobileOpen((prev) => !prev)}
          aria-expanded={mobileOpen}
          aria-label={mobileOpen ? "Close menu" : "Open menu"}
        >
          {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>
      </div>

      {/* Mobile Navigation Drawer */}
      <div
        className={cn(
          "overflow-hidden border-t border-white/10 bg-[#0E1512] transition-all duration-200 md:hidden",
          mobileOpen ? "max-h-80 opacity-100" : "pointer-events-none max-h-0 border-t-0 opacity-0"
        )}
      >
        <nav aria-label="Mobile landing navigation" className="flex flex-col gap-1 px-5 py-4">
          {LANDING_LINKS.map((item) => (
            <a
              key={item.href}
              href={item.href}
              onClick={() => setMobileOpen(false)}
              className="rounded-lg px-3 py-2.5 text-sm font-medium text-[#C5D0C9] transition-colors hover:bg-white/5 hover:text-[#F5F1E8]"
            >
              {item.label}
            </a>
          ))}
          <Link
            to="/dashboard"
            onClick={() => setMobileOpen(false)}
            className="rounded-lg px-3 py-2.5 text-sm font-medium text-[#C5D0C9] transition-colors hover:bg-white/5 hover:text-[#F5F1E8]"
          >
            Dashboard
          </Link>
          <Link
            to="/onboarding"
            onClick={() => setMobileOpen(false)}
            className="shyft-cta mt-2 w-full justify-center"
          >
            Create my website
            <ArrowRight className="h-4 w-4" aria-hidden="true" />
          </Link>
        </nav>
      </div>
    </header>
  );
}
