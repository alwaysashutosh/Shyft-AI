import { RotateCcw } from "lucide-react";

import { FormField } from "@/components/common/FormField";
import { Button } from "@/components/ui/button";
import { cn } from "@/utils/cn";
import { ALLOWED_FONT_OPTIONS, THEME_PRESET_PALETTES } from "@/utils/editorDefaults";

function ColorPickerRow({ id, label, value, onChange }) {
  return (
    <div className="flex items-center justify-between gap-3 rounded-lg border bg-background px-3 py-2">
      <label htmlFor={id} className="text-xs font-medium text-foreground">
        {label}
      </label>
      <div className="flex items-center gap-2">
        <span className="font-mono text-[11px] text-muted-foreground">{value}</span>
        <input
          id={id}
          type="color"
          value={value || "#1F4D3A"}
          onChange={(e) => onChange(e.target.value.toUpperCase())}
          className="h-7 w-8 cursor-pointer rounded border border-border bg-transparent p-0.5"
        />
      </div>
    </div>
  );
}

function SelectToken({ id, label, value, options, onChange }) {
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
 * Centralized theme editor modifying Phase 5 ThemeConfig tokens with live preview.
 */
export function ThemeEditorPanel({
  theme,
  onUpdateTheme,
  onResetTheme,
}) {
  if (!theme) return null;

  const palette = theme.palette || {};
  const typography = theme.typography || {};

  return (
    <div className="space-y-5 p-4">
      <div className="flex items-center justify-between border-b pb-3">
        <div>
          <p className="text-[11px] font-semibold uppercase tracking-wider text-primary">
            Design &amp; Theme
          </p>
          <p className="text-xs text-muted-foreground">
            Customize colors, fonts, and spacing across your whole site.
          </p>
        </div>

        <Button
          type="button"
          variant="ghost"
          size="sm"
          onClick={onResetTheme}
          title="Reset back to the generated theme"
          className="h-8 px-2 text-xs"
        >
          <RotateCcw className="h-3.5 w-3.5" />
          Reset
        </Button>
      </div>

      {/* Presets */}
      <div className="space-y-2">
        <p className="text-xs font-semibold text-foreground">Style presets</p>
        <div className="grid grid-cols-2 gap-2">
          {Object.values(THEME_PRESET_PALETTES).map((preset) => {
            const active = theme.preset === preset.preset;
            return (
              <button
                key={preset.preset}
                type="button"
                onClick={() => onUpdateTheme({ preset: preset.preset })}
                className={cn(
                  "cursor-pointer rounded-lg border p-2.5 text-left transition-colors",
                  active
                    ? "border-primary bg-primary/[0.06]"
                    : "border-border bg-background hover:border-primary/40"
                )}
              >
                <div className="flex items-center gap-1.5">
                  <span
                    className="h-3 w-3 rounded-full border"
                    style={{ backgroundColor: preset.palette.primary }}
                  />
                  <span
                    className="h-3 w-3 rounded-full border"
                    style={{ backgroundColor: preset.palette.background }}
                  />
                </div>
                <p className="mt-1.5 text-xs font-medium text-foreground">
                  {preset.preset_label}
                </p>
              </button>
            );
          })}
        </div>
      </div>

      {/* Color Pickers */}
      <div className="space-y-2 border-t pt-4">
        <p className="text-xs font-semibold text-foreground">Brand colors</p>
        <ColorPickerRow
          id="col-primary"
          label="Primary color"
          value={palette.primary}
          onChange={(val) =>
            onUpdateTheme({ palette: { primary: val } }, "theme:primary")
          }
        />
        <ColorPickerRow
          id="col-secondary"
          label="Secondary surface"
          value={palette.secondary}
          onChange={(val) =>
            onUpdateTheme({ palette: { secondary: val } }, "theme:secondary")
          }
        />
        <ColorPickerRow
          id="col-accent"
          label="Accent color"
          value={palette.accent}
          onChange={(val) =>
            onUpdateTheme({ palette: { accent: val } }, "theme:accent")
          }
        />
        <ColorPickerRow
          id="col-bg"
          label="Page background"
          value={palette.background}
          onChange={(val) =>
            onUpdateTheme({ palette: { background: val } }, "theme:background")
          }
        />
        <ColorPickerRow
          id="col-surface"
          label="Card surface"
          value={palette.surface}
          onChange={(val) =>
            onUpdateTheme({ palette: { surface: val } }, "theme:surface")
          }
        />
        <ColorPickerRow
          id="col-text"
          label="Main text"
          value={palette.text_primary}
          onChange={(val) =>
            onUpdateTheme({ palette: { text_primary: val } }, "theme:text_primary")
          }
        />
      </div>

      {/* Typography */}
      <div className="space-y-3 border-t pt-4">
        <p className="text-xs font-semibold text-foreground">Typography</p>
        <SelectToken
          id="font-heading"
          label="Heading font"
          value={typography.heading_font || "DM Sans"}
          options={ALLOWED_FONT_OPTIONS.map((f) => ({ value: f, label: f }))}
          onChange={(val) =>
            onUpdateTheme({ typography: { heading_font: val } }, "theme:heading_font")
          }
        />
        <SelectToken
          id="font-body"
          label="Body font"
          value={typography.body_font || "Inter"}
          options={ALLOWED_FONT_OPTIONS.map((f) => ({ value: f, label: f }))}
          onChange={(val) =>
            onUpdateTheme({ typography: { body_font: val } }, "theme:body_font")
          }
        />
        <SelectToken
          id="font-scale"
          label="Typography scale"
          value={typography.scale || "balanced"}
          options={[
            { value: "compact", label: "Compact" },
            { value: "balanced", label: "Balanced" },
            { value: "editorial", label: "Editorial" },
          ]}
          onChange={(val) =>
            onUpdateTheme({ typography: { scale: val } }, "theme:scale")
          }
        />
      </div>

      {/* Layout & Component Tokens */}
      <div className="space-y-3 border-t pt-4">
        <p className="text-xs font-semibold text-foreground">Spacing &amp; Shapes</p>
        <SelectToken
          id="tok-spacing"
          label="Section spacing"
          value={theme.spacing_scale || "comfortable"}
          options={[
            { value: "compact", label: "Compact" },
            { value: "comfortable", label: "Comfortable" },
            { value: "spacious", label: "Spacious" },
          ]}
          onChange={(val) =>
            onUpdateTheme({ tokens: { spacing_scale: val } }, "theme:spacing_scale")
          }
        />
        <SelectToken
          id="tok-radius"
          label="Corner roundness"
          value={theme.border_radius || "md"}
          options={[
            { value: "none", label: "Square" },
            { value: "sm", label: "Subtle" },
            { value: "md", label: "Medium" },
            { value: "lg", label: "Rounded" },
            { value: "full", label: "Extra rounded" },
          ]}
          onChange={(val) =>
            onUpdateTheme({ tokens: { border_radius: val } }, "theme:border_radius")
          }
        />
        <SelectToken
          id="tok-btn"
          label="Button style"
          value={theme.button_style || "solid"}
          options={[
            { value: "solid", label: "Solid filled" },
            { value: "soft", label: "Soft tinted" },
            { value: "outline", label: "Outlined" },
            { value: "pill", label: "Pill shaped" },
          ]}
          onChange={(val) =>
            onUpdateTheme({ tokens: { button_style: val } }, "theme:button_style")
          }
        />
        <SelectToken
          id="tok-card"
          label="Card style"
          value={theme.card_style || "bordered"}
          options={[
            { value: "flat", label: "Flat tinted" },
            { value: "bordered", label: "Clean border" },
            { value: "elevated", label: "Soft shadow" },
          ]}
          onChange={(val) =>
            onUpdateTheme({ tokens: { card_style: val } }, "theme:card_style")
          }
        />
        <SelectToken
          id="tok-width"
          label="Content width"
          value={theme.layout_width || "standard"}
          options={[
            { value: "narrow", label: "Focused (narrow)" },
            { value: "standard", label: "Standard" },
            { value: "wide", label: "Wide" },
          ]}
          onChange={(val) =>
            onUpdateTheme({ tokens: { layout_width: val } }, "theme:layout_width")
          }
        />
      </div>

      {/* Design Direction & Interactions */}
      <div className="space-y-3 border-t pt-4">
        <p className="text-xs font-semibold text-foreground">Style Direction &amp; Motion</p>
        <SelectToken
          id="tok-direction"
          label="Design aesthetic"
          value={theme.design_direction || "minimal_modern"}
          options={[
            { value: "minimal_modern", label: "Minimal Modern" },
            { value: "warm_artisan", label: "Warm Artisan" },
            { value: "editorial_luxury", label: "Editorial Luxury" },
            { value: "bold_contemporary", label: "Bold Contemporary" },
            { value: "clinical_calm", label: "Clinical Calm" },
            { value: "professional_corporate", label: "Professional Corporate" },
            { value: "playful_colorful", label: "Playful & Expressive" },
            { value: "nature_organic", label: "Nature & Organic" },
          ]}
          onChange={(val) =>
            onUpdateTheme(
              { tokens: { design_direction: val, design_direction_label: null } },
              "theme:design_direction"
            )
          }
        />
        <SelectToken
          id="tok-motion"
          label="Page entrance & hover feel"
          value={theme.motion_profile || "restrained"}
          options={[
            { value: "none", label: "No animation (static)" },
            { value: "restrained", label: "Restrained & calm" },
            { value: "editorial", label: "Smooth editorial" },
            { value: "scroll_showcase", label: "Showcase reveals" },
          ]}
          onChange={(val) =>
            onUpdateTheme({ tokens: { motion_profile: val } }, "theme:motion_profile")
          }
        />
      </div>
    </div>
  );
}
