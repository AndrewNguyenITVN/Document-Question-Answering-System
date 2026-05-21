import { Badge } from "@/components/ui/badge";
import type { DocumentStatus } from "@/types/api";

const classes: Record<DocumentStatus, string> = {
  UPLOADED: "border-slate-300 bg-slate-50 text-slate-700",
  PROCESSING: "border-amber-300 bg-amber-50 text-amber-700",
  OCR_COMPLETED: "border-sky-300 bg-sky-50 text-sky-700",
  EMBEDDING_COMPLETED: "border-indigo-300 bg-indigo-50 text-indigo-700",
  READY: "border-emerald-300 bg-emerald-50 text-emerald-700",
  FAILED: "border-red-300 bg-red-50 text-red-700"
};

export function StatusBadge({ status }: { status: DocumentStatus }) {
  return <Badge className={classes[status]}>{status}</Badge>;
}
