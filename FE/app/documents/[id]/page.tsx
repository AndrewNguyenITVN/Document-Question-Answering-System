"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { Download, FileText, Pencil, Trash2 } from "lucide-react";
import { AppShell } from "@/components/app-shell";
import DocumentProgress from "@/components/document-progress";
import { StatusBadge } from "@/components/status-badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { endpoints } from "@/lib/api";
import { Protected } from "@/lib/auth";
import { formatBytes, formatDate } from "@/lib/utils";
import type { Chunk, DocumentItem, DocumentStatus } from "@/types/api";

const PROCESSING_STATUSES: DocumentStatus[] = ["PROCESSING", "OCR_COMPLETED", "EMBEDDING_COMPLETED"];

export default function DocumentDetailPage() {
  const params = useParams<{ id: string }>();
  const router = useRouter();
  const id = Number(params.id);
  const [doc, setDoc] = useState<DocumentItem | null>(null);
  const [chunks, setChunks] = useState<Chunk[]>([]);
  const [previewUrl, setPreviewUrl] = useState("");
  const [previewType, setPreviewType] = useState("");
  const [initialPage, setInitialPage] = useState<number | undefined>();

  useEffect(() => {
    // Citations link here with ?page=N so the preview opens at the cited page.
    const page = Number(new URLSearchParams(window.location.search).get("page"));
    setInitialPage(Number.isInteger(page) && page > 0 ? page : undefined);
  }, [id]);

  useEffect(() => {
    refreshDocument();
    endpoints.chunks(id).then((res) => setChunks(res.data));
  }, [id]);

  useEffect(() => {
    if (!doc || !PROCESSING_STATUSES.includes(doc.status)) return;
    const timer = window.setInterval(refreshDocument, 3000);
    return () => window.clearInterval(timer);
  }, [doc?.status, id]);

  useEffect(() => {
    let url = "";
    endpoints.documentBlob(id).then((res) => {
      const type = resolvePreviewType(res.data.type, doc?.contentType, doc?.originalFilename);
      const blob = type ? new Blob([res.data], { type }) : res.data;
      url = URL.createObjectURL(blob);
      setPreviewUrl(url);
      setPreviewType(type);
    }).catch(() => {
      setPreviewUrl("");
      setPreviewType("");
    });
    return () => {
      if (url) URL.revokeObjectURL(url);
    };
  }, [id, doc?.contentType, doc?.originalFilename]);

  async function refreshDocument() {
    const res = await endpoints.document(id);
    setDoc(res.data);
    if (res.data.status === "READY") {
      endpoints.chunks(id).then((chunkRes) => setChunks(chunkRes.data));
    }
  }

  async function renameDocument() {
    if (!doc) return;
    const title = window.prompt("New document name", doc.title)?.trim();
    if (!title || title === doc.title) return;
    const res = await endpoints.renameDocument(doc.id, title);
    setDoc(res.data);
  }

  async function deleteDocument() {
    if (!doc || !window.confirm("Delete this document? This cannot be undone.")) return;
    await endpoints.deleteDocument(doc.id);
    router.push("/documents");
  }

  function downloadDocument() {
    if (!doc || !previewUrl) return;
    const link = document.createElement("a");
    link.href = previewUrl;
    link.download = doc.originalFilename || doc.title;
    link.click();
  }

  return (
    <Protected>
      <AppShell>
        <div className="mb-5 flex items-start justify-between gap-3">
          <div className="min-w-0">
            <h1 className="truncate text-2xl font-semibold">{doc?.title || "Document"}</h1>
            <p className="truncate text-sm text-muted-foreground">{doc?.originalFilename}</p>
          </div>
          {doc && (
            <div className="flex shrink-0 gap-2">
              <Button variant="outline" onClick={downloadDocument} disabled={!previewUrl}>
                <Download className="h-4 w-4" />
                Download
              </Button>
              <Button variant="outline" onClick={renameDocument}>
                <Pencil className="h-4 w-4" />
                Rename
              </Button>
              <Button variant="outline" className="text-red-600 hover:text-red-700" onClick={deleteDocument}>
                <Trash2 className="h-4 w-4" />
                Delete
              </Button>
            </div>
          )}
        </div>
        {doc && (
          <div className="grid gap-5 lg:grid-cols-[320px_1fr]">
            <Card>
              <CardHeader>
                <CardTitle>Metadata</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3 text-sm">
                <div className="flex justify-between">
                  <span>Status</span>
                  <StatusBadge status={doc.status} />
                </div>
                <div className="flex justify-between">
                  <span>Size</span>
                  <span>{formatBytes(doc.sizeBytes)}</span>
                </div>
                <div className="flex justify-between">
                  <span>Uploaded</span>
                  <span>{formatDate(doc.createdAt)}</span>
                </div>
                <DocumentProgress document={doc} />
                {doc.failureReason && <div className="rounded-md border border-red-200 bg-red-50 p-3 text-red-700">{doc.failureReason}</div>}
              </CardContent>
            </Card>
            <div className="space-y-5">
              <Card>
                <CardHeader>
                  <CardTitle>Original file</CardTitle>
                </CardHeader>
                <CardContent>
                  <DocumentPreview url={previewUrl} type={previewType || doc.contentType || ""} filename={doc.originalFilename} page={initialPage} onDownload={downloadDocument} />
                </CardContent>
              </Card>
              <Card>
                <CardHeader>
                  <CardTitle>OCR chunks</CardTitle>
                </CardHeader>
                <CardContent className="max-h-[45vh] space-y-3 overflow-auto scrollbar-thin">
                  {chunks.map((chunk) => (
                    <div id={`chunk-${chunk.chunkIndex}`} key={chunk.id} className="rounded-md border p-3">
                      <div className="mb-2 text-xs font-medium text-muted-foreground">Page {chunk.pageNumber || "-"} - Chunk {chunk.chunkIndex}</div>
                      {chunk.layoutType && <div className="mb-2 text-xs text-muted-foreground">Layout: {chunk.layoutType} - Tokens: {chunk.tokenCount || "-"}</div>}
                      <p className="whitespace-pre-wrap text-sm leading-6">{chunk.content}</p>
                    </div>
                  ))}
                </CardContent>
              </Card>
            </div>
          </div>
        )}
      </AppShell>
    </Protected>
  );
}

