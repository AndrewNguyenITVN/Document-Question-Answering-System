import type { FeedbackReason } from "@/types/api";

export const FEEDBACK_REASONS: { value: FeedbackReason; label: string; hint: string }[] = [
  { value: "INCORRECT", label: "Incorrect answer", hint: "The answer states something wrong." },
  { value: "INCOMPLETE", label: "Incomplete answer", hint: "Part of the answer is missing." },
  { value: "NOT_SUPPORTED_BY_DOCUMENT", label: "Not supported by the document", hint: "The document does not contain this information." },
  { value: "WRONG_SOURCE", label: "Wrong or missing source", hint: "The cited page or excerpt does not support the answer." },
  { value: "UNCLEAR", label: "Unclear answer", hint: "The answer is hard to understand." },
  { value: "OTHER", label: "Other", hint: "Describe the problem in the comment." }
];

export function feedbackReasonLabel(reason?: FeedbackReason | null): string {
  return FEEDBACK_REASONS.find((item) => item.value === reason)?.label ?? "No reason given";
}

export const FEEDBACK_COMMENT_MAX_LENGTH = 2000;
