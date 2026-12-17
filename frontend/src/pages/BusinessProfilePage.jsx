import { useCallback, useEffect, useRef, useState } from "react";
import { useParams } from "react-router-dom";
import {
  Building2,
  Clock,
  Compass,
  MapPin,
  Package,
  Palette,
  Phone,
  Sparkles,
  Users,
} from "lucide-react";

import { ErrorAlert } from "@/components/common/ErrorAlert";
import { FormField } from "@/components/common/FormField";
import { PageContainer } from "@/components/layout/PageContainer";
import { ProfileCompletenessCard } from "@/components/profile/ProfileCompletenessCard";
import { ProfileConflictsCard } from "@/components/profile/ProfileConflictsCard";
import { ProfileSectionCard } from "@/components/profile/ProfileSectionCard";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { useAppContext } from "@/hooks/useAppContext";
import { businessService } from "@/services/businessService";
import { profileService } from "@/services/profileService";
import { getCategoryLabel, getObjectiveLabel } from "@/utils/onboardingConfig";

const INDUSTRY_LABELS = {
  cuisine: "Cuisine & Specialties",
  menu_categories: "Menu Highlights",
  dining_options: "Dining Options",
  delivery: "Delivery Options",
  reservation_information: "Reservation Process",
  beauty_services: "Beauty Services",
  service_categories: "Service Categories",
  pricing: "Pricing Approach",
  appointment_process: "Appointment Process",
  medical_specialties: "Medical Specialties",
  doctor_information: "Doctor & Team Credentials",
  services: "Treatments & Services",
  product_categories: "Product Categories",
  product_details: "Product Highlights",
  shopping_and_inquiry_methods: "Shopping & Inquiry Flow",
  expertise: "Areas of Expertise",
  service_offerings: "Service Offerings",
  industries_served: "Industries Served",
  client_types: "Client Types",
  courses: "Courses & Programs",
  subjects: "Subjects Covered",
  target_students: "Target Students",
  enrollment_process: "Admissions & Enrollment",
  core_offerings: "Core Offerings",
  workflow: "Customer Workflow",
};

function ProfileFieldRow({ label, value, fullWidth = false }) {
  const isEmpty =
    value === null ||
    value === undefined ||
    value === "" ||
    (Array.isArray(value) && value.length === 0);

  return (
    <div className={fullWidth ? "sm:col-span-2" : undefined}>
      <dt className="text-xs font-medium text-muted-foreground">{label}</dt>
      <dd className="mt-1 text-sm text-foreground break-words">
        {isEmpty ? (
          <span className="text-muted-foreground/80">Not provided yet</span>
        ) : Array.isArray(value) ? (
          <div className="flex flex-wrap gap-1.5 pt-0.5">
            {value.map((item, idx) => (
              <Badge key={`${item}-${idx}`} variant="secondary" className="font-normal">
                {item}
              </Badge>
            ))}
          </div>
        ) : (
          value
        )}
      </dd>
    </div>
  );
}

function splitCsv(text) {
  return text
    .split(/[,;\n]+/)
    .map((s) => s.trim())
    .filter(Boolean);
}

