"use client";

import { useCallback, useRef, useState, type ReactNode } from "react";
import { ChevronLeft, ChevronRight, Link2, Link2Off, ZoomIn, ZoomOut } from "lucide-react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { PdfScrollView, type PdfScrollViewHandle } from "@/components/pdf-scroll-view";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

/** Original and translated PDFs side by side; scrolling one moves the other to the same place on the same page. */
export function PdfCompare({
  originalUrl,
  translatedUrl,
  originalLabel,
  translatedLabel,
  title,
  actions
}: {
  originalUrl: string;
  translatedUrl: string;
  originalLabel: string;
  translatedLabel: string;
  title: ReactNode;
  actions: ReactNode;
}) {
  const left = useRef<PdfScrollViewHandle>(null);
  const right = useRef<PdfScrollViewHandle>(null);
  // The side the reader scrolled last drives the page number and, when synchronised, the other side.
  const active = useRef<"left" | "right">("left");
  const [sync, setSync] = useState(true);
  const [zoom, setZoom] = useState(1);
  const [page, setPage] = useState(1);
  const [draft, setDraft] = useState("1");
  const [pageCount, setPageCount] = useState<number>();

  const showPage = useCallback((next: number) => {
    setPage(next);
    setDraft(String(next));
  }, []);
  const onLeftPage = useCallback((next: number) => {
    if (active.current === "left") showPage(next);
  }, [showPage]);
  const onRightPage = useCallback((next: number) => {
    if (active.current === "right") showPage(next);
  }, [showPage]);

  function follow(side: "left" | "right", byUser: boolean) {
    if (!byUser) return;
    active.current = side;
    if (!sync) return;
    const [from, to] = side === "left" ? [left, right] : [right, left];
    const position = from.current?.position();
    if (position) to.current?.scrollTo(position);
  }

  function toggleSync() {
    if (!sync) {
      // Re-align on the side being read before linking the two again.
      const [from, to] = active.current === "left" ? [left, right] : [right, left];
      const position = from.current?.position();
      if (position) to.current?.scrollTo(position);
    }
    setSync(!sync);
  }

  function goTo(next: number) {
    const bounded = Math.max(1, pageCount ? Math.min(pageCount, next) : next);
    left.current?.scrollTo({ page: bounded - 1, fraction: 0 });
    right.current?.scrollTo({ page: bounded - 1, fraction: 0 });
    showPage(bounded);
  }

  function changeZoom(next: number) {
    setZoom(Math.min(3, Math.max(0.5, Math.round(next * 100) / 100)));
  }

  const controls = (
    <div className="flex flex-wrap items-center gap-3">
      <div className="flex items-center gap-1.5" aria-label="Page">
        <Button variant="outline" className="h-8 w-8 p-0" onClick={() => goTo(page - 1)} disabled={page <= 1} title="Previous page" aria-label="Previous page">
          <ChevronLeft className="h-4 w-4" />
        </Button>
        <form
          className="flex items-center gap-1.5 text-sm"
          onSubmit={(event) => {
            event.preventDefault();
            const value = Number(draft);
            if (Number.isInteger(value) && value > 0) goTo(value);
            else setDraft(String(page));
          }}
        >
          <span className="text-muted-foreground">Page</span>
          <input
            className="h-8 w-14 rounded-md border bg-background px-2 text-center"
            inputMode="numeric"
            value={draft}
            onChange={(event) => setDraft(event.target.value.replace(/\D/g, ""))}
            onBlur={() => setDraft(String(page))}
            aria-label="Page number"
          />
          {pageCount && <span className="text-muted-foreground">/ {pageCount}</span>}
        </form>
        <Button
          variant="outline"
          className="h-8 w-8 p-0"
          onClick={() => goTo(page + 1)}
          disabled={Boolean(pageCount && page >= pageCount)}
          title="Next page"
          aria-label="Next page"
        >
          <ChevronRight className="h-4 w-4" />
        </Button>
      </div>
      <div className="flex items-center gap-1" aria-label="Zoom">
        <Button variant="outline" className="h-8 w-8 p-0" onClick={() => changeZoom(zoom - 0.1)} disabled={zoom <= 0.5} title="Zoom out" aria-label="Zoom out">
          <ZoomOut className="h-4 w-4" />
        </Button>
        <Button variant="ghost" className="h-8 min-w-14 px-2 text-xs" onClick={() => changeZoom(1)} title="Fit page width">
          {zoom === 1 ? "Fit" : `${Math.round(zoom * 100)}%`}
        </Button>
        <Button variant="outline" className="h-8 w-8 p-0" onClick={() => changeZoom(zoom + 0.1)} disabled={zoom >= 3} title="Zoom in" aria-label="Zoom in">
          <ZoomIn className="h-4 w-4" />
        </Button>
      </div>
      <Button
        variant={sync ? "default" : "outline"}
        className="h-8 px-3 text-xs"
        onClick={toggleSync}
        title={sync ? "Scroll each side on its own" : "Scroll both sides together"}
        aria-pressed={sync}
      >
        {sync ? <Link2 className="h-3.5 w-3.5" /> : <Link2Off className="h-3.5 w-3.5" />}
        Sync scroll
      </Button>
    </div>
  );

  return (
    <CompareFrame title={title} controls={controls} actions={actions}>
      <ComparePane label={originalLabel}>
        <PdfScrollView ref={left} url={originalUrl} zoom={zoom} label={originalLabel} onLoad={setPageCount}
          onScroll={(byUser) => follow("left", byUser)} onPageChange={onLeftPage} />
      </ComparePane>
      <ComparePane label={translatedLabel}>
        <PdfScrollView ref={right} url={translatedUrl} zoom={zoom} label={translatedLabel}
          onScroll={(byUser) => follow("right", byUser)} onPageChange={onRightPage} />
      </ComparePane>
    </CompareFrame>
  );
}

