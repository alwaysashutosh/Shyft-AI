import { useState } from "react";

import { useRendererEditor } from "@/components/website/renderer/useRendererEditor";
import { sanitizePlainText } from "@/utils/editorDefaults";

/**
 * Renders plain text in visitor mode and click-to-edit inline controls in editor mode.
 */
export function InlineEditableText({
  value,
  onCommit,
  multiline = false,
  placeholder = "Click to edit...",
  className = "",
}) {
  const editor = useRendererEditor();
  const [isEditingText, setIsEditingText] = useState(false);
  const [draftValue, setDraftValue] = useState(value || "");

  if (!editor?.isEditing) {
    return value ?? null;
  }

  const startEditing = (event) => {
    event.stopPropagation();
    event.preventDefault();
    setDraftValue(value || "");
    setIsEditingText(true);
  };

  const commitEdit = () => {
    setIsEditingText(false);
    const sanitized = sanitizePlainText(draftValue);
    if (sanitized !== (value || "")) {
      onCommit?.(sanitized);
    }
  };

  const handleKeyDown = (event) => {
    if (event.key === "Escape") {
      event.stopPropagation();
      setIsEditingText(false);
      setDraftValue(value || "");
    } else if (event.key === "Enter" && !multiline) {
      event.preventDefault();
      event.stopPropagation();
      commitEdit();
    }
  };

  if (isEditingText) {
    const sharedProps = {
      value: draftValue,
      autoFocus: true,
      onChange: (e) => setDraftValue(e.target.value),
      onBlur: commitEdit,
      onKeyDown: handleKeyDown,
      onClick: (e) => e.stopPropagation(),
      placeholder,
      className: `w-full rounded border border-primary/60 bg-white/95 px-2 py-1 text-inherit font-inherit leading-inherit text-[#1B1D1A] shadow-xs focus:outline-none focus:ring-2 focus:ring-primary/40 ${className}`,
    };

    return multiline ? (
      <textarea rows={3} {...sharedProps} />
    ) : (
      <input type="text" {...sharedProps} />
    );
  }

  return (
    <span
      role="button"
      tabIndex={0}
      title="Click to edit inline"
      onClick={startEditing}
      onKeyDown={(e) => {
        if (e.key === "Enter" || e.key === " ") {
          startEditing(e);
        }
      }}
      className={`inline-block cursor-text rounded px-0.5 -mx-0.5 outline-1 outline-dashed outline-transparent transition-all hover:outline-current/40 hover:bg-black/[0.03] ${className}`}
    >
      {value || <span className="opacity-50">{placeholder}</span>}
    </span>
  );
}
