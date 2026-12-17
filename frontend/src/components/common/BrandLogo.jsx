import { Link } from "react-router-dom";

import { cn } from "@/utils/cn";

/**
 * Shyft Studio brand mark and wordmark.
 */
export function BrandLogo({ to = "/", className }) {
  return (
    <Link
      to={to}
      className={cn(
        "inline-flex items-center gap-2.5 font-semibold tracking-tight text-foreground transition-opacity hover:opacity-85",
        className
      )}
    >
      <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary text-sm font-semibold text-primary-foreground shadow-2xs">
        S
      </span>
      <span className="text-base tracking-tight">
        Shyft <span className="font-normal text-muted-foreground">Studio</span>
      </span>
    </Link>
  );
}
