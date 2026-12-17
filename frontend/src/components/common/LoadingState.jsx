import { Loader2 } from "lucide-react";

import { cn } from "@/utils/cn";

/**
 * Consistent loading indicator for page transitions and async workflow states.
 */
export function LoadingState({ message = "Loading...", className }) {
  return (
    <div
      role="status"
      aria-live="polite"
      className={cn(
        "flex min-h-[220px] flex-col items-center justify-center gap-3 rounded-xl border bg-card p-8 text-center",
        className
      )}
    >
      <Loader2 className="h-6 w-6 animate-spin text-primary" />
      <p className="text-sm text-muted-foreground">{message}</p>
    </div>
  );
}
