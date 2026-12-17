import { Badge } from "@/components/ui/badge";

/**
 * Displays a concise status indicator badge with an optional icon.
 */
export function StatusIndicator({ label, status, variant = "secondary", icon: Icon }) {
  return (
    <Badge variant={variant} className="gap-1.5 px-2.5 py-1">
      {Icon && <Icon className="h-3.5 w-3.5" />}
      <span>{label}:</span>
      <span className="font-semibold capitalize">{status}</span>
    </Badge>
  );
}
