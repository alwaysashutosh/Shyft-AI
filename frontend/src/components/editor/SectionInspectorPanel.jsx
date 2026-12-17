import { Plus, Trash2 } from "lucide-react";

import { FormField } from "@/components/common/FormField";
import { ImageUploadControl } from "@/components/editor/ImageUploadControl";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { SECTION_FRIENDLY_LABELS, sanitizePlainText } from "@/utils/editorDefaults";

function SelectControl({ id, label, value, options, onChange }) {
  return (
    <FormField id={id} label={label}>
      <select
        id={id}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="flex h-9 w-full rounded-lg border border-input bg-card px-3 text-sm text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring/40"
      >
        {options.map((opt) => (
          <option key={opt.value} value={opt.value}>
            {opt.label}
          </option>
        ))}
      </select>
    </FormField>
  );
}

/**
 * Right-panel contextual editor for the currently selected website section.
 */
export function SectionInspectorPanel({
  section,
  pages,
  businessId,
  websiteId,
  onUpdateSection,
}) {
  if (!section) {
    return (
      <div className="p-5 text-sm text-muted-foreground">
        Select a section from the left panel or click directly on the website preview to edit it.
      </div>
    );
  }

  const content = section.content || {};
  const friendlyType = SECTION_FRIENDLY_LABELS[section.type] || section.type;
  const pageOptions = pages.map((p) => ({ value: p.slug, label: `${p.title} (${p.slug})` }));

  const updateContent = (patch, fieldKey) => {
    const cleaned = {};
    for (const [k, v] of Object.entries(patch)) {
      cleaned[k] = typeof v === "string" ? sanitizePlainText(v) : v;
    }
    onUpdateSection(
      section.section_id,
      { content: cleaned },
      `section:${section.section_id}:${fieldKey}`
    );
  };

  return (
    <div className="space-y-5 p-4">
      <div className="border-b pb-3">
        <p className="text-[11px] font-semibold uppercase tracking-wider text-primary">
          {friendlyType}
        </p>
        <p className="text-xs text-muted-foreground">
          Edit content, layout, and appearance for this section.
        </p>
      </div>

      {/* Common Section Header Fields */}
      {section.type !== "hero" && section.type !== "cta" && section.type !== "footer" && (
        <div className="space-y-3">
          <FormField id="sec-title" label="Section heading">
            <Input
              id="sec-title"
              value={section.title || ""}
              onChange={(e) =>
                onUpdateSection(
                  section.section_id,
                  { title: e.target.value },
                  `section:${section.section_id}:title`
                )
              }
            />
          </FormField>
          <FormField id="sec-subtitle" label="Subtitle (optional)">
            <Input
              id="sec-subtitle"
              value={section.subtitle || ""}
              onChange={(e) =>
                onUpdateSection(
                  section.section_id,
                  { subtitle: e.target.value || null },
                  `section:${section.section_id}:subtitle`
                )
              }
            />
          </FormField>
        </div>
      )}

      {/* Hero Section Controls */}
      {section.type === "hero" && (
        <div className="space-y-3.5">
          <FormField id="hero-headline" label="Main headline">
            <Input
              id="hero-headline"
              value={content.headline || ""}
              onChange={(e) => updateContent({ headline: e.target.value }, "headline")}
            />
          </FormField>
          <FormField id="hero-sub" label="Supporting description">
            <Textarea
              id="hero-sub"
              value={content.subheadline || ""}
              onChange={(e) => updateContent({ subheadline: e.target.value }, "subheadline")}
            />
          </FormField>
          <FormField id="hero-cta" label="Primary button text">
            <Input
              id="hero-cta"
              value={content.primary_cta_label || ""}
              onChange={(e) =>
                updateContent({ primary_cta_label: e.target.value }, "primary_cta_label")
              }
            />
          </FormField>
          <SelectControl
            id="hero-cta-target"
            label="Primary button destination"
            value={content.primary_cta_target || "/"}
            options={pageOptions}
            onChange={(val) => updateContent({ primary_cta_target: val }, "primary_cta_target")}
          />
          <FormField id="hero-sec-cta" label="Secondary button text (optional)">
            <Input
              id="hero-sec-cta"
              value={content.secondary_cta_label || ""}
              onChange={(e) =>
                updateContent(
                  { secondary_cta_label: e.target.value || null },
                  "secondary_cta_label"
                )
              }
            />
          </FormField>
          <ImageUploadControl
            label="Hero image (optional)"
            value={content.image_url}
            businessId={businessId}
            websiteId={websiteId}
            onChange={(url) =>
              onUpdateSection(
                section.section_id,
                { content: { image_url: url } },
                `section:${section.section_id}:hero_img`
              )
            }
          />
        </div>
      )}

      {/* About Section Controls */}
      {section.type === "about" && (
        <div className="space-y-3.5">
          <FormField id="about-body" label="Business story">
            <Textarea
              id="about-body"
              value={content.body || ""}
              onChange={(e) => updateContent({ body: e.target.value }, "body")}
            />
          </FormField>
          <ImageUploadControl
            label="About image (optional)"
            value={content.image_url}
            businessId={businessId}
            websiteId={websiteId}
            onChange={(url) =>
              onUpdateSection(
                section.section_id,
                { content: { image_url: url } },
                `section:${section.section_id}:about_img`
              )
            }
          />
        </div>
      )}

      {/* Services / Products / Menu Items */}
      {(section.type === "services" ||
        section.type === "products" ||
        section.type === "menu") && (
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-foreground">Items</span>
            <Button
              type="button"
              variant="outline"
              size="sm"
              className="h-7 px-2 text-xs"
              onClick={() => {
                const next = [
                  ...(content.items || []),
                  { name: "New item", description: "", category: "", pricing: "" },
                ];
                onUpdateSection(
                  section.section_id,
                  { content: { items: next } },
                  `section:${section.section_id}:add_item`
                );
              }}
            >
              <Plus className="h-3.5 w-3.5" />
              Add item
            </Button>
          </div>

          {(content.items || []).map((item, idx) => (
            <div key={idx} className="space-y-2.5 rounded-xl border bg-background p-3">
              <div className="flex items-center justify-between gap-2">
                <span className="text-[11px] font-semibold text-muted-foreground">
                  Item #{idx + 1}
                </span>
                <button
                  type="button"
                  onClick={() => {
                    const next = (content.items || []).filter((_, i) => i !== idx);
                    onUpdateSection(
                      section.section_id,
                      { content: { items: next } },
                      `section:${section.section_id}:del_item:${idx}`
                    );
                  }}
                  className="cursor-pointer text-xs text-destructive hover:underline"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </div>
              <Input
                placeholder="Item name"
                value={item.name || ""}
                onChange={(e) => {
                  const next = (content.items || []).map((it, i) =>
                    i === idx ? { ...it, name: sanitizePlainText(e.target.value) } : it
                  );
                  onUpdateSection(
                    section.section_id,
                    { content: { items: next } },
                    `section:${section.section_id}:item:${idx}:name`
                  );
                }}
              />
              <Textarea
                placeholder="Short description (optional)"
                className="min-h-[68px]"
                value={item.description || ""}
                onChange={(e) => {
                  const next = (content.items || []).map((it, i) =>
                    i === idx ? { ...it, description: sanitizePlainText(e.target.value) } : it
                  );
                  onUpdateSection(
                    section.section_id,
                    { content: { items: next } },
                    `section:${section.section_id}:item:${idx}:desc`
                  );
                }}
              />
              <Input
                placeholder="Price (optional, e.g., ₹450)"
                value={item.pricing || ""}
                onChange={(e) => {
                  const next = (content.items || []).map((it, i) =>
                    i === idx ? { ...it, pricing: sanitizePlainText(e.target.value) } : it
                  );
                  onUpdateSection(
                    section.section_id,
                    { content: { items: next } },
                    `section:${section.section_id}:item:${idx}:price`
                  );
                }}
              />
              <ImageUploadControl
                label="Item photo (optional)"
                value={item.image_url}
                businessId={businessId}
                websiteId={websiteId}
                onChange={(url) => {
                  const next = (content.items || []).map((it, i) =>
                    i === idx ? { ...it, image_url: url } : it
                  );
                  onUpdateSection(
                    section.section_id,
                    { content: { items: next } },
                    `section:${section.section_id}:item:${idx}:img`
                  );
                }}
              />
            </div>
          ))}
        </div>
      )}

      {/* Gallery Section Controls */}
      {section.type === "gallery" && (
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-foreground">Gallery Photos</span>
          </div>
          {(content.images || []).map((img, idx) => (
            <div key={idx} className="space-y-2 rounded-xl border bg-background p-3">
              <ImageUploadControl
                label={`Photo #${idx + 1}`}
                value={typeof img === "string" ? img : img?.url}
                businessId={businessId}
                websiteId={websiteId}
                onChange={(url) => {
                  const next = url
                    ? (content.images || []).map((entry, i) =>
                        i === idx
                          ? { url, caption: entry?.caption || "" }
                          : entry
                      )
                    : (content.images || []).filter((_, i) => i !== idx);
                  onUpdateSection(
                    section.section_id,
                    { content: { images: next } },
                    `section:${section.section_id}:gallery:${idx}`
                  );
                }}
              />
            </div>
          ))}
          <ImageUploadControl
            label="Add another photo"
            value={null}
            businessId={businessId}
            websiteId={websiteId}
            onChange={(url) => {
              if (!url) return;
              const next = [...(content.images || []), { url, caption: "" }];
              onUpdateSection(
                section.section_id,
                { content: { images: next } },
                `section:${section.section_id}:gallery_add`
              );
            }}
          />
        </div>
      )}

      {/* Features / Differentiators */}
      {section.type === "features" && (
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-foreground">Highlights</span>
            <Button
              type="button"
              variant="outline"
              size="sm"
              className="h-7 px-2 text-xs"
              onClick={() => {
                const next = [...(content.items || []), { title: "New highlight", description: "" }];
                onUpdateSection(
                  section.section_id,
                  { content: { items: next } },
                  `section:${section.section_id}:add_feat`
                );
              }}
            >
              <Plus className="h-3.5 w-3.5" />
              Add highlight
            </Button>
          </div>
          {(content.items || []).map((feat, idx) => (
            <div key={idx} className="flex items-center gap-2">
              <Input
                value={feat.title || ""}
                onChange={(e) => {
                  const next = (content.items || []).map((it, i) =>
                    i === idx ? { ...it, title: sanitizePlainText(e.target.value) } : it
                  );
                  onUpdateSection(
                    section.section_id,
                    { content: { items: next } },
                    `section:${section.section_id}:feat:${idx}`
                  );
                }}
              />
              <Button
                type="button"
                variant="ghost"
                size="icon"
                onClick={() => {
                  const next = (content.items || []).filter((_, i) => i !== idx);
                  onUpdateSection(
                    section.section_id,
                    { content: { items: next } },
                    `section:${section.section_id}:del_feat:${idx}`
                  );
                }}
              >
                <Trash2 className="h-3.5 w-3.5 text-destructive" />
              </Button>
            </div>
          ))}
        </div>
      )}

      {/* FAQ Section */}
      {section.type === "faq" && (
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-foreground">Questions &amp; Answers</span>
            <Button
              type="button"
              variant="outline"
              size="sm"
              className="h-7 px-2 text-xs"
              onClick={() => {
                const next = [
                  ...(content.items || []),
                  { question: "New question?", answer: "Add answer here." },
                ];
                onUpdateSection(
                  section.section_id,
                  { content: { items: next } },
                  `section:${section.section_id}:add_faq`
                );
              }}
            >
              <Plus className="h-3.5 w-3.5" />
              Add FAQ
            </Button>
          </div>
          {(content.items || []).map((faq, idx) => (
            <div key={idx} className="space-y-2 rounded-xl border bg-background p-3">
              <div className="flex justify-between">
                <span className="text-[11px] font-medium text-muted-foreground">FAQ #{idx + 1}</span>
                <button
                  type="button"
                  onClick={() => {
                    const next = (content.items || []).filter((_, i) => i !== idx);
                    onUpdateSection(
                      section.section_id,
                      { content: { items: next } },
                      `section:${section.section_id}:del_faq:${idx}`
                    );
                  }}
                  className="cursor-pointer text-destructive"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </div>
              <Input
                value={faq.question || ""}
                onChange={(e) => {
                  const next = (content.items || []).map((f, i) =>
                    i === idx ? { ...f, question: sanitizePlainText(e.target.value) } : f
                  );
                  onUpdateSection(
                    section.section_id,
                    { content: { items: next } },
                    `section:${section.section_id}:faq_q:${idx}`
                  );
                }}
              />
              <Textarea
                className="min-h-[68px]"
                value={faq.answer || ""}
                onChange={(e) => {
                  const next = (content.items || []).map((f, i) =>
                    i === idx ? { ...f, answer: sanitizePlainText(e.target.value) } : f
                  );
                  onUpdateSection(
                    section.section_id,
                    { content: { items: next } },
                    `section:${section.section_id}:faq_a:${idx}`
                  );
                }}
              />
            </div>
          ))}
        </div>
      )}

      {/* CTA / Opening Hours / Booking / Contact / Location / Footer */}
      {section.type === "cta" && (
        <div className="space-y-3">
          <FormField id="cta-head" label="Banner heading">
            <Input
              id="cta-head"
              value={content.heading || ""}
              onChange={(e) => updateContent({ heading: e.target.value }, "heading")}
            />
          </FormField>
          <FormField id="cta-desc" label="Banner description">
            <Textarea
              id="cta-desc"
              value={content.description || ""}
              onChange={(e) => updateContent({ description: e.target.value }, "description")}
            />
          </FormField>
          <FormField id="cta-btn" label="Button label">
            <Input
              id="cta-btn"
              value={content.button_label || ""}
              onChange={(e) => updateContent({ button_label: e.target.value }, "button_label")}
            />
          </FormField>
        </div>
      )}

      {section.type === "opening_hours" && (
        <FormField id="hours-txt" label="Opening hours">
          <Input
            id="hours-txt"
            placeholder="e.g., Mon–Sat 9 AM to 8 PM"
            value={content.hours_text || ""}
            onChange={(e) => updateContent({ hours_text: e.target.value }, "hours_text")}
          />
        </FormField>
      )}

      {section.type === "booking" && (
        <div className="space-y-3">
          <FormField id="booking-proc" label="Booking instructions">
            <Textarea
              id="booking-proc"
              value={content.process_summary || ""}
              onChange={(e) =>
                updateContent({ process_summary: e.target.value }, "process_summary")
              }
            />
          </FormField>
          <FormField id="booking-btn" label="Action button text">
            <Input
              id="booking-btn"
              value={content.action_label || ""}
              onChange={(e) => updateContent({ action_label: e.target.value }, "action_label")}
            />
          </FormField>
        </div>
      )}

      {section.type === "contact" && (
        <div className="space-y-3">
          <FormField id="contact-intro" label="Intro message">
            <Textarea
              id="contact-intro"
              value={content.intro || ""}
              onChange={(e) => updateContent({ intro: e.target.value }, "intro")}
            />
          </FormField>
          <FormField id="contact-phone" label="Phone number">
            <Input
              id="contact-phone"
              value={content.phone || ""}
              onChange={(e) => updateContent({ phone: e.target.value || null }, "phone")}
            />
          </FormField>
          <FormField id="contact-email" label="Email address">
            <Input
              id="contact-email"
              value={content.email || ""}
              onChange={(e) => updateContent({ email: e.target.value || null }, "email")}
            />
          </FormField>
        </div>
      )}

      {section.type === "location" && (
        <div className="space-y-3">
          <FormField id="loc-addr" label="Street address">
            <Input
              id="loc-addr"
              value={content.address || ""}
              onChange={(e) => updateContent({ address: e.target.value || null }, "address")}
            />
          </FormField>
          <FormField id="loc-city" label="City">
            <Input
              id="loc-city"
              value={content.city || ""}
              onChange={(e) => updateContent({ city: e.target.value }, "city")}
            />
          </FormField>
        </div>
      )}

      {section.type === "footer" && (
        <FormField id="footer-tag" label="Footer tagline">
          <Input
            id="footer-tag"
            value={content.tagline || ""}
            onChange={(e) => updateContent({ tagline: e.target.value }, "tagline")}
          />
        </FormField>
      )}

      {/* Layout & Visual Surface */}
      <div className="space-y-3 border-t pt-4">
        <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
          Section Style &amp; Layout
        </p>

        {(() => {
          const variantOptionsMap = {
            hero: [
              { value: "split_editorial", label: "Editorial Split" },
              { value: "layered_depth", label: "Layered Depth" },
              { value: "centered_statement", label: "Centered Statement" },
              { value: "asymmetric_showcase", label: "Asymmetric Showcase" },
              { value: "minimal_typographic", label: "Minimal Typographic" },
            ],
            services: [
              { value: "grid", label: "Clean Card Grid" },
              { value: "bento", label: "Spotlight Bento Grid" },
              { value: "featured_cards", label: "Featured Accent Cards" },
              { value: "editorial_list", label: "Editorial Row List" },
            ],
            products: [
              { value: "grid", label: "Clean Card Grid" },
              { value: "bento", label: "Spotlight Bento Grid" },
              { value: "featured_cards", label: "Featured Accent Cards" },
              { value: "editorial_list", label: "Editorial Row List" },
            ],
            menu: [
              { value: "editorial_list", label: "Editorial Menu List" },
              { value: "grid", label: "Clean Card Grid" },
              { value: "bento", label: "Spotlight Bento Grid" },
              { value: "featured_cards", label: "Featured Accent Cards" },
            ],
            about: [
              { value: "split", label: "Split Story & Highlights" },
              { value: "editorial_story", label: "Wide Editorial Feature" },
              { value: "timeline_facts", label: "Accent Border Story" },
            ],
            features: [
              { value: "icon_grid", label: "Icon Cards Grid" },
              { value: "alternating_rows", label: "Numbered Alternating Rows" },
              { value: "editorial_columns", label: "Editorial Hairline Columns" },
            ],
            cta: [
              { value: "banner", label: "Centered Invitation" },
              { value: "split_card", label: "Split Framed Card" },
              { value: "minimal_band", label: "Minimal Editorial Band" },
            ],
          };
          const variantOptions = variantOptionsMap[section.type];
          if (!variantOptions) return null;
          const fallbackVal = variantOptions[0].value;
          const currentVariant = variantOptions.some((o) => o.value === section.layout?.variant)
            ? section.layout.variant
            : fallbackVal;
          return (
            <SelectControl
              id="sec-variant"
              label="Section layout style"
              value={currentVariant}
              options={variantOptions}
              onChange={(val) =>
                onUpdateSection(
                  section.section_id,
                  { layout: { variant: val } },
                  `section:${section.section_id}:variant`
                )
              }
            />
          );
        })()}

        <SelectControl
          id="sec-surface"
          label="Background style"
          value={section.style?.surface || "default"}
          options={[
            { value: "default", label: "Standard background" },
            { value: "muted", label: "Soft secondary tint" },
            { value: "primary", label: "Primary brand color" },
            { value: "accent", label: "Accent brand color" },
          ]}
          onChange={(val) =>
            onUpdateSection(
              section.section_id,
              { style: { surface: val } },
              `section:${section.section_id}:surface`
            )
          }
        />

        <SelectControl
          id="sec-padding"
          label="Section spacing"
          value={section.layout?.padding || "normal"}
          options={[
            { value: "compact", label: "Compact" },
            { value: "normal", label: "Balanced" },
            { value: "spacious", label: "Spacious" },
          ]}
          onChange={(val) =>
            onUpdateSection(
              section.section_id,
              { layout: { padding: val } },
              `section:${section.section_id}:padding`
            )
          }
        />

        <SelectControl
          id="sec-align"
          label="Header alignment"
          value={section.layout?.alignment || "left"}
          options={[
            { value: "left", label: "Left aligned" },
            { value: "center", label: "Centered" },
          ]}
          onChange={(val) =>
            onUpdateSection(
              section.section_id,
              { layout: { alignment: val } },
              `section:${section.section_id}:alignment`
            )
          }
        />
      </div>
    </div>
  );
}
