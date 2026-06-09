import type { DocumentItem } from "@/types/api";

const STEP_LABELS: Record<string, string> = {
  QUEUED: "Queued",
  OCR_AND_CHUNKING: "OCR and chunking",
  EMBEDDING_INDEXING: "Embedding and indexing",
  RETRYING: "Retrying",
  READY: "Ready",
  FAILED: "Failed",
};

export default function DocumentProgress({ document }: { document: DocumentItem }) {
  if (!["PROCESSING", "OCR_COMPLETED", "EMBEDDING_COMPLETED", "FAILED"].includes(document.status)) {
    return null;
  }

  const progress = Math.max(0, Math.min(100, document.processingProgressPercent ?? (document.status === "FAILED" ? 100 : 0)));
  const step = formatProcessingStep(document.processingStep, document.status);

  return (
    <div className="space-y-1">
      <div className="flex items-center justify-between gap-3 text-xs text-muted-foreground">
        <span>{step}</span>
        <span>{progress}%</span>
      </div>
      <div className="h-2 overflow-hidden rounded-full bg-muted">
        <div className="h-full rounded-full bg-primary transition-all" style={{ width: `${progress}%` }} />
      </div>
      {document.processingAttempt ? (
        <div className="text-xs text-muted-foreground">Attempt {document.processingAttempt}/3</div>
      ) : null}
      {document.status === "FAILED" && document.failureReason ? (
        <div className="break-words text-xs text-destructive">{document.failureReason}</div>
      ) : null}
    </div>
  );
}

function formatProcessingStep(step: string | undefined, fallback: string) {
  if (!step) return fallback;
  const pageMatch = step.match(/^OCR_AND_CHUNKING\s+(.+)$/);
  if (pageMatch) return `OCR and indexing pages ${pageMatch[1]}`;
  return STEP_LABELS[step] || step;
}
