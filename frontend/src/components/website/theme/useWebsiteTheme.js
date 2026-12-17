import { useContext } from "react";

import { WebsiteThemeContext } from "@/components/website/theme/themeContextInstance";
import { buildThemeState } from "@/components/website/theme/themeUtils";

/**
 * Access sanitized website theme tokens and styling helpers inside WebsiteRenderer.
 */
export function useWebsiteTheme() {
  const ctx = useContext(WebsiteThemeContext);
  if (!ctx) {
    return buildThemeState(null);
  }
  return ctx;
}
