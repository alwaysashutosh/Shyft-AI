import { FormField } from "@/components/common/FormField";
import { SelectableCardGroup } from "@/components/onboarding/SelectableCardGroup";
import { BUSINESS_OBJECTIVES } from "@/utils/onboardingConfig";

/**
 * Step 3: Primary business objective selection.
 */
export function StepGoal({ values, errors, onFieldChange }) {
  return (
    <FormField
      id="primaryGoal"
      label="What is the main thing you want your website to help with?"
      required
      error={errors.primaryGoal}
      hint="We'll highlight this front and center on your website."
    >
      <SelectableCardGroup
        ariaLabel="Primary business objective"
        options={BUSINESS_OBJECTIVES}
        value={values.primaryGoal}
        onChange={(selected) => onFieldChange("primaryGoal", selected)}
        columns={1}
      />
    </FormField>
  );
}
