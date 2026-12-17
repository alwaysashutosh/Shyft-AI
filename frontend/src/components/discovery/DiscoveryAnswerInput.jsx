import { ArrowRight, Check, Loader2 } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { cn } from "@/utils/cn";

/**
 * Conversational answer composer with suggested answer chips and Enter-to-submit.
 */
export function DiscoveryAnswerInput({
  question,
  answer,
  onAnswerChange,
  onSubmit,
  isSubmitting,
  validationError,
}) {
  const suggestions = question?.suggested_answers ?? [];
  const isMultiChoice = question?.question_type === "multi_choice";

  const selectedList = isMultiChoice
    ? answer
        .split(",")
        .map((part) => part.trim())
        .filter(Boolean)
    : [];

  const handleChipClick = (chip) => {
    if (isSubmitting) return;

    if (isMultiChoice) {
      const exists = selectedList.some(
        (item) => item.toLowerCase() === chip.toLowerCase()
      );
      const nextList = exists
        ? selectedList.filter((item) => item.toLowerCase() !== chip.toLowerCase())
        : [...selectedList, chip];
      onAnswerChange(nextList.join(", "));
      return;
    }

    onAnswerChange(chip);
  };

  const isChipSelected = (chip) => {
    if (isMultiChoice) {
      return selectedList.some((item) => item.toLowerCase() === chip.toLowerCase());
    }
    return answer.trim().toLowerCase() === chip.toLowerCase();
  };

  const handleKeyDown = (event) => {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      if (!isSubmitting && answer.trim()) {
        onSubmit();
      }
    }
  };

  const handleFormSubmit = (event) => {
    event.preventDefault();
    if (!isSubmitting) {
      onSubmit();
    }
  };

  return (
    <form
      onSubmit={handleFormSubmit}
      className="space-y-4 rounded-2xl border bg-card p-4 shadow-2xs sm:p-5"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="text-xs font-medium text-muted-foreground">
          Topic: <span className="text-foreground">{question?.label}</span>
        </span>
        {suggestions.length > 0 && (
          <span className="text-xs text-muted-foreground">
            {isMultiChoice ? "Pick one or more, or type your own" : "Pick an option or type your own"}
          </span>
        )}
      </div>

      {suggestions.length > 0 && (
        <div className="flex flex-wrap gap-2" role="group" aria-label="Suggested answers">
          {suggestions.map((chip) => {
            const selected = isChipSelected(chip);
            return (
              <button
                key={chip}
                type="button"
                disabled={isSubmitting}
                onClick={() => handleChipClick(chip)}
                className={cn(
                  "inline-flex items-center gap-1.5 rounded-full border px-3.5 py-1.5 text-xs font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring/50 disabled:opacity-50",
                  selected
                    ? "border-primary bg-primary text-primary-foreground"
                    : "border-border bg-background text-foreground hover:border-primary/40 hover:bg-secondary/60"
                )}
              >
                {selected && <Check className="h-3 w-3" />}
                <span>{chip}</span>
              </button>
            );
          })}
        </div>
      )}

      <div className="space-y-2">
        <Textarea
          value={answer}
          onChange={(e) => onAnswerChange(e.target.value)}
          onKeyDown={handleKeyDown}
          disabled={isSubmitting}
          placeholder="Type your answer in your own words..."
          className="min-h-[88px] resize-y bg-background"
          aria-label="Your answer"
        />

        {validationError && (
          <p role="alert" className="text-xs font-medium text-destructive">
            {validationError}
          </p>
        )}

        <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
          <p className="text-xs text-muted-foreground">
            Press <kbd className="rounded border bg-secondary px-1.5 py-0.5 text-[11px]">Enter</kbd> to send, <kbd className="rounded border bg-secondary px-1.5 py-0.5 text-[11px]">Shift + Enter</kbd> for a new line
          </p>

          <Button type="submit" disabled={isSubmitting || !answer.trim()}>
            {isSubmitting ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" />
                Saving answer...
              </>
            ) : (
              <>
                Send answer
                <ArrowRight className="h-4 w-4" />
              </>
            )}
          </Button>
        </div>
      </div>
    </form>
  );
}
