import { CheckCircle2, Sparkles } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";

/**
 * Displays discovery progress bar, current stage, and completed topic labels.
 */
export function DiscoveryProgressPanel({
  businessName,
  progress,
  status,
}) {
  const percentage = progress?.percentage ?? 0;
  const completedTopics = progress?.completed_topics ?? [];
  const currentStage = progress?.current_stage ?? "Getting Started";

  return (
    <Card className="border-border/90 shadow-2xs">
      <CardContent className="space-y-4 p-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="space-y-0.5">
            <div className="flex items-center gap-2 text-xs font-medium text-primary">
              <Sparkles className="h-3.5 w-3.5" />
              <span>{status === "completed" ? "Discovery Complete" : currentStage}</span>
            </div>
            <h2 className="font-serif text-lg font-medium text-foreground">
              {businessName}
            </h2>
          </div>

          <Badge variant={status === "completed" ? "success" : "secondary"}>
            {percentage}% complete
          </Badge>
        </div>

        <div className="h-2 w-full overflow-hidden rounded-full bg-secondary">
          <div
            className="h-full rounded-full bg-primary transition-all duration-300"
            style={{ width: `${percentage}%` }}
          />
        </div>

        {completedTopics.length > 0 && (
          <div className="flex flex-wrap items-center gap-2 pt-1">
            <span className="text-xs font-medium text-muted-foreground">Covered:</span>
            {completedTopics.map((topic) => (
              <span
                key={topic}
                className="inline-flex items-center gap-1 rounded-full border bg-background px-2.5 py-0.5 text-xs text-foreground"
              >
                <CheckCircle2 className="h-3 w-3 text-primary" />
                {topic}
              </span>
            ))}
          </div>
        )}
      </CardContent>
    </Card>
  );
}
