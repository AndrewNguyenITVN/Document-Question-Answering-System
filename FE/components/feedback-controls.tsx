"use client";

import { useState } from "react";
import { Check, Loader2, ThumbsDown, ThumbsUp } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { endpoints } from "@/lib/api";
import { FEEDBACK_COMMENT_MAX_LENGTH, FEEDBACK_REASONS, feedbackReasonLabel } from "@/lib/feedback";
import { cn } from "@/lib/utils";
import type { Feedback, FeedbackRating, FeedbackReason } from "@/types/api";

type Props = {
  messageId: number;
  current?: Feedback;
  onSaved: (feedback: Feedback) => void;
};

export default function FeedbackControls({ messageId, current, onSaved }: Props) {
  const [open, setOpen] = useState(false);
  const [reason, setReason] = useState<FeedbackReason | null>(null);
  const [comment, setComment] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [saved, setSaved] = useState(false);

  const commentRequired = reason === "OTHER";
  const canSubmit = Boolean(reason) && (!commentRequired || comment.trim().length > 0) && !saving;

  async function submit(rating: FeedbackRating, nextReason: FeedbackReason | null, nextComment: string) {
    setSaving(true);
    setError("");
    setSaved(false);
    try {
      const res = await endpoints.feedback(messageId, rating, nextReason, nextComment.trim() || undefined);
      onSaved(res.data);
      setOpen(false);
      setSaved(true);
    } catch {
      setError("Could not save feedback. Please try again.");
    } finally {
      setSaving(false);
    }
  }

  function openNegativeForm() {
    setReason(current?.rating === "DOWN" ? current.reason ?? null : null);
    setComment(current?.rating === "DOWN" ? current.comment ?? "" : "");
    setError("");
    setSaved(false);
    setOpen((value) => !value);
  }

  return (
    <div className="mt-3 space-y-2">
      <div className="flex flex-wrap items-center gap-2">
        <Button
          variant={current?.rating === "UP" ? "default" : "outline"}
          className="h-8 px-2"
          aria-pressed={current?.rating === "UP"}
          title="Helpful answer"
          disabled={saving}
          onClick={() => submit("UP", null, "")}
        >
          <ThumbsUp className="h-4 w-4" />
        </Button>
        <Button
          variant={current?.rating === "DOWN" ? "default" : "outline"}
          className="h-8 px-2"
          aria-pressed={current?.rating === "DOWN"}
          aria-expanded={open}
          title="Report a problem with this answer"
          disabled={saving}
          onClick={openNegativeForm}
        >
          <ThumbsDown className="h-4 w-4" />
        </Button>
        {saving && <Loader2 className="h-4 w-4 animate-spin text-muted-foreground" />}
        {saved && !open && (
          <span className="flex items-center gap-1 text-xs text-muted-foreground">
            <Check className="h-3.5 w-3.5" /> Feedback saved
          </span>
        )}
        {current?.rating === "DOWN" && !open && (
          <span className="text-xs text-muted-foreground">Reported: {feedbackReasonLabel(current.reason)}</span>
        )}
      </div>

      {open && (
        <form
          className="space-y-3 rounded-md border bg-card p-3"
          onSubmit={(event) => {
            event.preventDefault();
            if (canSubmit) void submit("DOWN", reason, comment);
          }}
        >
          <fieldset>
            <legend className="mb-2 text-sm font-medium">What was wrong with this answer?</legend>
            <div className="flex flex-wrap gap-2">
              {FEEDBACK_REASONS.map((item) => (
                <button
                  key={item.value}
                  type="button"
                  title={item.hint}
                  aria-pressed={reason === item.value}
                  onClick={() => setReason(item.value)}
                  className={cn(
                    "rounded-full border px-3 py-1 text-xs transition-colors hover:bg-muted",
                    reason === item.value && "border-primary bg-primary text-primary-foreground hover:bg-primary"
                  )}
                >
                  {item.label}
                </button>
              ))}
            </div>
          </fieldset>
          <div>
            <label htmlFor={`feedback-comment-${messageId}`} className="mb-1 block text-xs text-muted-foreground">
              {commentRequired ? "Comment (required)" : "Comment (optional)"}
            </label>
            <Textarea
              id={`feedback-comment-${messageId}`}
              className="min-h-16"
              maxLength={FEEDBACK_COMMENT_MAX_LENGTH}
              value={comment}
              onChange={(event) => setComment(event.target.value)}
              placeholder="For example: the value should come from Table 2 on page 5."
            />
            <div className="mt-1 text-right text-xs text-muted-foreground">
              {comment.length}/{FEEDBACK_COMMENT_MAX_LENGTH}
            </div>
          </div>
          {error && <div className="text-xs text-red-600">{error}</div>}
          <div className="flex justify-end gap-2">
            <Button type="button" variant="ghost" className="h-8" onClick={() => setOpen(false)}>Cancel</Button>
            <Button type="submit" className="h-8" disabled={!canSubmit}>
              {saving && <Loader2 className="h-4 w-4 animate-spin" />}
              Send feedback
            </Button>
          </div>
        </form>
      )}
      {error && !open && <div className="text-xs text-red-600">{error}</div>}
    </div>
  );
}
