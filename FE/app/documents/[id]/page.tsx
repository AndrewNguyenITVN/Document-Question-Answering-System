"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { useParams, useRouter, useSearchParams } from "next/navigation";
import { Download, FileText, Pencil, Trash2 } from "lucide-react";
import { AppShell } from "@/components/app-shell";
import { StatusBadge } from "@/components/status-badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { endpoints } from "@/lib/api";
import { Protected } from "@/lib/auth";
import { cn, formatBytes, formatDate } from "@/lib/utils";
import type { Chunk, DocumentItem } from "@/types/api";

export default function DocumentDetailPage() {
  const params = useParams<{ id: string }>();
  const searchParams = useSearchParams();
  const router = useRouter();
  const id = Number(params.id);
  const targetPage = Number(searchParams.get("page") || "");
  const targetChunk = Number(searchParams.get("chunk") || "");
  const targetQuote = searchParams.get("quote") || "";
  const highlightedChunk = Number.isFinite(targetChunk) ? targetChunk : null;
  const [doc, setDoc] = useState<DocumentItem | null>(null);
  const [chunks, setChunks] = useState<Chunk[]>([]);
  const [previewUrl, setPreviewUrl] = useState("");
  const [previewType, setPreviewType] = useState("");
  const chunkRefs = useRef<Record<number, HTMLDivElement | null>>({});

  useEffect(() => {
    endpoints.document(id).then((res) => setDoc(res.data));
    endpoints.chunks(id).then((res) => setChunks(res.data));
  }, [id]);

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

  useEffect(() => {
    if (highlightedChunk == null) return;
    chunkRefs.current[highlightedChunk]?.scrollIntoView({ block: "center", behavior: "smooth" });
  }, [highlightedChunk, chunks]);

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

  const pdfPreviewUrl = useMemo(() => {
    if (!previewUrl) return "";
    return Number.isFinite(targetPage) && targetPage > 0 ? `${previewUrl}#page=${targetPage}` : previewUrl;
  }, [previewUrl, targetPage]);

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

        {targetQuote && (
          <Card className="mb-5 border-primary/40">
            <CardHeader>
              <CardTitle>Citation quote</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="whitespace-pre-wrap text-sm leading-6">{targetQuote}</p>
            </CardContent>
          </Card>
        )}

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
                {doc.failureReason && <div className="rounded-md border border-red-200 bg-red-50 p-3 text-red-700">{doc.failureReason}</div>}
              </CardContent>
            </Card>
            <div className="space-y-5">
              <Card>
                <CardHeader>
                  <CardTitle>Original file</CardTitle>
                </CardHeader>
                <CardContent>
                  <DocumentPreview url={pdfPreviewUrl} type={previewType || doc.contentType || ""} filename={doc.originalFilename} onDownload={downloadDocument} />
                </CardContent>
              </Card>
              <Card>
                <CardHeader>
                  <CardTitle>OCR chunks</CardTitle>
                </CardHeader>
                <CardContent className="max-h-[45vh] space-y-3 overflow-auto scrollbar-thin">
                  {chunks.map((chunk) => {
                    const active = highlightedChunk === chunk.chunkIndex;
                    return (
                      <div
                        id={`chunk-${chunk.chunkIndex}`}
                        key={chunk.id}
                        ref={(element) => {
                          chunkRefs.current[chunk.chunkIndex] = element;
                        }}
                        className={cn("rounded-md border p-3", active && "border-primary bg-primary/5 ring-1 ring-primary")}
                      >
                        <div className="mb-2 text-xs font-medium text-muted-foreground">Page {chunk.pageNumber || "-"} - Chunk {chunk.chunkIndex}</div>
                        {chunk.layoutType && <div className="mb-2 text-xs text-muted-foreground">Layout: {chunk.layoutType} - Tokens: {chunk.tokenCount || "-"}</div>}
                        <p className="whitespace-pre-wrap text-sm leading-6">{chunk.content}</p>
                      </div>
                    );
                  })}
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
  onDownload,
}: {
  url: string;
  type: string;
  filename: string;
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
    return <iframe title={filename} src={url} className="h-[65vh] w-full rounded-md border bg-background" />;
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
