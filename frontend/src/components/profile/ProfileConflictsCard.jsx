import { useState } from "react";
import { AlertTriangle, Check, Loader2 } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";

/**
 * Displays unresolved conflicts between onboarding and discovery for one-click owner resolution.
 */
export function ProfileConflictsCard({ conflicts = [], isSaving, onResolve }) {
  const unresolved = conflicts.filter((c) => c.status === "unresolved");
  const [customValues, setCustomValues] = useState({});

  if (unresolved.length === 0) return null;

  return (
    <Card className="border-amber-300 bg-amber-50/40 shadow-2xs">
      <CardHeader className="pb-4">
        <CardTitle className="flex items-center gap-2 text-lg font-semibold text-amber-950">
          <AlertTriangle className="h-5 w-5 text-amber-700" />
          Please confirm {unresolved.length} conflicting detail{unresolved.length > 1 ? "s" : ""}
        </CardTitle>
        <CardDescription className="text-amber-900/80">
          We noticed slightly different information between your initial setup and your discovery conversation. Choose which one you&apos;d like on your website.
        </CardDescription>
      </CardHeader>

      <CardContent className="space-y-4">
        {unresolved.map((conflict) => {
          const customVal = customValues[conflict.conflict_id] ?? "";
          return (
            <div
              key={conflict.conflict_id}
              className="space-y-3 rounded-xl border bg-card p-4 shadow-2xs"
            >
              <p className="text-sm font-semibold text-foreground">{conflict.label}</p>

              <div className="grid gap-3 sm:grid-cols-2">
                <div className="flex flex-col justify-between gap-3 rounded-lg border bg-background p-3">
                  <div>
                    <p className="text-[11px] font-medium uppercase tracking-wider text-muted-foreground">
                      From initial setup
                    </p>
                    <p className="mt-1 text-sm font-medium text-foreground">
                      {String(conflict.onboarding_value)}
                    </p>
                  </div>
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    disabled={isSaving}
                    onClick={() =>
                      onResolve({
                        conflict_id: conflict.conflict_id,
                        resolution_choice: "onboarding",
                      })
                    }
                  >
                    <Check className="h-3.5 w-3.5" />
                    Use this
                  </Button>
                </div>

                <div className="flex flex-col justify-between gap-3 rounded-lg border bg-background p-3">
                  <div>
                    <p className="text-[11px] font-medium uppercase tracking-wider text-muted-foreground">
                      From discovery chat
                    </p>
                    <p className="mt-1 text-sm font-medium text-foreground">
                      {String(conflict.discovery_value)}
                    </p>
                  </div>
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    disabled={isSaving}
                    onClick={() =>
                      onResolve({
                        conflict_id: conflict.conflict_id,
                        resolution_choice: "discovery",
                      })
                    }
                  >
                    <Check className="h-3.5 w-3.5" />
                    Use this
                  </Button>
                </div>
              </div>

              <div className="flex flex-col gap-2 pt-1 sm:flex-row">
                <Input
                  value={customVal}
                  onChange={(e) =>
                    setCustomValues((prev) => ({
                      ...prev,
                      [conflict.conflict_id]: e.target.value,
                    }))
                  }
                  placeholder={`Or enter another ${conflict.label.toLowerCase()}...`}
                  disabled={isSaving}
                />
                <Button
                  type="button"
                  size="sm"
                  disabled={isSaving || !customVal.trim()}
                  onClick={() =>
                    onResolve({
                      conflict_id: conflict.conflict_id,
                      resolution_choice: "custom",
                      custom_value: customVal.trim(),
                    })
                  }
                  className="shrink-0"
                >
                  {isSaving ? <Loader2 className="h-4 w-4 animate-spin" /> : "Save custom"}
                </Button>
              </div>
            </div>
          );
        })}
      </CardContent>
    </Card>
  );
}
