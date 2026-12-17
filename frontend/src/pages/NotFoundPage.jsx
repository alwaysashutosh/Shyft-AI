import { Link } from "react-router-dom";
import { AlertCircle } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

export function NotFoundPage() {
  return (
    <Card className="max-w-lg">
      <CardHeader>
        <CardTitle className="flex items-center gap-2 text-xl">
          <AlertCircle className="h-5 w-5 text-destructive" />
          Page Not Found
        </CardTitle>
        <CardDescription>
          The requested route does not exist in Shyft Studio.
        </CardDescription>
      </CardHeader>
      <CardContent>
        <Button asChild size="sm">
          <Link to="/">Go Home</Link>
        </Button>
      </CardContent>
    </Card>
  );
}
