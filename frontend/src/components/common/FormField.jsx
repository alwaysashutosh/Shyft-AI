import { Label } from "@/components/ui/label";
import { cn } from "@/utils/cn";

/**
 * Reusable form field wrapper providing consistent label, hint, and validation error messaging.
 */
export function FormField({
  id,
  label,
  required = false,
  hint,
  error,
  children,
  className,
}) {
  return (
    <div className={cn("space-y-2", className)}>
      {label && (
        <Label htmlFor={id} required={required}>
          {label}
        </Label>
      )}
      {children}
      {error ? (
        <p id={id ? `${id}-error` : undefined} role="alert" className="text-xs font-medium text-destructive">
          {error}
        </p>
      ) : (
        hint && (
          <p id={id ? `${id}-hint` : undefined} className="text-xs text-muted-foreground">
            {hint}
          </p>
        )
      )}
    </div>
  );
}
