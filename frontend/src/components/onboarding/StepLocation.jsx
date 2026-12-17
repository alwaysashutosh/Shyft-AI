import { FormField } from "@/components/common/FormField";
import { Input } from "@/components/ui/input";

/**
 * Step 2: Business location (country defaulting to India, city, optional address).
 */
export function StepLocation({ values, errors, onFieldChange }) {
  return (
    <div className="space-y-6">
      <div className="grid gap-5 sm:grid-cols-2">
        <FormField
          id="country"
          label="Country"
          required
          error={errors.country}
        >
          <Input
            id="country"
            name="country"
            placeholder="India"
            value={values.country}
            onChange={(e) => onFieldChange("country", e.target.value)}
            aria-invalid={Boolean(errors.country)}
          />
        </FormField>

        <FormField
          id="city"
          label="City"
          required
          error={errors.city}
        >
          <Input
            id="city"
            name="city"
            placeholder="e.g., Pune"
            value={values.city}
            onChange={(e) => onFieldChange("city", e.target.value)}
            aria-invalid={Boolean(errors.city)}
            autoFocus
          />
        </FormField>
      </div>

      <FormField
        id="address"
        label="Business address (optional)"
        error={errors.address}
        hint="Helpful if customers visit your shop, clinic, or office in person."
      >
        <Input
          id="address"
          name="address"
          placeholder="e.g., Lane 6, Koregaon Park"
          value={values.address}
          onChange={(e) => onFieldChange("address", e.target.value)}
          aria-invalid={Boolean(errors.address)}
        />
      </FormField>
    </div>
  );
}