function ComparePane({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="flex min-h-[420px] flex-col overflow-hidden rounded-lg border bg-card">
      <div className="border-b px-3 py-0.5 text-[11px] font-medium text-muted-foreground">{label}</div>
      {children}
    </div>
  );
}

/** Original and translated Markdown side by side; scrolling either column scrolls the other proportionally. */
export function MarkdownCompare({
  original,
  translated,
  originalLabel,
  translatedLabel,
  title,
  actions
}: {
  original: string;
  translated: string;
  originalLabel: string;
  translatedLabel: string;
  title: ReactNode;
  actions: ReactNode;
}) {
  const left = useRef<HTMLDivElement>(null);
  const right = useRef<HTMLDivElement>(null);
  const syncing = useRef<HTMLDivElement | null>(null);

  function follow(source: HTMLDivElement | null, target: HTMLDivElement | null) {
    if (!source || !target) return;
    // Ignore the scroll event caused by our own update of the other column.
    if (syncing.current === source) {
      syncing.current = null;
      return;
    }
    const range = source.scrollHeight - source.clientHeight;
    syncing.current = target;
    target.scrollTop = range > 0 ? (source.scrollTop / range) * (target.scrollHeight - target.clientHeight) : 0;
  }

  return (
    <CompareFrame title={title} controls={<span className="text-xs text-muted-foreground">Scrolling is synchronised</span>} actions={actions}>
      <MarkdownPane label={originalLabel} markdown={original} paneRef={left} onScroll={() => follow(left.current, right.current)} />
      <MarkdownPane label={translatedLabel} markdown={translated} paneRef={right} onScroll={() => follow(right.current, left.current)} />
    </CompareFrame>
  );
}

function MarkdownPane({
  label,
  markdown,
  paneRef,
  onScroll
}: {
  label: string;
  markdown: string;
  paneRef: React.RefObject<HTMLDivElement | null>;
  onScroll: () => void;
}) {
  return (
    <div className="flex min-h-[420px] flex-col overflow-hidden rounded-lg border bg-card">
      <div className="border-b px-3 py-0.5 text-[11px] font-medium text-muted-foreground">{label}</div>
      <div ref={paneRef} onScroll={onScroll} className="min-h-0 flex-1 overflow-auto bg-white p-5 text-sm text-slate-900 scrollbar-thin">
        <MarkdownDocument markdown={markdown} />
      </div>
    </div>
  );
}

function CompareFrame({ title, controls, actions, children }: { title: ReactNode; controls: ReactNode; actions: ReactNode; children: ReactNode }) {
  return (
    // Fills the screen inside the immersive app shell (p-2), so the documents get almost all of the height.
    <div className="flex h-[calc(100vh-16px)] min-h-[560px] flex-col gap-2">
      <div className="flex flex-wrap items-center justify-between gap-x-3 gap-y-1.5 rounded-lg border bg-card px-3 py-1.5">
        <div className="min-w-0">{title}</div>
        {controls}
        <div className="flex flex-wrap items-center gap-2">{actions}</div>
      </div>
      <div className={cn("grid min-h-0 flex-1 gap-2 md:grid-cols-2")}>{children}</div>
    </div>
  );
}

export function MarkdownDocument({ markdown }: { markdown: string }) {
  return (
    <ReactMarkdown
      remarkPlugins={[remarkGfm]}
      components={{
        table: ({ children }) => <div className="my-4 overflow-x-auto"><table className="w-full border-collapse">{children}</table></div>,
        th: ({ children }) => <th className="border bg-slate-100 px-3 py-2 text-left font-semibold">{children}</th>,
        td: ({ children }) => <td className="border px-3 py-2 align-top">{children}</td>,
        h1: ({ children }) => <h1 className="mb-4 mt-6 text-2xl font-bold">{children}</h1>,
        h2: ({ children }) => <h2 className="mb-3 mt-5 text-xl font-semibold">{children}</h2>,
        h3: ({ children }) => <h3 className="mb-2 mt-4 text-lg font-semibold">{children}</h3>,
        p: ({ children }) => <p className="my-3 leading-7">{children}</p>,
        ul: ({ children }) => <ul className="my-3 ml-6 list-disc space-y-1">{children}</ul>,
        ol: ({ children }) => <ol className="my-3 ml-6 list-decimal space-y-1">{children}</ol>,
        pre: ({ children }) => (
          <pre className="my-4 overflow-x-auto rounded bg-slate-900 p-4 font-mono text-[13px] leading-6 text-slate-100 [&>code]:!rounded-none [&>code]:!bg-transparent [&>code]:!p-0 [&>code]:!text-inherit">
            {children}
          </pre>
        ),
        code: ({ children, className }) => (
          <code className={cn("rounded bg-slate-100 px-1 py-0.5 font-mono text-slate-800", className)}>
            {children}
          </code>
        ),
      }}
    >
      {markdown}
    </ReactMarkdown>
  );
}
