import { Pencil } from "lucide-react";

import { Button } from "@/components/ui/button";
import { getCategoryLabel, getObjectiveLabel } from "@/utils/onboardingConfig";

function ReviewSection({ title, stepIndex, onEdit, children }) {
  return (
    <div className="rounded-xl border bg-background p-5">
      <div className="mb-3 flex items-center justify-between gap-2">
        <h3 className="text-sm font-semibold text-foreground">{title}</h3>
        <Button
          type="button"
          variant="ghost"
          size="sm"
          onClick={() => onEdit(stepIndex)}
          className="h-8 px-2.5 text-xs text-primary hover:text-primary"
        >
          <Pencil className="h-3.5 w-3.5" />
          Edit
        </Button>
      </div>
      <dl className="grid gap-3 text-sm sm:grid-cols-2">{children}</dl>
    </div>
  );
}

function ReviewItem({ label, value, fullWidth = false }) {
  return (
    <div className={fullWidth ? "sm:col-span-2" : undefined}>
      <dt className="text-xs text-muted-foreground">{label}</dt>
      <dd className="mt-0.5 font-medium text-foreground break-words">
        {value || <span className="font-normal text-muted-foreground">Not provided</span>}
      </dd>
    </div>
  );
}

/**
 * Step 5: Summary of all onboarding answers with quick jump-back editing.
 */
export function StepReview({ values, onEditStep }) {
  return (
    <div className="space-y-4">
      <ReviewSection title="Business identity" stepIndex={0} onEdit={onEditStep}>
        <ReviewItem label="Business name" value={values.businessName} />
        <ReviewItem label="Category" value={getCategoryLabel(values.category)} />
        <ReviewItem label="Description" value={values.description} fullWidth />
      </ReviewSection>

      <ReviewSection title="Business location" stepIndex={1} onEdit={onEditStep}>
        <ReviewItem label="Country" value={values.country} />
        <ReviewItem label="City" value={values.city} />
        <ReviewItem label="Address" value={values.address} fullWidth />
      </ReviewSection>

      <ReviewSection title="Primary business objective" stepIndex={2} onEdit={onEditStep}>
        <ReviewItem
          label="Main goal"
          value={getObjectiveLabel(values.primaryGoal)}
          fullWidth
        />
      </ReviewSection>

      <ReviewSection title="Contact information" stepIndex={3} onEdit={onEditStep}>
        <ReviewItem label="Phone number" value={values.phone} />
        <ReviewItem label="Email" value={values.email} />
        <ReviewItem label="Existing website" value={values.existingWebsite} fullWidth />
      </ReviewSection>
    </div>
  );
}
