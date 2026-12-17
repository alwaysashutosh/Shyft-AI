import { Link } from "react-router-dom";

import { BrandLogo } from "@/components/common/BrandLogo";

/**
 * Responsive footer shared across the landing page and application shell.
 */
export function Footer() {
  return (
    <footer className="border-t border-border/80 bg-background py-10">
      <div className="mx-auto flex max-w-[78rem] flex-col items-start justify-between gap-6 px-4 text-xs text-muted-foreground sm:flex-row sm:items-center sm:px-6 lg:px-8">
        <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:gap-4">
          <BrandLogo to="/" />
          <span className="max-w-xs sm:max-w-none">
            Websites crafted around verified business stories — without prompts or templates.
          </span>
        </div>

        <nav aria-label="Footer navigation" className="flex flex-wrap items-center gap-6 font-medium">
          <Link to="/onboarding" className="transition-colors hover:text-foreground">
            Create website
          </Link>
          <Link to="/discovery" className="transition-colors hover:text-foreground">
            Discovery
          </Link>
          <Link to="/dashboard" className="transition-colors hover:text-foreground">
            Dashboard
          </Link>
        </nav>
      </div>
    </footer>
  );
}
