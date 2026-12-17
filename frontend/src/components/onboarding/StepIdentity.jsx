import { FormField } from "@/components/common/FormField";
import { SelectableCardGroup } from "@/components/onboarding/SelectableCardGroup";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { BUSINESS_CATEGORIES } from "@/utils/onboardingConfig";

/**
 * Step 1: Business identity (name, category cards, short description).
 */
export function StepIdentity({ values, errors, onFieldChange }) {
  return (
    <div className="space-y-6">
      <FormField
        id="businessName"
        label="What is your business called?"
        required
        error={errors.businessName}
        hint="Use the name your customers know you by."
      >
        <Input
          id="businessName"
          name="businessName"
          placeholder="e.g., Verbena Bakery & Cafe"
          value={values.businessName}
          onChange={(e) => onFieldChange("businessName", e.target.value)}
          aria-invalid={Boolean(errors.businessName)}
          autoFocus
        />
      </FormField>

      <FormField
        id="category"
        label="Which category describes your business best?"
        required
        error={errors.category}
      >
        <SelectableCardGroup
          ariaLabel="Business category"
          options={BUSINESS_CATEGORIES}
          value={values.category}
          onChange={(selected) => onFieldChange("category", selected)}
          columns={2}
        />
      </FormField>

      <FormField
        id="description"
        label="Tell us briefly what your business does"
        required
        error={errors.description}
        hint={`${values.description.trim().length}/600 characters — a couple of everyday sentences is plenty.`}
      >
        <Textarea
          id="description"
          name="description"
          placeholder="e.g., We are a family-run neighborhood bakery serving fresh sourdough bread, celebration cakes, and morning coffee."
          value={values.description}
          onChange={(e) => onFieldChange("description", e.target.value)}
          aria-invalid={Boolean(errors.description)}
          maxLength={600}
        />
      </FormField>
    </div>
  );
}
