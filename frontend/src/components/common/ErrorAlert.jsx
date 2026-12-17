import { AlertCircle } from "lucide-react";

import { Button } from "@/components/ui/button";
import { cn } from "@/utils/cn";

/**
 * Displays a user-friendly API or workflow error banner with an optional retry action.
 */
export function ErrorAlert({ title = "Something went wrong", message, onRetry, className }) {
  if (!message) return null;

  return (
    <div
      role="alert"
      className={cn(
        "flex flex-col gap-3 rounded-xl border border-destructive/25 bg-destructive/5 p-4 text-sm sm:flex-row sm:items-center sm:justify-between",
        className
      )}
    >
      <div className="flex items-start gap-3">
        <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-destructive" />
        <div className="space-y-0.5">
          <p className="font-semibold text-foreground">{title}</p>
          <p className="text-muted-foreground">{message}</p>
        </div>
      </div>

      {onRetry && (
        <Button type="button" variant="outline" size="sm" onClick={onRetry} className="shrink-0">
          Try again
        </Button>
      )}
    </div>
  );
}
