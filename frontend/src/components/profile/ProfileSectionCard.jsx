import { Check, Loader2, Pencil, X } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

/**
 * Reusable section card with view/edit toggle for BusinessProfilePage.
 */
export function ProfileSectionCard({
  title,
  icon: Icon,
  isEditing,
  isSaving,
  onStartEdit,
  onCancelEdit,
  onSaveEdit,
  children,
  editContent,
}) {
  return (
    <Card className="border-border/90 shadow-2xs">
      <CardHeader className="flex flex-row items-center justify-between gap-3 border-b bg-secondary/20 py-4">
        <div className="flex items-center gap-2.5">
          {Icon && (
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-secondary text-primary">
              <Icon className="h-4 w-4" />
            </div>
          )}
          <CardTitle className="text-base font-semibold text-foreground">
            {title}
          </CardTitle>
        </div>

        {!isEditing ? (
          onStartEdit && (
            <Button
              type="button"
              variant="ghost"
              size="sm"
              onClick={onStartEdit}
              className="h-8 px-2.5 text-xs text-primary hover:text-primary"
            >
              <Pencil className="h-3.5 w-3.5" />
              Edit
            </Button>
          )
        ) : (
          <div className="flex items-center gap-2">
            <Button
              type="button"
              variant="ghost"
              size="sm"
              onClick={onCancelEdit}
              disabled={isSaving}
              className="h-8 px-2.5 text-xs"
            >
              <X className="h-3.5 w-3.5" />
              Cancel
            </Button>
            <Button
              type="button"
              size="sm"
              onClick={onSaveEdit}
              disabled={isSaving}
              className="h-8 px-3 text-xs"
            >
              {isSaving ? (
                <>
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                  Saving...
                </>
              ) : (
                <>
                  <Check className="h-3.5 w-3.5" />
                  Save
                </>
              )}
            </Button>
          </div>
        )}
      </CardHeader>

      <CardContent className="pt-5">
        {isEditing ? editContent : children}
      </CardContent>
    </Card>
  );
}