export function BusinessProfilePage() {
  const { businessId } = useParams();
  const { currentBusiness, setActiveBusiness } = useAppContext();

  const [profileDoc, setProfileDoc] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isRefreshing, setIsRefreshing] = useState(false);
  const [isSaving, setIsSaving] = useState(false);
  const [isConfirming, setIsConfirming] = useState(false);
  const [loadError, setLoadError] = useState(null);
  const [actionError, setActionError] = useState(null);

  const [editingSection, setEditingSection] = useState(null);
  const [draft, setDraft] = useState({});
  const currentBusinessRef = useRef(currentBusiness);
  currentBusinessRef.current = currentBusiness;

  const loadOrExtractProfile = useCallback(async () => {
    if (!businessId) return;
    setIsLoading(true);
    setLoadError(null);

    try {
      const existingBiz = currentBusinessRef.current;
      if (!existingBiz || existingBiz.business_id !== businessId) {
        const biz = await businessService.getBusinessById(businessId);
        setActiveBusiness(biz);
      }

      try {
        const existing = await profileService.getProfile(businessId);
        setProfileDoc(existing);
      } catch (err) {
        if (err?.status === 404 && err?.code === "PROFILE_NOT_FOUND") {
          const extracted = await profileService.extractProfile(businessId);
          setProfileDoc(extracted);
        } else {
          throw err;
        }
      }
    } catch (err) {
      setLoadError(
        err?.message || "We couldn't load your business profile right now."
      );
    } finally {
      setIsLoading(false);
    }
  }, [businessId, setActiveBusiness]);

  useEffect(() => {
    loadOrExtractProfile();
  }, [loadOrExtractProfile]);

  const handleRefreshProfile = async () => {
    setIsRefreshing(true);
    setActionError(null);
    try {
      const refreshed = await profileService.extractProfile(businessId);
      setProfileDoc(refreshed);
      setEditingSection(null);
    } catch (err) {
      setActionError(err?.message || "Unable to refresh profile right now.");
    } finally {
      setIsRefreshing(false);
    }
  };

  const handleResolveConflict = async (resolution) => {
    setIsSaving(true);
    setActionError(null);
    try {
      const updated = await profileService.updateProfile(businessId, {
        conflict_resolutions: [resolution],
      });
      setProfileDoc(updated);
    } catch (err) {
      setActionError(err?.message || "Could not save your conflict choice.");
    } finally {
      setIsSaving(false);
    }
  };

  const handleConfirmProfile = async () => {
    setIsConfirming(true);
    setActionError(null);
    try {
      const confirmed = await profileService.updateProfile(businessId, {
        confirm_profile: true,
      });
      setProfileDoc(confirmed);
    } catch (err) {
      setActionError(err?.message || "Could not confirm profile readiness.");
    } finally {
      setIsConfirming(false);
    }
  };

  const startEdit = (sectionKey, initialDraft) => {
    setActionError(null);
    setEditingSection(sectionKey);
    setDraft(initialDraft);
  };

  const saveEdit = async (payload) => {
    setIsSaving(true);
    setActionError(null);
    try {
      const updated = await profileService.updateProfile(businessId, payload);
      setProfileDoc(updated);
      setEditingSection(null);
    } catch (err) {
      setActionError(err?.message || "Could not save your changes.");
    } finally {
      setIsSaving(false);
    }
  };

  const p = profileDoc?.profile;
  const industryEntries = Object.entries(p?.industry_specific ?? {});

  return (
    <PageContainer
      title="Business Profile Review"
      description="Review and confirm everything Shyft Studio learned about your business before we design your website."
      isLoading={isLoading}
      loadingMessage="Preparing your structured business profile..."
      error={loadError}
      onRetry={loadOrExtractProfile}
    >
      {profileDoc && p && (
        <div className="space-y-6">
          <ProfileCompletenessCard
            businessId={businessId}
            completeness={profileDoc.completeness}
            conflicts={profileDoc.conflicts}
            version={profileDoc.version}
            isConfirmed={profileDoc.is_confirmed}
            isRefreshing={isRefreshing}
            isConfirming={isConfirming}
            onRefresh={handleRefreshProfile}
            onConfirm={handleConfirmProfile}
          />

          {actionError && (
            <ErrorAlert
              title="Update issue"
              message={actionError}
            />
          )}

          <ProfileConflictsCard
            conflicts={profileDoc.conflicts}
            isSaving={isSaving}
            onResolve={handleResolveConflict}
          />

          <div className="grid gap-5 lg:grid-cols-2">
            {/* 1. Business Identity */}
            <ProfileSectionCard
              title="Business Identity"
              icon={Building2}
              isEditing={editingSection === "identity"}
              isSaving={isSaving}
              onStartEdit={() =>
                startEdit("identity", {
                  business_name: p.identity.business_name?.value || "",
                  description: p.identity.description?.value || "",
                  tagline: p.identity.tagline?.value || "",
                })
              }
              onCancelEdit={() => setEditingSection(null)}
              onSaveEdit={() =>
                saveEdit({
                  business_name: draft.business_name,
                  description: draft.description,
                  tagline: draft.tagline || null,
                })
              }
              editContent={
                <div className="space-y-4">
                  <FormField id="edit-name" label="Business name" required>
                    <Input
                      id="edit-name"
                      value={draft.business_name}
                      onChange={(e) => setDraft({ ...draft, business_name: e.target.value })}
                    />
                  </FormField>
                  <FormField id="edit-tagline" label="Tagline (optional)">
                    <Input
                      id="edit-tagline"
                      value={draft.tagline}
                      onChange={(e) => setDraft({ ...draft, tagline: e.target.value })}
                    />
                  </FormField>
                  <FormField id="edit-desc" label="Description" required>
                    <Textarea
                      id="edit-desc"
                      value={draft.description}
                      onChange={(e) => setDraft({ ...draft, description: e.target.value })}
                    />
                  </FormField>
                </div>
              }
            >
              <dl className="grid gap-4 sm:grid-cols-2">
                <ProfileFieldRow label="Business name" value={p.identity.business_name?.value} />
                <ProfileFieldRow
                  label="Category"
                  value={getCategoryLabel(p.identity.category?.value)}
                />
                <ProfileFieldRow label="Tagline" value={p.identity.tagline?.value} />
                <ProfileFieldRow
                  label="Year established"
                  value={p.identity.year_established?.value}
                />
                <ProfileFieldRow
                  label="Description"
                  value={p.identity.description?.value}
                  fullWidth
                />
              </dl>
            </ProfileSectionCard>

            {/* 2. Location */}
            <ProfileSectionCard
              title="Location"
              icon={MapPin}
              isEditing={editingSection === "location"}
              isSaving={isSaving}
              onStartEdit={() =>
                startEdit("location", {
                  country: p.location.country?.value || "",
                  state: p.location.state?.value || "",
                  city: p.location.city?.value || "",
                  full_address: p.location.full_address?.value || "",
                  service_area: p.location.service_area?.value || "",
                })
              }
              onCancelEdit={() => setEditingSection(null)}
              onSaveEdit={() =>
                saveEdit({
                  country: draft.country,
                  state: draft.state || null,
                  city: draft.city,
                  full_address: draft.full_address || null,
                  service_area: draft.service_area || null,
                })
              }
              editContent={
                <div className="space-y-4">
                  <div className="grid gap-4 sm:grid-cols-2">
                    <FormField id="edit-city" label="City" required>
                      <Input
                        id="edit-city"
                        value={draft.city}
                        onChange={(e) => setDraft({ ...draft, city: e.target.value })}
                      />
                    </FormField>
                    <FormField id="edit-country" label="Country" required>
                      <Input
                        id="edit-country"
                        value={draft.country}
                        onChange={(e) => setDraft({ ...draft, country: e.target.value })}
                      />
                    </FormField>
                  </div>
                  <FormField id="edit-address" label="Street address">
                    <Input
                      id="edit-address"
                      value={draft.full_address}
                      onChange={(e) => setDraft({ ...draft, full_address: e.target.value })}
                    />
                  </FormField>
                  <FormField id="edit-area" label="Service area (optional)">
                    <Input
                      id="edit-area"
                      value={draft.service_area}
                      onChange={(e) => setDraft({ ...draft, service_area: e.target.value })}
                    />
                  </FormField>
                </div>
              }
            >
              <dl className="grid gap-4 sm:grid-cols-2">
                <ProfileFieldRow label="City" value={p.location.city?.value} />
                <ProfileFieldRow label="Country" value={p.location.country?.value} />
                <ProfileFieldRow label="State" value={p.location.state?.value} />
                <ProfileFieldRow label="Service area" value={p.location.service_area?.value} />
                <ProfileFieldRow
                  label="Street address"
                  value={p.location.full_address?.value}
                  fullWidth
                />
              </dl>
            </ProfileSectionCard>

            {/* 3. Audience */}
            <ProfileSectionCard
              title="Audience"
              icon={Users}
              isEditing={editingSection === "audience"}
              isSaving={isSaving}
              onStartEdit={() =>
                startEdit("audience", {
                  target_customer_groups: (p.audience.target_customer_groups?.value || []).join(", "),
                  customer_needs: (p.audience.customer_needs?.value || []).join(", "),
                })
              }
              onCancelEdit={() => setEditingSection(null)}
              onSaveEdit={() =>
                saveEdit({
                  target_customer_groups: splitCsv(draft.target_customer_groups),
                  customer_needs: splitCsv(draft.customer_needs),
                })
              }
              editContent={
                <div className="space-y-4">
                  <FormField
                    id="edit-audience"
                    label="Target customers"
                    hint="Separate groups with commas"
                  >
                    <Input
                      id="edit-audience"
                      value={draft.target_customer_groups}
                      onChange={(e) =>
                        setDraft({ ...draft, target_customer_groups: e.target.value })
                      }
                    />
                  </FormField>
                  <FormField
                    id="edit-needs"
                    label="What customers look for"
                    hint="Separate with commas"
                  >
                    <Input
                      id="edit-needs"
                      value={draft.customer_needs}
                      onChange={(e) => setDraft({ ...draft, customer_needs: e.target.value })}
                    />
                  </FormField>
                </div>
              }
            >
              <dl className="grid gap-4">
                <ProfileFieldRow
                  label="Target customer groups"
                  value={p.audience.target_customer_groups?.value}
                />
                <ProfileFieldRow
                  label="Customer needs"
                  value={p.audience.customer_needs?.value}
                />
                <ProfileFieldRow
                  label="Problems solved"
                  value={p.audience.customer_problems_addressed?.value}
                />
              </dl>
            </ProfileSectionCard>

            {/* 4. Products & Services */}
            <ProfileSectionCard
              title="Products & Services"
              icon={Package}
              isEditing={editingSection === "offerings"}
              isSaving={isSaving}
              onStartEdit={() =>
                startEdit("offerings", {
                  products: (p.offerings.products || []).map((i) => i.name).join(", "),
                  services: (p.offerings.services || []).map((i) => i.name).join(", "),
                })
              }
              onCancelEdit={() => setEditingSection(null)}
              onSaveEdit={() =>
                saveEdit({
                  products: splitCsv(draft.products),
                  services: splitCsv(draft.services),
                })
              }
              editContent={
                <div className="space-y-4">
                  <FormField
                    id="edit-products"
                    label="Products"
                    hint="Separate items with commas"
                  >
                    <Textarea
                      id="edit-products"
                      value={draft.products}
                      onChange={(e) => setDraft({ ...draft, products: e.target.value })}
                    />
                  </FormField>
                  <FormField
                    id="edit-services"
                    label="Services"
                    hint="Separate services with commas"
                  >
                    <Textarea
                      id="edit-services"
                      value={draft.services}
                      onChange={(e) => setDraft({ ...draft, services: e.target.value })}
                    />
                  </FormField>
                </div>
              }
            >
              <dl className="grid gap-4">
                <ProfileFieldRow
                  label="Products"
                  value={(p.offerings.products || []).map((i) => i.name)}
                />
                <ProfileFieldRow
                  label="Services"
                  value={(p.offerings.services || []).map((i) => i.name)}
                />
                <ProfileFieldRow
                  label="Categories & specialties"
                  value={p.offerings.categories?.value}
                />
                {industryEntries.map(([key, tracked]) => (
                  <ProfileFieldRow
                    key={key}
                    label={INDUSTRY_LABELS[key] || key.replace(/_/g, " ")}
                    value={tracked?.value}
                  />
                ))}
              </dl>
            </ProfileSectionCard>

            {/* 5. Unique Selling Proposition */}
            <ProfileSectionCard
              title="Unique Selling Proposition"
              icon={Sparkles}
              isEditing={editingSection === "usp"}
              isSaving={isSaving}
              onStartEdit={() =>
                startEdit("usp", {
                  main_differentiators: (
                    p.unique_selling_proposition.main_differentiators?.value || []
                  ).join(", "),
                })
              }
              onCancelEdit={() => setEditingSection(null)}
              onSaveEdit={() =>
                saveEdit({
                  main_differentiators: splitCsv(draft.main_differentiators),
                })
              }
              editContent={
                <FormField
                  id="edit-usp"
                  label="What sets your business apart"
                  hint="Separate points with commas"
                >
                  <Textarea
                    id="edit-usp"
                    value={draft.main_differentiators}
                    onChange={(e) =>
                      setDraft({ ...draft, main_differentiators: e.target.value })
                    }
                  />
                </FormField>
              }
            >
              <dl className="grid gap-4">
                <ProfileFieldRow
                  label="Main differentiators"
                  value={p.unique_selling_proposition.main_differentiators?.value}
                />
                <ProfileFieldRow
                  label="Business strengths"
                  value={p.unique_selling_proposition.business_strengths?.value}
                />
              </dl>
            </ProfileSectionCard>

            {/* 6. Brand Identity */}
            <ProfileSectionCard
              title="Brand Identity"
              icon={Palette}
              isEditing={editingSection === "brand"}
              isSaving={isSaving}
              onStartEdit={() =>
                startEdit("brand", {
                  brand_personality: (p.brand_identity.brand_personality?.value || []).join(", "),
                  preferred_communication_tone:
                    p.brand_identity.preferred_communication_tone?.value || "",
                })
              }
              onCancelEdit={() => setEditingSection(null)}
              onSaveEdit={() =>
                saveEdit({
                  brand_personality: splitCsv(draft.brand_personality),
                  preferred_communication_tone: draft.preferred_communication_tone || null,
                })
              }
              editContent={
                <div className="space-y-4">
                  <FormField id="edit-personality" label="Brand personality">
                    <Input
                      id="edit-personality"
                      value={draft.brand_personality}
                      onChange={(e) =>
                        setDraft({ ...draft, brand_personality: e.target.value })
                      }
                    />
                  </FormField>
                  <FormField id="edit-tone" label="Preferred communication tone">
                    <Input
                      id="edit-tone"
                      value={draft.preferred_communication_tone}
                      onChange={(e) =>
                        setDraft({ ...draft, preferred_communication_tone: e.target.value })
                      }
                    />
                  </FormField>
                </div>
              }
            >
              <dl className="grid gap-4">
                <ProfileFieldRow
                  label="Personality"
                  value={p.brand_identity.brand_personality?.value}
                />
                <ProfileFieldRow
                  label="Communication tone"
                  value={p.brand_identity.preferred_communication_tone?.value}
                />
                <ProfileFieldRow
                  label="Preferred colors"
                  value={p.brand_identity.preferred_colors?.value}
                />
              </dl>
            </ProfileSectionCard>

            {/* 7. Operations */}
            <ProfileSectionCard
              title="Operations"
              icon={Clock}
              isEditing={editingSection === "operations"}
              isSaving={isSaving}
              onStartEdit={() =>
                startEdit("operations", {
                  opening_hours: p.operations.opening_hours?.value || "",
                  booking_process: p.operations.booking_process?.value || "",
                  reservation_process: p.operations.reservation_process?.value || "",
                  delivery_options: (p.operations.delivery_options?.value || []).join(", "),
                })
              }
              onCancelEdit={() => setEditingSection(null)}
              onSaveEdit={() =>
                saveEdit({
                  opening_hours: draft.opening_hours || null,
                  booking_process: draft.booking_process || null,
                  reservation_process: draft.reservation_process || null,
                  delivery_options: splitCsv(draft.delivery_options),
                })
              }
              editContent={
                <div className="space-y-4">
                  <FormField id="edit-hours" label="Opening hours">
                    <Input
                      id="edit-hours"
                      value={draft.opening_hours}
                      onChange={(e) => setDraft({ ...draft, opening_hours: e.target.value })}
                    />
                  </FormField>
                  <FormField id="edit-booking" label="Booking / appointment process">
                    <Input
                      id="edit-booking"
                      value={draft.booking_process}
                      onChange={(e) => setDraft({ ...draft, booking_process: e.target.value })}
                    />
                  </FormField>
                  <FormField id="edit-delivery" label="Delivery or visit options">
                    <Input
                      id="edit-delivery"
                      value={draft.delivery_options}
                      onChange={(e) => setDraft({ ...draft, delivery_options: e.target.value })}
                    />
                  </FormField>
                </div>
              }
            >
              <dl className="grid gap-4 sm:grid-cols-2">
                <ProfileFieldRow label="Opening hours" value={p.operations.opening_hours?.value} />
                <ProfileFieldRow
                  label="Booking process"
                  value={p.operations.booking_process?.value}
                />
                <ProfileFieldRow
                  label="Reservation process"
                  value={p.operations.reservation_process?.value}
                />
                <ProfileFieldRow
                  label="Delivery options"
                  value={p.operations.delivery_options?.value}
                />
                <ProfileFieldRow
                  label="Customer inquiry channels"
                  value={p.operations.customer_inquiry_channels?.value}
                  fullWidth
                />
              </dl>
            </ProfileSectionCard>

            {/* 8. Contact Information */}
            <ProfileSectionCard
              title="Contact Information"
              icon={Phone}
              isEditing={editingSection === "contact"}
              isSaving={isSaving}
              onStartEdit={() =>
                startEdit("contact", {
                  phone: p.contact.phone?.value || "",
                  email: p.contact.email?.value || "",
                  existing_website: p.contact.existing_website?.value || "",
                })
              }
              onCancelEdit={() => setEditingSection(null)}
              onSaveEdit={() =>
                saveEdit({
                  phone: draft.phone,
                  email: draft.email,
                  existing_website: draft.existing_website || null,
                })
              }
              editContent={
                <div className="space-y-4">
                  <FormField id="edit-phone" label="Phone number" required>
                    <Input
                      id="edit-phone"
                      value={draft.phone}
                      onChange={(e) => setDraft({ ...draft, phone: e.target.value })}
                    />
                  </FormField>
                  <FormField id="edit-email" label="Email" required>
                    <Input
                      id="edit-email"
                      type="email"
                      value={draft.email}
                      onChange={(e) => setDraft({ ...draft, email: e.target.value })}
                    />
                  </FormField>
                  <FormField id="edit-website" label="Existing website (optional)">
                    <Input
                      id="edit-website"
                      type="url"
                      value={draft.existing_website}
                      onChange={(e) =>
                        setDraft({ ...draft, existing_website: e.target.value })
                      }
                    />
                  </FormField>
                </div>
              }
            >
              <dl className="grid gap-4">
                <ProfileFieldRow label="Phone" value={p.contact.phone?.value} />
                <ProfileFieldRow label="Email" value={p.contact.email?.value} />
                <ProfileFieldRow
                  label="Existing website"
                  value={p.contact.existing_website?.value}
                />
              </dl>
            </ProfileSectionCard>

            {/* 9. Website Goals */}
            <ProfileSectionCard
              title="Website Goals"
              icon={Compass}
              isEditing={false}
            >
              <dl className="grid gap-4 sm:grid-cols-2">
                <ProfileFieldRow
                  label="Primary website goal"
                  value={getObjectiveLabel(p.website_objectives.primary_goal?.value)}
                />
                <ProfileFieldRow
                  label="Desired customer actions"
                  value={p.website_objectives.desired_customer_actions?.value}
                />
                <ProfileFieldRow
                  label="Important website sections"
                  value={p.website_content_requirements?.important_sections}
                  fullWidth
                />
              </dl>
            </ProfileSectionCard>
          </div>
        </div>
      )}
    </PageContainer>
  );
}
