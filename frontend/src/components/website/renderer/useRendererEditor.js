import { useContext } from "react";

import { RendererEditorContext } from "@/components/website/renderer/editorContextInstance";

/**
 * Access optional visual editor callbacks inside WebsiteRenderer & Section components.
 */
export function useRendererEditor() {
  return useContext(RendererEditorContext);
}
