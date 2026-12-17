import { Link } from "react-router-dom";
import { ArrowRight } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";

/**
 * Reusable Phase 1 placeholder card representing upcoming route screens.
 */
export function PlaceholderPageCard({
  routePath,
  title,
  description,
  icon: Icon,
  nextRoute,
  nextLabel,
  plannedScope = [],
}) {
  return (
    <Card className="max-w-3xl">
      <CardHeader className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2.5">
            {Icon && (
              <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-primary/10 text-primary">
                <Icon className="h-5 w-5" />
              </div>
            )}
            <div>
              <CardTitle className="text-xl">{title}</CardTitle>
              <p className="text-xs font-mono text-muted-foreground">{routePath}</p>
            </div>
          </div>
          <Badge variant="outline">Phase 1 Placeholder</Badge>
        </div>
        <CardDescription className="text-sm leading-relaxed">
          {description}
        </CardDescription>
      </CardHeader>

      {plannedScope.length > 0 && (
        <CardContent>
          <p className="mb-2 text-xs font-semibold uppercase tracking-wider text-muted-foreground">
            Planned for upcoming phases
          </p>
          <ul className="space-y-1.5 text-sm text-muted-foreground">
            {plannedScope.map((item) => (
              <li key={item} className="flex items-start gap-2">
                <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-primary/60" />
                <span>{item}</span>
              </li>
            ))}
          </ul>
        </CardContent>
      )}

      {nextRoute && nextLabel && (
        <CardFooter>
          <Button asChild variant="outline" size="sm">
            <Link to={nextRoute}>
              {nextLabel}
              <ArrowRight className="h-4 w-4" />
            </Link>
          </Button>
        </CardFooter>
      )}
    </Card>
  );
}
