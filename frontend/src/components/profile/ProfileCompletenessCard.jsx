import { Link } from "react-router-dom";
import { AlertCircle, ArrowRight, CheckCircle2, Loader2, RefreshCw } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";

/**
 * Displays overall profile completeness, missing items, refresh, and confirmation CTA.
 */
export function ProfileCompletenessCard({
  businessId,
  completeness,
  conflicts,
  version,
  isConfirmed,
  isRefreshing,
  isConfirming,
  onRefresh,
  onConfirm,
}) {
  const percentage = completeness?.overall_percentage ?? 0;
  const isReady = Boolean(completeness?.is_ready_for_generation);
  const missingRequired = completeness?.missing_required_labels ?? [];
  const missingOptional = completeness?.missing_optional_labels ?? [];
  const unresolvedCount = (conflicts ?? completeness?.conflicts ?? []).filter(
    (c) => c.status === "unresolved"
  ).length;

  return (
    <Card className="border-border/90 shadow-2xs">
      <CardContent className="space-y-4 p-5 sm:p-6">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div className="space-y-1">
            <div className="flex flex-wrap items-center gap-2">
              <Badge variant={isConfirmed ? "success" : isReady ? "success" : "warning"}>
                {isConfirmed
                  ? "Confirmed & Ready"
                  : isReady
                    ? "Ready for Website Generation"
                    : "Needs Your Review"}
              </Badge>
              <Badge variant="outline">Saved draft #{version}</Badge>
            </div>
            <p className="text-sm text-muted-foreground">
              {isConfirmed
                ? "Your business profile is approved and ready for website creation in the next step."
                : isReady
                  ? "Everything needed for your website is in place. Review any details below or confirm when ready."
                  : "Please review any flagged conflicts or fill in the missing details below."}
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={onRefresh}
              disabled={isRefreshing || isConfirming}
            >
              <RefreshCw className={`h-4 w-4 ${isRefreshing ? "animate-spin" : ""}`} />
              Refresh profile
            </Button>

            {!isConfirmed ? (
              <Button
                type="button"
                size="sm"
                onClick={onConfirm}
                disabled={!isReady || isConfirming || isRefreshing}
              >
                {isConfirming ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" />
                    Confirming...
                  </>
                ) : (
                  <>
                    <CheckCircle2 className="h-4 w-4" />
                    Confirm &amp; mark ready
                  </>
                )}
              </Button>
            ) : (
              businessId && (
                <Button asChild size="sm">
                  <Link to={`/website-generation/${encodeURIComponent(businessId)}`}>
                    Generate website
                    <ArrowRight className="h-4 w-4" />
                  </Link>
                </Button>
              )
            )}
          </div>
        </div>

        {/* Completeness progress bar */}
        <div className="space-y-1.5">
          <div className="flex items-center justify-between text-xs font-medium text-muted-foreground">
            <span>Profile completeness</span>
            <span className="text-foreground">{percentage}%</span>
          </div>
          <div className="h-2 w-full overflow-hidden rounded-full bg-secondary">
            <div
              className="h-full rounded-full bg-primary transition-all duration-300"
              style={{ width: `${percentage}%` }}
            />
          </div>
        </div>

        {(missingRequired.length > 0 || unresolvedCount > 0 || missingOptional.length > 0) && (
          <div className="grid gap-3 pt-1 sm:grid-cols-2">
            {(missingRequired.length > 0 || unresolvedCount > 0) && (
              <div className="rounded-xl border border-amber-200 bg-amber-50/70 p-3.5 text-xs">
                <p className="flex items-center gap-1.5 font-semibold text-amber-900">
                  <AlertCircle className="h-3.5 w-3.5" />
                  Required before website creation
                </p>
                <ul className="mt-2 space-y-1 text-amber-800">
                  {unresolvedCount > 0 && (
                    <li>
                      Resolve {unresolvedCount} conflicting detail{unresolvedCount > 1 ? "s" : ""} below
                    </li>
                  )}
                  {missingRequired.map((label) => (
                    <li key={label}>{label}</li>
                  ))}
                </ul>
              </div>
            )}

            {missingOptional.length > 0 && (
              <div className="rounded-xl border bg-background p-3.5 text-xs">
                <p className="font-semibold text-foreground">Optional details you can add</p>
                <p className="mt-1.5 leading-relaxed text-muted-foreground">
                  {missingOptional.join(" · ")}
                </p>
              </div>
            )}
          </div>
        )}
      </CardContent>
    </Card>
  );
}
