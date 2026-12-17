import { useMemo } from "react";

import "@/styles/website-renderer.css";
import { WebsiteThemeContext } from "@/components/website/theme/themeContextInstance";
import { buildThemeState } from "@/components/website/theme/themeUtils";

/**
 * Applies sanitized CSS variables, design-direction attributes, and motion tokens to rendered sites.
 */
export function ThemeProvider({ theme, children }) {
  const themeState = useMemo(() => buildThemeState(theme), [theme]);
  const resolved = themeState.theme;

  return (
    <WebsiteThemeContext.Provider value={themeState}>
      <div
        data-slot="website-theme-root"
        data-design-direction={resolved.design_direction || "minimal_modern"}
        data-hero-composition={resolved.hero_composition || "split_editorial"}
        data-motion-profile={resolved.motion_profile || "restrained"}
        className="min-h-full w-full"
        style={themeState.cssVars}
      >
        {children}
      </div>
    </WebsiteThemeContext.Provider>
  );
}
