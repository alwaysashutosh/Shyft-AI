import { useEffect, useRef } from "react";
import { Loader2, Sparkles, User } from "lucide-react";

import { cn } from "@/utils/cn";

/**
 * Scrollable conversational transcript with distinct assistant & business owner bubbles.
 */
export function ConversationThread({ messages, pendingAnswer, isThinking }) {
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }, [messages.length, pendingAnswer, isThinking]);

  return (
    <div
      aria-live="polite"
      className="space-y-4 rounded-2xl border bg-card p-4 shadow-2xs sm:p-6"
    >
      {messages.map((message, index) => {
        const isAssistant = message.role === "assistant";
        return (
          <div
            key={`${message.question_id}-${message.role}-${index}`}
            className={cn("flex items-start gap-3", !isAssistant && "justify-end")}
          >
            {isAssistant && (
              <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-secondary text-primary">
                <Sparkles className="h-4 w-4" />
              </div>
            )}

            <div
              className={cn(
                "max-w-[85%] rounded-2xl px-4 py-3 text-sm leading-relaxed sm:max-w-[78%]",
                isAssistant
                  ? "rounded-tl-sm border bg-background text-foreground"
                  : "rounded-tr-sm bg-primary text-primary-foreground"
              )}
            >
              <p className="whitespace-pre-wrap">{message.content}</p>
            </div>

            {!isAssistant && (
              <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-primary/15 text-primary">
                <User className="h-4 w-4" />
              </div>
            )}
          </div>
        );
      })}

      {/* Optimistic user message while waiting for backend + Gemini */}
      {pendingAnswer && (
        <div className="flex items-start justify-end gap-3">
          <div className="max-w-[85%] rounded-2xl rounded-tr-sm bg-primary/90 px-4 py-3 text-sm leading-relaxed text-primary-foreground sm:max-w-[78%]">
            <p className="whitespace-pre-wrap">{pendingAnswer}</p>
          </div>
          <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-primary/15 text-primary">
            <User className="h-4 w-4" />
          </div>
        </div>
      )}

      {/* AI thinking indicator */}
      {isThinking && (
        <div className="flex items-start gap-3">
          <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-secondary text-primary">
            <Sparkles className="h-4 w-4" />
          </div>
          <div className="inline-flex items-center gap-2 rounded-2xl rounded-tl-sm border bg-background px-4 py-3 text-xs font-medium text-muted-foreground">
            <Loader2 className="h-3.5 w-3.5 animate-spin text-primary" />
            <span>Thinking about what to ask next...</span>
          </div>
        </div>
      )}

      <div ref={bottomRef} />
    </div>
  );
}
