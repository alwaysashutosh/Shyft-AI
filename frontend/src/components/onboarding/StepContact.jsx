import { FormField } from "@/components/common/FormField";
import { Input } from "@/components/ui/input";

/**
 * Step 4: Contact information (phone, email, optional existing website).
 */
export function StepContact({ values, errors, onFieldChange }) {
  return (
    <div className="space-y-6">
      <div className="grid gap-5 sm:grid-cols-2">
        <FormField
          id="phone"
          label="Business phone number"
          required
          error={errors.phone}
          hint="Where customers can call or message you."
        >
          <Input
            id="phone"
            name="phone"
            type="tel"
            placeholder="e.g., +91 98765 43210"
            value={values.phone}
            onChange={(e) => onFieldChange("phone", e.target.value)}
            aria-invalid={Boolean(errors.phone)}
            autoFocus
          />
        </FormField>

        <FormField
          id="email"
          label="Business email"
          required
          error={errors.email}
          hint="Used for customer inquiries and updates."
        >
          <Input
            id="email"
            name="email"
            type="email"
            placeholder="e.g., hello@verbenabakery.in"
            value={values.email}
            onChange={(e) => onFieldChange("email", e.target.value)}
            aria-invalid={Boolean(errors.email)}
          />
        </FormField>
      </div>

      <FormField
        id="existingWebsite"
        label="Existing website or social link (optional)"
        error={errors.existingWebsite}
        hint="Leave blank if this is your very first website."
      >
        <Input
          id="existingWebsite"
          name="existingWebsite"
          type="url"
          placeholder="https://example.com"
          value={values.existingWebsite}
          onChange={(e) => onFieldChange("existingWebsite", e.target.value)}
          aria-invalid={Boolean(errors.existingWebsite)}
        />
      </FormField>
    </div>
  );
}