function resolvePreviewType(blobType?: string, contentType?: string, filename?: string) {
  if (contentType && contentType !== "application/octet-stream") return contentType;
  if (blobType && blobType !== "application/octet-stream") return blobType;
  const lower = filename?.toLowerCase() || "";
  if (lower.endsWith(".pdf")) return "application/pdf";
  if (lower.endsWith(".md") || lower.endsWith(".markdown")) return "text/markdown";
  if (lower.endsWith(".png")) return "image/png";
  if (lower.endsWith(".jpg") || lower.endsWith(".jpeg")) return "image/jpeg";
  if (lower.endsWith(".gif")) return "image/gif";
  if (lower.endsWith(".webp")) return "image/webp";
  return blobType || contentType || "";
}

function DocumentPreview({
  url,
  type,
  filename,
  page,
  onDownload,
}: {
  url: string;
  type: string;
  filename: string;
  page?: number;
  onDownload: () => void;
}) {
  if (!url) {
    return (
      <div className="flex h-[65vh] items-center justify-center rounded-md border bg-muted/30 text-sm text-muted-foreground">
        Loading preview...
      </div>
    );
  }
  if (type.includes("pdf") || filename.toLowerCase().endsWith(".pdf")) {
    return <iframe key={page ?? 0} title={filename} src={page ? `${url}#page=${page}` : url} className="h-[65vh] w-full rounded-md border bg-background" />;
  }
  if (type.startsWith("image/") || /\.(png|jpe?g|gif|webp|bmp)$/i.test(filename)) {
    return (
      <div className="flex max-h-[65vh] justify-center overflow-auto rounded-md border bg-muted/20 p-3">
        <img src={url} alt={filename} className="max-h-[62vh] max-w-full object-contain" />
      </div>
    );
  }
  return (
    <div className="flex h-[40vh] flex-col items-center justify-center gap-3 rounded-md border bg-muted/30 text-sm text-muted-foreground">
      <FileText className="h-10 w-10" />
      <div>This file type cannot be previewed in the browser.</div>
      <Button variant="outline" onClick={onDownload}>
        <Download className="h-4 w-4" />
        Download file
      </Button>
    </div>
  );
}
