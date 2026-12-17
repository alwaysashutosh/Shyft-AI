import { Palette } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

/**
 * Renders a visual token preview card using the website's generated theme tokens.
 */
export function ThemePreviewCard({ theme, websiteName, ctaLabel }) {
  if (!theme) return null;

  const { palette, typography } = theme;
  const radiusClass =
    theme.border_radius === "none"
      ? "rounded-none"
      : theme.border_radius === "sm"
        ? "rounded-sm"
        : theme.border_radius === "lg"
          ? "rounded-xl"
          : theme.border_radius === "full"
            ? "rounded-2xl"
            : "rounded-lg";

  const buttonRadius =
    theme.button_style === "pill" ? "rounded-full" : radiusClass;

  const swatches = [
    { label: "Primary", hex: palette.primary },
    { label: "Secondary", hex: palette.secondary },
    { label: "Accent", hex: palette.accent },
    { label: "Background", hex: palette.background },
    { label: "Text", hex: palette.text_primary },
  ];

  return (
    <Card className="border-border/90 shadow-2xs">
      <CardHeader className="border-b bg-secondary/20 pb-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <CardTitle className="flex items-center gap-2 text-base font-semibold">
            <Palette className="h-4 w-4 text-primary" />
            Theme Preview
          </CardTitle>
          <Badge variant="secondary">{theme.preset_label}</Badge>
        </div>
        <CardDescription className="text-xs">
          Headings: {typography.heading_font} · Body: {typography.body_font} · Spacing:{" "}
          {theme.spacing_scale}
        </CardDescription>
      </CardHeader>

      <CardContent className="space-y-5 pt-5">
        {/* Live mini theme specimen */}
        <div
          className={`border p-5 ${radiusClass}`}
          style={{
            backgroundColor: palette.background,
            borderColor: palette.border,
            color: palette.text_primary,
          }}
        >
          <div
            className={`border p-4 ${radiusClass}`}
            style={{
              backgroundColor: palette.surface,
              borderColor: palette.border,
            }}
          >
            <p
              className="text-xs font-medium uppercase tracking-wider"
              style={{ color: palette.accent }}
            >
              Visual Style Specimen
            </p>
            <h4 className="mt-1.5 text-lg font-semibold" style={{ color: palette.text_primary }}>
              {websiteName}
            </h4>
            <p className="mt-1 text-xs leading-relaxed" style={{ color: palette.text_secondary }}>
              Sample surface, text contrast, and call-to-action button rendered using your
              generated design tokens.
            </p>
            <div className="mt-4 flex flex-wrap items-center gap-2">
              <span
                className={`inline-block px-3.5 py-1.5 text-xs font-medium ${buttonRadius}`}
                style={{
                  backgroundColor: palette.primary,
                  color: palette.text_on_primary,
                }}
              >
                {ctaLabel || "Contact Us"}
              </span>
              <span
                className={`inline-block border px-3 py-1.5 text-xs font-medium ${buttonRadius}`}
                style={{
                  backgroundColor: palette.secondary,
                  borderColor: palette.border,
                  color: palette.text_primary,
                }}
              >
                Secondary Surface
              </span>
            </div>
          </div>
        </div>

        {/* Color palette swatches */}
        <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-5">
          {swatches.map((swatch) => (
            <div key={swatch.label} className="rounded-lg border bg-background p-2.5 text-xs">
              <div
                className="h-7 w-full rounded-md border"
                style={{ backgroundColor: swatch.hex }}
              />
              <p className="mt-1.5 font-medium text-foreground">{swatch.label}</p>
              <p className="font-mono text-[11px] text-muted-foreground">{swatch.hex}</p>
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  );
}
