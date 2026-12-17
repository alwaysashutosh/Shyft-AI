import { ErrorAlert } from "@/components/common/ErrorAlert";
import { LoadingState } from "@/components/common/LoadingState";
import { cn } from "@/utils/cn";

/**
 * Consistent workflow page container with built-in header, loading, and error states.
 */
export function PageContainer({
  title,
  description,
  actions,
  isLoading = false,
  loadingMessage = "Loading...",
  error = null,
  onRetry,
  children,
  className,
}) {
  return (
    <div className={cn("space-y-6", className)}>
      {(title || description || actions) && (
        <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
          <div className="space-y-1.5">
            {title && (
              <h1 className="font-serif text-2xl font-medium tracking-tight text-foreground sm:text-3xl">
                {title}
              </h1>
            )}
            {description && (
              <p className="max-w-2xl text-sm leading-relaxed text-muted-foreground sm:text-base">
                {description}
              </p>
            )}
          </div>
          {actions && <div className="shrink-0">{actions}</div>}
        </div>
      )}

      {error && <ErrorAlert message={error} onRetry={onRetry} />}

      {isLoading ? <LoadingState message={loadingMessage} /> : children}
    </div>
  );
}
