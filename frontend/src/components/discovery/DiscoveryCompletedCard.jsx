import { Link } from "react-router-dom";
import { ArrowRight, CheckCircle2 } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

/**
 * Friendly completion card displayed when all required discovery details are gathered.
 */
export function DiscoveryCompletedCard({ session }) {
  const completedTopics = session?.progress?.completed_topics ?? [];

  return (
    <Card className="border-primary/25 bg-card shadow-xs">
      <CardHeader className="space-y-2 border-b bg-secondary/35">
        <div className="flex items-center gap-2 text-primary">
          <CheckCircle2 className="h-5 w-5" />
          <span className="text-xs font-semibold uppercase tracking-wider">
            Discovery Complete
          </span>
        </div>
        <CardTitle className="font-serif text-2xl font-medium">
          We&apos;re ready to plan {session?.business_name}&apos;s website
        </CardTitle>
        <CardDescription className="text-sm leading-relaxed">
          {session?.completion_message ||
            "Thank you for sharing these details about your business. Everything is saved and ready for website planning."}
        </CardDescription>
      </CardHeader>

      <CardContent className="space-y-5 pt-6">
        {completedTopics.length > 0 && (
          <div className="space-y-2">
            <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
              What we covered together
            </p>
            <div className="flex flex-wrap gap-2">
              {completedTopics.map((topic) => (
                <span
                  key={topic}
                  className="inline-flex items-center gap-1.5 rounded-lg border bg-background px-3 py-1.5 text-xs font-medium text-foreground"
                >
                  <CheckCircle2 className="h-3.5 w-3.5 text-primary" />
                  {topic}
                </span>
              ))}
            </div>
          </div>
        )}

        <div className="flex flex-wrap items-center justify-between gap-3 border-t pt-4">
          <p className="text-xs text-muted-foreground">
            Your conversation and collected details are safely saved.
          </p>
          <div className="flex flex-wrap items-center gap-2.5">
            <Button asChild variant="outline" size="sm">
              <Link to="/dashboard">Dashboard</Link>
            </Button>
            <Button asChild>
              <Link to={`/business-profile/${encodeURIComponent(session?.business_id || "")}`}>
                Review my business profile
                <ArrowRight className="h-4 w-4" />
              </Link>
            </Button>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
