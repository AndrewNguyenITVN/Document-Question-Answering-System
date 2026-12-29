"use client";

import Link from "next/link";
import { useEffect, useMemo, useRef, useState } from "react";
import { ChevronDown, ChevronUp, ExternalLink, FileText, Loader2, X, ZoomIn, ZoomOut } from "lucide-react";
import { citedSources } from "@/components/chat-message-content";
import { PdfScrollView, type PdfHighlight } from "@/components/pdf-scroll-view";
import { Button } from "@/components/ui/button";
import { endpoints } from "@/lib/api";
import { cn } from "@/lib/utils";
import type { ChatSource } from "@/types/api";

export type SourceSelection = {
  /** Recorded sources at the selected document page. */
  sources: ChatSource[];
  /** All sources recorded for the answer, offered as other locations to inspect. */
  answerSources: ChatSource[];
  /** Answer text; pages it cites are listed directly, the other recorded pages under "Related". */
  answerContent?: string;
};

type Preview = { status: "loading" } | { status: "ready"; url: string; isPdf: boolean } | { status: "error" };

/** Shows the original page behind a citation, with the passage given to the model highlighted on it. */
export function SourcePanel({
  selection,
  onSelect,
  onClose,
  className
}: {
  selection: SourceSelection;
  onSelect: (sources: ChatSource[]) => void;
  onClose: () => void;
  className?: string;
}) {
  const first = selection.sources[0];
  const documentId = first?.documentId;
  const page = first?.pageNumber;
  const preview = useDocumentPreview(documentId, first?.originalFilename);
  const locations = useMemo(() => groupLocations(selection.answerSources), [selection.answerSources]);
  const { cited: citedGroups, related: relatedGroups } = useMemo(
    () => splitByCitation(locations, selection.answerSources, selection.answerContent),
    [locations, selection.answerSources, selection.answerContent]
  );
  const pageCount = locations.reduce((count, group) => count + group.pages.length, 0);
  const relatedCount = relatedGroups.reduce((count, group) => count + group.pages.length, 0);
  const multipleDocuments = locations.length > 1;
  const [showRelated, setShowRelated] = useState(false);
  // Related pages start folded each time the panel opens on another answer.
  useEffect(() => setShowRelated(false), [selection.answerSources]);
  const [zoom, setZoom] = useState(1);
  const [highlightResult, setHighlightResult] = useState<{ highlights: PdfHighlight[]; items: number }>();
  const highlights = useMemo<PdfHighlight[]>(() => selection.sources.flatMap((source) => {
    const text = source.context || source.quote;
    return source.pageNumber && text ? [{ page: source.pageNumber, text }] : [];
  }), [selection.sources]);
  const exact = selection.sources.some((source) => source.exactContext);
  // Items highlighted on the cited page: undefined until it is drawn, 0 when the passage was not found there.
  const matched = highlightResult?.highlights === highlights ? highlightResult.items : undefined;

  return (
    <aside className={cn("flex min-h-0 flex-col rounded-lg border bg-card", className)} aria-label="Cited page">
      <div className="flex items-start justify-between gap-3 border-b px-4 py-3">
        <div className="min-w-0">
          <div className="truncate font-semibold" title={first?.documentTitle}>{first?.documentTitle || "Source"}</div>
          <div className="text-xs text-muted-foreground">{page ? `Page ${page}` : "Page not recorded"}</div>
          {highlights.length > 0 && matched !== undefined && (
            <div className="mt-1 flex items-center gap-1.5 text-xs text-muted-foreground">
              {matched > 0 ? (
                <>
                  <span className="inline-block h-2.5 w-2.5 rounded-sm bg-yellow-400/60" aria-hidden />
                  {exact ? "Highlighted: text given to the model" : "Highlighted: passage reconstructed from this page"}
                </>
              ) : "The passage given to the model could not be located on this page."}
            </div>
          )}
          {pageCount > 1 && (
            <div className="mt-2 space-y-1">
              {citedGroups.map((group, index) => (
                <div key={group.documentKey} className="flex flex-wrap items-center gap-1.5">
                  {multipleDocuments && (
                    <span className="mr-1 max-w-[14rem] truncate text-xs text-muted-foreground" title={group.title}>{group.title}</span>
                  )}
                  {group.pages.map((location) => (
                    <LocationChip key={location.key} title={group.title} location={location} documentId={documentId} page={page} onSelect={onSelect} />
                  ))}
                  {index === citedGroups.length - 1 && relatedCount > 0 && (
                    <RelatedToggle count={relatedCount} open={showRelated} onToggle={() => setShowRelated((open) => !open)} />
                  )}
                </div>
              ))}
              {citedGroups.length === 0 && relatedCount > 0 && (
                <div className="flex flex-wrap items-center gap-1.5">
                  <RelatedToggle count={relatedCount} open={showRelated} onToggle={() => setShowRelated((open) => !open)} />
                </div>
              )}
              {showRelated && (
                <div id="related-pages" className="space-y-1 rounded-md border border-dashed bg-muted/30 p-1.5">
                  {relatedGroups.map((group) => (
                    <div key={group.documentKey} className="flex flex-wrap items-center gap-1.5">
                      {multipleDocuments && (
                        <span className="mr-1 max-w-[14rem] truncate text-xs text-muted-foreground" title={group.title}>{group.title}</span>
                      )}
                      {group.pages.map((location) => (
                        <LocationChip key={location.key} title={group.title} location={location} documentId={documentId} page={page} onSelect={onSelect} />
                      ))}
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
        <div className="flex shrink-0 items-center gap-2">
          {documentId && preview.status === "ready" && preview.isPdf && (
            <div className="flex items-center" aria-label="Zoom">
              <Button variant="ghost" className="h-8 w-8 p-0" onClick={() => setZoom((value) => Math.max(0.5, Math.round((value - 0.1) * 100) / 100))} disabled={zoom <= 0.5} title="Zoom out" aria-label="Zoom out">
                <ZoomOut className="h-4 w-4" />
              </Button>
              <Button variant="ghost" className="h-8 min-w-11 px-1.5 text-xs" onClick={() => setZoom(1)} title="Fit page width">
                {zoom === 1 ? "Fit" : `${Math.round(zoom * 100)}%`}
              </Button>
              <Button variant="ghost" className="h-8 w-8 p-0" onClick={() => setZoom((value) => Math.min(3, Math.round((value + 0.1) * 100) / 100))} disabled={zoom >= 3} title="Zoom in" aria-label="Zoom in">
                <ZoomIn className="h-4 w-4" />
              </Button>
            </div>
          )}
          {documentId && (
            <Button asChild variant="outline" className="h-8 px-2.5 text-xs">
              <Link href={`/documents/${documentId}${page ? `?page=${page}` : ""}`} target="_blank" title="Open the document page in a new tab">
                <ExternalLink className="h-3.5 w-3.5" />
                Open document
              </Link>
            </Button>
          )}
          <Button variant="ghost" className="h-8 w-8 p-0" onClick={onClose} title="Close source panel" aria-label="Close source panel">
            <X className="h-4 w-4" />
          </Button>
        </div>
      </div>

      <div className="flex min-h-0 flex-1 flex-col p-2">
        {!documentId && <PreviewMessage>The document for this source is no longer available.</PreviewMessage>}
        {documentId && preview.status === "loading" && (
          <PreviewMessage><Loader2 className="h-4 w-4 animate-spin" />Loading document...</PreviewMessage>
        )}
        {documentId && preview.status === "error" && <PreviewMessage>Could not load the document preview.</PreviewMessage>}
        {documentId && preview.status === "ready" && (preview.isPdf ? (
          <div className="flex min-h-0 flex-1 flex-col overflow-hidden rounded-md border">
            <PdfScrollView
              url={preview.url}
              zoom={zoom}
              label={`${first?.documentTitle ?? "Document"}${page ? `, page ${page}` : ""}`}
              targetPage={page}
              highlights={highlights}
              onHighlight={(highlightedPage, items) => {
                if (highlightedPage === page) setHighlightResult({ highlights, items });
              }}
            />
          </div>
        ) : (
          <PreviewMessage><FileText className="h-4 w-4" />This file type has no page preview. Use “Open document”.</PreviewMessage>
        ))}
      </div>
    </aside>
  );
}

function PreviewMessage({ children }: { children: React.ReactNode }) {
  return (
    <div className="flex h-full min-h-[300px] items-center justify-center gap-2 rounded-md border bg-muted/30 px-4 text-center text-sm text-muted-foreground">
      {children}
    </div>
  );
}

/** Downloads each document once while the panel is open and releases the object URLs when it closes. */
function useDocumentPreview(documentId: number | undefined, filename: string | undefined): Preview {
  const cache = useRef(new Map<number, { url: string; isPdf: boolean }>());
  const [preview, setPreview] = useState<Preview>({ status: "loading" });

  useEffect(() => {
    if (!documentId) return;
    const cached = cache.current.get(documentId);
    if (cached) {
      setPreview({ status: "ready", ...cached });
      return;
    }
    let cancelled = false;
    setPreview({ status: "loading" });
    endpoints.documentBlob(documentId).then((res) => {
      const isPdf = res.data.type.includes("pdf") || Boolean(filename?.toLowerCase().endsWith(".pdf"));
      const blob = isPdf && !res.data.type.includes("pdf") ? new Blob([res.data], { type: "application/pdf" }) : res.data;
      const entry = { url: URL.createObjectURL(blob), isPdf };
      cache.current.set(documentId, entry);
      if (!cancelled) setPreview({ status: "ready", ...entry });
    }).catch(() => {
      if (!cancelled) setPreview({ status: "error" });
    });
    return () => {
      cancelled = true;
    };
  }, [documentId, filename]);

  useEffect(() => {
    const urls = cache.current;
    return () => urls.forEach((entry) => URL.revokeObjectURL(entry.url));
  }, []);

  return preview;
}

type LocationGroup = ReturnType<typeof groupLocations>[number];
type Location = LocationGroup["pages"][number];

function LocationChip({ title, location, documentId, page, onSelect }: {
  title: string;
  location: Location;
  documentId?: number;
  page?: number;
  onSelect: (sources: ChatSource[]) => void;
}) {
  const active = location.sources[0].documentId === documentId && location.sources[0].pageNumber === page;
  return (
    <button
      type="button"
      onClick={() => onSelect(location.sources)}
      title={`${title}${location.page ? `, page ${location.page}` : ""}`}
      className={cn(
        "rounded border px-2 py-0.5 text-[11px] font-medium",
        active ? "border-primary bg-primary text-primary-foreground" : "bg-muted text-muted-foreground hover:border-primary hover:text-primary"
      )}
    >
      {location.page ? `p. ${location.page}` : "page ?"}
    </button>
  );
}

function RelatedToggle({ count, open, onToggle }: { count: number; open: boolean; onToggle: () => void }) {
  const Icon = open ? ChevronUp : ChevronDown;
  return (
    <button
      type="button"
      onClick={onToggle}
      aria-expanded={open}
      aria-controls="related-pages"
      title={open ? "Hide the pages that were given to the model but are not cited in this answer"
        : "Show the pages that were given to the model but are not cited in this answer"}
      className="inline-flex items-center gap-1 rounded border border-dashed px-2 py-0.5 text-[11px] font-medium text-muted-foreground hover:border-primary hover:text-primary"
    >
      Related ({count})
      <Icon className="h-3 w-3" />
    </button>
  );
}

/** Splits the answer's pages into those its citations point to and the remaining, related ones. */
function splitByCitation(locations: LocationGroup[], answerSources: ChatSource[], answerContent?: string) {
  // Without the answer text nothing can be classified, so every page stays visible as before.
  if (answerContent === undefined) return { cited: locations, related: [] as LocationGroup[] };
  const cited = new Set(citedSources(answerContent, answerSources));
  const pick = (wanted: boolean) => locations
    .map((group) => ({ ...group, pages: group.pages.filter((location) => location.sources.some((source) => cited.has(source)) === wanted) }))
    .filter((group) => group.pages.length > 0);
  return { cited: pick(true), related: pick(false) };
}

function groupLocations(sources: ChatSource[]) {
  const documents = new Map<string, { documentKey: string; title: string; pages: { key: string; page?: number; sources: ChatSource[] }[] }>();
  for (const source of sources) {
    const documentKey = String(source.documentId ?? source.documentTitle ?? "");
    const group = documents.get(documentKey) ?? { documentKey, title: source.documentTitle || "Document", pages: [] };
    const key = `${documentKey}:${source.pageNumber ?? ""}`;
    const location = group.pages.find((item) => item.key === key);
    if (location) location.sources.push(source);
    else group.pages.push({ key, page: source.pageNumber ?? undefined, sources: [source] });
    documents.set(documentKey, group);
  }
  for (const group of documents.values()) group.pages.sort((a, b) => (a.page ?? 0) - (b.page ?? 0));
  return [...documents.values()];
}
