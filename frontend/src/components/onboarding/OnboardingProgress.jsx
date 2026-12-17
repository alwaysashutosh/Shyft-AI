import { Check } from "lucide-react";

import { cn } from "@/utils/cn";
import { ONBOARDING_STEPS } from "@/utils/onboardingConfig";

/**
 * Visual step progress bar for the multi-step onboarding wizard.
 */
export function OnboardingProgress({ currentStep, maxVisitedStep, onStepSelect }) {
  const progressPercent = Math.round(((currentStep + 1) / ONBOARDING_STEPS.length) * 100);

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between text-xs font-medium text-muted-foreground">
        <span>
          Step {currentStep + 1} of {ONBOARDING_STEPS.length}
        </span>
        <span>{progressPercent}% complete</span>
      </div>

      {/* Smooth progress track */}
      <div className="h-1.5 w-full overflow-hidden rounded-full bg-secondary">
        <div
          className="h-full rounded-full bg-primary transition-all duration-300"
          style={{ width: `${progressPercent}%` }}
        />
      </div>

      {/* Step pills (clickable for previously visited steps) */}
      <ol className="grid grid-cols-5 gap-2" aria-label="Onboarding steps">
        {ONBOARDING_STEPS.map((step, index) => {
          const isCompleted = index < currentStep;
          const isCurrent = index === currentStep;
          const isReachable = index <= maxVisitedStep && index !== currentStep;

          return (
            <li key={step.id}>
              <button
                type="button"
                disabled={!isReachable}
                onClick={() => isReachable && onStepSelect(index)}
                className={cn(
                  "flex w-full items-center gap-2 rounded-lg border px-2.5 py-2 text-left text-xs transition-colors",
                  isCurrent && "border-primary bg-card font-semibold text-foreground shadow-2xs",
                  isCompleted && "border-primary/30 bg-secondary/70 text-foreground hover:bg-secondary",
                  !isCurrent && !isCompleted && "border-transparent bg-transparent text-muted-foreground",
                  isReachable ? "cursor-pointer" : "cursor-default"
                )}
              >
                <span
                  className={cn(
                    "flex h-5 w-5 shrink-0 items-center justify-center rounded-full text-[11px] font-semibold",
                    isCurrent && "bg-primary text-primary-foreground",
                    isCompleted && "bg-primary/15 text-primary",
                    !isCurrent && !isCompleted && "bg-secondary text-muted-foreground"
                  )}
                >
                  {isCompleted ? <Check className="h-3 w-3" /> : index + 1}
                </span>
                <span className="hidden truncate sm:inline">{step.title}</span>
              </button>
            </li>
          );
        })}
      </ol>
    </div>
  );
}
