import { useState } from "react";
import { ChevronDown } from "lucide-react";

import { InlineEditableText } from "@/components/website/renderer/InlineEditableText";
import { useRendererEditor } from "@/components/website/renderer/useRendererEditor";
import { SectionShell } from "@/components/website/sections/SectionShell";
import { useWebsiteTheme } from "@/components/website/theme/useWebsiteTheme";

export function FAQSection({ section }) {
  const { theme, getCardStyles } = useWebsiteTheme();
  const editor = useRendererEditor();
  const items = Array.isArray(section?.content?.items) ? section.content.items : [];
  const [openIdx, setOpenIdx] = useState(0);

  if (items.length === 0 && !editor?.isEditing) return null;

  const updateFaq = (index, field, val) => {
    const next = items.map((f, i) => (i === index ? { ...f, [field]: val } : f));
    editor?.onUpdateSection?.(
      section.section_id,
      { content: { items: next } },
      `section:${section.section_id}:faq:${index}:${field}`
    );
  };

  return (
    <SectionShell section={section} title={section?.title} subtitle={section?.subtitle}>
      <div className="max-w-3xl space-y-3">
        {items.map((faq, idx) => {
          const isOpen = openIdx === idx;
          return (
            <div key={`${faq.question}-${idx}`} className="overflow-hidden" style={getCardStyles()}>
              <button
                type="button"
                aria-expanded={isOpen}
                onClick={() => setOpenIdx(isOpen ? -1 : idx)}
                className="flex w-full cursor-pointer items-center justify-between gap-4 px-5 py-4 text-left"
              >
                <span className="text-sm font-semibold">
                  <InlineEditableText
                    value={faq.question}
                    onCommit={(val) => updateFaq(idx, "question", val)}
                  />
                </span>
                <ChevronDown
                  className={`h-4 w-4 shrink-0 transition-transform duration-200 ${
                    isOpen ? "rotate-180" : ""
                  }`}
                  style={{ color: theme.palette.text_secondary }}
                />
              </button>
              {isOpen && (
                <div
                  className="border-t px-5 py-3.5 text-sm leading-relaxed"
                  style={{
                    borderColor: theme.palette.border,
                    color: theme.palette.text_secondary,
                  }}
                >
                  <InlineEditableText
                    value={faq.answer}
                    multiline
                    onCommit={(val) => updateFaq(idx, "answer", val)}
                  />
                </div>
              )}
            </div>
          );
        })}
      </div>
    </SectionShell>
  );
}
