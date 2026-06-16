"use client";

import { useEffect, useMemo, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { Download, FileText, Pencil, Table2, Trash2 } from "lucide-react";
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

type ChunkMetadata = {
  sectionNumber?: string | null;
  sectionTitle?: string | null;
  headingPath?: string[];
  sectionKey?: string | null;
  sectionChunkIndex?: number | null;
  extra?: {
    source?: string;
    tableIndex?: number;
    tableRows?: number;
    tableCols?: number;
    tableBBox?: number[];
    tableHeader?: string[];
    [key: string]: unknown;
  };
};

type SectionSummary = {
  key: string;
  title: string;
  number?: string | null;
  pages: number[];
  chunks: number;
};

type TableSummary = {
  chunk: Chunk;
  metadata: ChunkMetadata | null;
  rows?: number;
  cols?: number;
  tableIndex?: number;
};

type DocumentAnalysis = {
  totalChunks: number;
  pagesWithChunks: number;
  maxPage: number | null;
  avgTokens: number;
  layoutCounts: Array<{ layout: string; count: number }>;
  sections: SectionSummary[];
  tables: TableSummary[];
  veryShortChunks: Chunk[];
  titleChunks: Chunk[];
  pagesWithoutChunks: number[];
};

export default function DocumentDetailPage() {
  const params = useParams<{ id: string }>();
  const router = useRouter();
  const id = Number(params.id);
  const [doc, setDoc] = useState<DocumentItem | null>(null);
  const [chunks, setChunks] = useState<Chunk[]>([]);
  const [previewUrl, setPreviewUrl] = useState("");
  const [previewType, setPreviewType] = useState("");

  const analysis = useMemo(() => analyzeDocument(chunks), [chunks]);

  useEffect(() => {
    refreshDocument();
    endpoints.chunks(id).then((res) => setChunks(res.data as Chunk[]));
    let objectUrl = "";

    async function loadPreview() {
      const res = await endpoints.documentBlob(id);
      const blob = res.data;
      setPreviewType(resolvePreviewType(blob.type, undefined, doc?.originalFilename));
      objectUrl = URL.createObjectURL(blob);
      setPreviewUrl(objectUrl);
    }

    loadPreview();
    return () => {
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [id]);

  useEffect(() => {
    if (!doc || !PROCESSING_STATUSES.includes(doc.status)) return;
    const timer = window.setInterval(refreshDocument, 3000);
    return () => window.clearInterval(timer);
  }, [doc?.status, id]);

  async function refreshDocument() {
    const res = await endpoints.document(id);
    setDoc(res.data);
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
            <div className="space-y-5">
              <Card>
                <CardHeader>
                  <CardTitle>Metadata</CardTitle>
                </CardHeader>
                <CardContent className="space-y-3 text-sm">
                  <InfoRow label="Status" value={<StatusBadge status={doc.status} />} />
                  <InfoRow label="Size" value={formatBytes(doc.sizeBytes)} />
                  <InfoRow label="Uploaded" value={formatDate(doc.createdAt)} />
                  <DocumentProgress document={doc} />
                  {doc.failureReason && <div className="rounded-md border border-red-200 bg-red-50 p-3 text-red-700">{doc.failureReason}</div>}
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle>Ingest summary</CardTitle>
                </CardHeader>
                <CardContent className="grid grid-cols-2 gap-3 text-sm">
                  <Metric label="Pages" value={analysis.maxPage || "-"} />
                  <Metric label="Chunks" value={analysis.totalChunks} />
                  <Metric label="Sections" value={analysis.sections.length} />
                  <Metric label="Tables" value={analysis.tables.length} />
                  <Metric label="Avg tokens" value={analysis.avgTokens || "-"} />
                  <Metric label="Short chunks" value={analysis.veryShortChunks.length} />
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle>Quality flags</CardTitle>
                </CardHeader>
                <CardContent className="space-y-2 text-sm">
                  <Flag label="Very short chunks" value={analysis.veryShortChunks.length} />
                  <Flag label="Title chunks" value={analysis.titleChunks.length} />
                  <Flag label="Missing page gaps" value={analysis.pagesWithoutChunks.length} />
                  <Flag label="Table chunks" value={analysis.tables.length} />
                </CardContent>
              </Card>
            </div>

            <div className="space-y-5">
              <Card>
                <CardHeader>
                  <CardTitle>Original file</CardTitle>
                </CardHeader>
                <CardContent>
                  <DocumentPreview url={previewUrl} type={previewType || doc.contentType || ""} filename={doc.originalFilename} onDownload={downloadDocument} />
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle>Chunk distribution</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
                    {analysis.layoutCounts.map((item) => (
                      <Metric key={item.layout} label={item.layout} value={item.count} />
                    ))}
                    {!analysis.layoutCounts.length && <div className="text-sm text-muted-foreground">No chunks yet.</div>}
                  </div>
                </CardContent>
              </Card>

              <div className="grid gap-5 xl:grid-cols-2">
                <Card>
                  <CardHeader>
                    <CardTitle>Section outline</CardTitle>
                  </CardHeader>
                  <CardContent className="max-h-[38vh] space-y-2 overflow-auto text-sm scrollbar-thin">
                    {analysis.sections.map((section) => (
                      <a key={section.key} href={`#chunk-${firstChunkInSection(chunks, section.key)}`} className="block rounded-md border p-3 hover:bg-muted">
                        <div className="font-medium">{section.title}</div>
                        <div className="mt-1 text-xs text-muted-foreground">
                          {section.chunks} chunks · pages {formatPageList(section.pages)}
                        </div>
                      </a>
                    ))}
                    {!analysis.sections.length && <div className="text-muted-foreground">No sections detected.</div>}
                  </CardContent>
                </Card>

                <Card>
                  <CardHeader>
                    <CardTitle>Detected tables</CardTitle>
                  </CardHeader>
                  <CardContent className="max-h-[38vh] space-y-2 overflow-auto text-sm scrollbar-thin">
                    {analysis.tables.map((table) => (
                      <a key={table.chunk.id} href={`#chunk-${table.chunk.chunkIndex}`} className="block rounded-md border p-3 hover:bg-muted">
                        <div className="flex items-center gap-2 font-medium">
                          <Table2 className="h-4 w-4" />
                          Page {table.chunk.pageNumber || "-"} · Table {table.tableIndex ?? "-"}
                        </div>
                        <div className="mt-1 text-xs text-muted-foreground">
                          {table.rows || "-"} rows · {table.cols || "-"} cols · chunk {table.chunk.chunkIndex}
                        </div>
                      </a>
                    ))}
                    {!analysis.tables.length && <div className="text-muted-foreground">No tables detected.</div>}
                  </CardContent>
                </Card>
              </div>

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

function analyzeDocument(chunks: Chunk[]): DocumentAnalysis {
  const layoutCounts = new Map<string, number>();
  const pages = new Set<number>();
  const sections = new Map<string, SectionSummary>();
  const tables: TableSummary[] = [];
  const veryShortChunks: Chunk[] = [];
  const titleChunks: Chunk[] = [];
  let totalTokens = 0;

  for (const chunk of chunks) {
    const layout = chunk.layoutType || "unknown";
    const metadata = parseMetadata(chunk.metadataJson);
    layoutCounts.set(layout, (layoutCounts.get(layout) || 0) + 1);
    totalTokens += chunk.tokenCount || countTokens(chunk.content);
    if (chunk.pageNumber) pages.add(chunk.pageNumber);
    if (isVeryShort(chunk)) veryShortChunks.push(chunk);
    if (layout === "title") titleChunks.push(chunk);

    const sectionKey = metadata?.sectionKey || metadata?.headingPath?.join(" / ");
    if (sectionKey) {
      const title = metadata?.headingPath?.at(-1) || [metadata?.sectionNumber, metadata?.sectionTitle].filter(Boolean).join(" ") || sectionKey;
      const summary = sections.get(sectionKey) || { key: sectionKey, title, number: metadata?.sectionNumber, pages: [], chunks: 0 };
      summary.chunks += 1;
      if (chunk.pageNumber && !summary.pages.includes(chunk.pageNumber)) summary.pages.push(chunk.pageNumber);
      sections.set(sectionKey, summary);
    }

    if (layout === "table" || metadata?.extra?.source === "pymupdf_find_tables") {
      tables.push({
        chunk,
        metadata,
        rows: metadata?.extra?.tableRows,
        cols: metadata?.extra?.tableCols,
        tableIndex: metadata?.extra?.tableIndex,
      });
    }
  }

  const maxPage = pages.size ? Math.max(...pages) : null;
  const pagesWithoutChunks = maxPage ? Array.from({ length: maxPage }, (_, index) => index + 1).filter((page) => !pages.has(page)) : [];

  return {
    totalChunks: chunks.length,
    pagesWithChunks: pages.size,
    maxPage,
    avgTokens: chunks.length ? Math.round(totalTokens / chunks.length) : 0,
    layoutCounts: Array.from(layoutCounts, ([layout, count]) => ({ layout, count })).sort((a, b) => b.count - a.count),
    sections: Array.from(sections.values()).map((section) => ({ ...section, pages: section.pages.sort((a, b) => a - b) })),
    tables,
    veryShortChunks,
    titleChunks,
    pagesWithoutChunks,
  };
}

function parseMetadata(value?: string): ChunkMetadata | null {
  if (!value) return null;
  try {
    return JSON.parse(value) as ChunkMetadata;
  } catch {
    return null;
  }
}

function countTokens(content: string) {
  return content.trim() ? content.trim().split(/\s+/).length : 0;
}

function isVeryShort(chunk: Chunk) {
  return countTokens(chunk.content) <= 10 && chunk.content.trim().length < 120;
}

function firstChunkInSection(chunks: Chunk[], sectionKey: string) {
  const match = chunks.find((chunk) => {
    const metadata = parseMetadata(chunk.metadataJson);
    return metadata?.sectionKey === sectionKey || metadata?.headingPath?.join(" / ") === sectionKey;
  });
  return match?.chunkIndex ?? "";
}

function formatPageList(pages: number[]) {
  if (!pages.length) return "-";
  if (pages.length <= 4) return pages.join(", ");
  return `${pages.slice(0, 3).join(", ")}...${pages[pages.length - 1]}`;
}

function InfoRow({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <div className="flex items-center justify-between gap-3">
      <span>{label}</span>
      <span className="text-right">{value}</span>
    </div>
  );
}

function Metric({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <div className="rounded-md border p-3">
      <div className="text-xs text-muted-foreground">{label}</div>
      <div className="mt-1 text-lg font-semibold">{value}</div>
    </div>
  );
}

function Flag({ label, value }: { label: string; value: number }) {
  return (
    <div className="flex items-center justify-between rounded-md border px-3 py-2">
      <span>{label}</span>
      <span className={value ? "font-medium text-amber-700" : "text-muted-foreground"}>{value}</span>
    </div>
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
    return <div className="flex h-[65vh] items-center justify-center rounded-md border bg-muted/30 text-muted-foreground">Loading preview...</div>;
  }

  if (type.includes("pdf") || filename.toLowerCase().endsWith(".pdf")) {
    return <iframe title={filename} src={url} className="h-[65vh] w-full rounded-md border bg-background" />;
  }

  if (type.startsWith("image/") || /\.(png|jpe?g|gif|webp|bmp)$/i.test(filename)) {
    return (
      <div className="flex max-h-[65vh] justify-center overflow-auto rounded-md border bg-muted/30 p-3">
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
