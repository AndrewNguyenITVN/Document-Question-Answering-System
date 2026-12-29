"use client";

import { forwardRef, useCallback, useEffect, useImperativeHandle, useLayoutEffect, useMemo, useRef, useState } from "react";
import { Loader2 } from "lucide-react";
import type { PDFDocumentProxy, RenderTask } from "pdfjs-dist";
import { locatePassage } from "@/lib/pdf-passage";

type PdfJs = typeof import("pdfjs-dist");

let pdfjsPromise: Promise<PdfJs> | null = null;

/** pdf.js is loaded on demand in the browser only; it cannot run during server rendering. */
function loadPdfJs(): Promise<PdfJs> {
  pdfjsPromise ??= import("pdfjs-dist").then((pdfjs) => {
    pdfjs.GlobalWorkerOptions.workerSrc = new URL("pdfjs-dist/build/pdf.worker.min.mjs", import.meta.url).toString();
    return pdfjs;
  });
  return pdfjsPromise;
}

/** A scroll position expressed as a page and how far down that page the top of the view is (0–1). */
export type PdfPosition = { page: number; fraction: number };

export type PdfScrollViewHandle = {
  position: () => PdfPosition | null;
  /** Scrolls programmatically; the resulting scroll event is reported with byUser = false. */
  scrollTo: (position: PdfPosition) => void;
};

/** Text to mark on a page (1-based), such as the passage a cited answer was given. */
export type PdfHighlight = { page: number; text: string };

type Size = { width: number; height: number };
type TextLayerInstance = InstanceType<PdfJs["TextLayer"]>;
type RenderedPage = { scale: number; task: RenderTask | null; cancelled: boolean; textLayer?: TextLayerInstance };

const PAGE_GAP = 12;
const SIDE_PADDING = 12;

/**
 * Continuous-scroll PDF view rendered with pdf.js: pages fit the column width (times zoom), are drawn only near the
 * viewport, and carry a text layer so text can be selected and found with the browser's search.
 */
export const PdfScrollView = forwardRef<PdfScrollViewHandle, {
  url: string;
  zoom: number;
  label: string;
  /** Page (1-based) to bring into view; when it carries a highlight, the view scrolls to the highlighted text. */
  targetPage?: number;
  highlights?: PdfHighlight[];
  /** Reports how many text items were highlighted on a page once it is drawn (0 when the text was not found). */
  onHighlight?: (page: number, matchedItems: number) => void;
  onLoad?: (pageCount: number) => void;
  onScroll?: (byUser: boolean) => void;
  onPageChange?: (page: number) => void;
}>(function PdfScrollView({ url, zoom, label, targetPage, highlights, onHighlight, onLoad, onScroll, onPageChange }, ref) {
  const container = useRef<HTMLDivElement>(null);
  const pageRefs = useRef<(HTMLDivElement | null)[]>([]);
  const rendered = useRef(new Map<number, RenderedPage>());
  const programmatic = useRef(false);
  const lastPosition = useRef<PdfPosition | null>(null);
  const reportedPage = useRef(0);
  const frame = useRef(0);
  const pendingHighlightScroll = useRef<number | null>(null);
  // Read through refs so new highlight props do not redraw pages, only re-mark their text.
  const highlightsRef = useRef(highlights);
  const onHighlightRef = useRef(onHighlight);
  highlightsRef.current = highlights;
  onHighlightRef.current = onHighlight;
  const [pdf, setPdf] = useState<{ doc: PDFDocumentProxy; pdfjs: PdfJs } | null>(null);
  const [sizes, setSizes] = useState<Size[]>([]);
  const [width, setWidth] = useState(0);
  const [error, setError] = useState(false);

  useEffect(() => {
    let cancelled = false;
    let destroy: (() => void) | undefined;
    setPdf(null);
    setSizes([]);
    setError(false);
    loadPdfJs().then(async (pdfjs) => {
      const task = pdfjs.getDocument({ url, isEvalSupported: false });
      destroy = () => void task.destroy();
      const doc = await task.promise;
      const pageSizes: Size[] = [];
      for (let number = 1; number <= doc.numPages; number++) {
        const viewport = (await doc.getPage(number)).getViewport({ scale: 1 });
        pageSizes.push({ width: viewport.width, height: viewport.height });
      }
      if (cancelled) return;
      setSizes(pageSizes);
      setPdf({ doc, pdfjs });
      onLoad?.(doc.numPages);
    }).catch(() => {
      if (!cancelled) setError(true);
    });
    return () => {
      cancelled = true;
      rendered.current.forEach((page) => page.task?.cancel());
      rendered.current.clear();
      destroy?.();
    };
    // onLoad is a notification only, so a new callback identity must not reload the document.
  }, [url]);

  useEffect(() => {
    const element = container.current;
    if (!element) return;
    const observer = new ResizeObserver(() => setWidth(element.clientWidth));
    observer.observe(element);
    setWidth(element.clientWidth);
    return () => observer.disconnect();
  }, []);

  const layout = useMemo(() => {
    const available = Math.max(200, width - 2 * SIDE_PADDING);
    let top = PAGE_GAP;
    return sizes.map((size) => {
      const scale = (available / size.width) * zoom;
      const page = { top, scale, width: size.width * scale, height: size.height * scale };
      top += page.height + PAGE_GAP;
      return page;
    });
  }, [sizes, width, zoom]);

  const positionAt = useCallback((offset: number): PdfPosition | null => {
    if (!layout.length) return null;
    let index = layout.findIndex((page) => offset < page.top + page.height + PAGE_GAP);
    if (index < 0) index = layout.length - 1;
    const page = layout[index];
    return { page: index, fraction: Math.min(1, Math.max(0, (offset - page.top) / page.height)) };
  }, [layout]);

  const applyPosition = useCallback((position: PdfPosition) => {
    const element = container.current;
    const page = layout[Math.min(position.page, layout.length - 1)];
    if (!element || !page) return;
    const target = Math.round(page.top + position.fraction * page.height);
    if (Math.abs(element.scrollTop - target) < 1) return;
    programmatic.current = true;
    element.scrollTop = target;
  }, [layout]);

  useImperativeHandle(ref, () => ({
    position: () => (container.current ? positionAt(container.current.scrollTop) : null),
    scrollTo: (position) => {
      lastPosition.current = position;
      applyPosition(position);
    },
  }), [applyPosition, positionAt]);

  const applyHighlight = useCallback((index: number) => {
    const layer = rendered.current.get(index)?.textLayer;
    if (!layer) return;
    layer.textDivs.forEach((div) => div.classList.remove("pdf-highlight"));
    const passages = (highlightsRef.current ?? []).filter((highlight) => highlight.page === index + 1);
    if (!passages.length) return;
    const matched = new Set<number>();
    passages.forEach((highlight) => locatePassage(layer.textContentItemsStr, highlight.text).forEach((item) => matched.add(item)));
    matched.forEach((item) => layer.textDivs[item]?.classList.add("pdf-highlight"));
    onHighlightRef.current?.(index + 1, matched.size);
    const element = container.current;
    if (pendingHighlightScroll.current !== index + 1 || !element) return;
    pendingHighlightScroll.current = null;
    const first = layer.textDivs[Math.min(...matched)];
    if (!first) return;
    programmatic.current = true;
    element.scrollTop += first.getBoundingClientRect().top - element.getBoundingClientRect().top - 72;
  }, []);

  const renderPage = useCallback(async (index: number) => {
    if (!pdf) return;
    const target = layout[index];
    const pageDiv = pageRefs.current[index];
    const existing = rendered.current.get(index);
    if (!target || !pageDiv || (existing && existing.scale === target.scale)) return;
    existing?.task?.cancel();
    const entry: RenderedPage = { scale: target.scale, task: null, cancelled: false };
    rendered.current.set(index, entry);
    try {
      const page = await pdf.doc.getPage(index + 1);
      if (entry.cancelled) return;
      const viewport = page.getViewport({ scale: target.scale });
      const ratio = window.devicePixelRatio || 1;
      const canvas = document.createElement("canvas");
      canvas.width = Math.floor(viewport.width * ratio);
      canvas.height = Math.floor(viewport.height * ratio);
      canvas.className = "absolute inset-0 h-full w-full";
      entry.task = page.render({
        canvasContext: canvas.getContext("2d")!,
        viewport,
        transform: ratio !== 1 ? [ratio, 0, 0, ratio, 0, 0] : undefined,
      });
      await entry.task.promise;
      if (entry.cancelled) return;
      const textDiv = document.createElement("div");
      textDiv.className = "textLayer";
      const textLayer = new pdf.pdfjs.TextLayer({ textContentSource: page.streamTextContent(), container: textDiv, viewport });
      await textLayer.render();
      if (entry.cancelled) return;
      pageDiv.style.setProperty("--scale-factor", String(target.scale));
      pageDiv.querySelectorAll("canvas, .textLayer").forEach((node) => node.remove());
      pageDiv.append(canvas, textDiv);
      entry.textLayer = textLayer;
      applyHighlight(index);
    } catch {
      // Cancelled renders (zoom change, page scrolled away) reject; the page is drawn again when needed.
      if (rendered.current.get(index) === entry) rendered.current.delete(index);
    }
  }, [applyHighlight, layout, pdf]);

  const releasePage = useCallback((index: number) => {
    const entry = rendered.current.get(index);
    if (!entry) return;
    entry.cancelled = true;
    entry.task?.cancel();
    rendered.current.delete(index);
    pageRefs.current[index]?.querySelectorAll("canvas, .textLayer").forEach((node) => node.remove());
  }, []);

  /** Draws pages within a screen of the viewport and frees pages that are far away. */
  const updatePages = useCallback(() => {
    const element = container.current;
    if (!element || !layout.length) return;
    const top = element.scrollTop;
    const height = element.clientHeight;
    layout.forEach((page, index) => {
      const bottom = page.top + page.height;
      if (bottom >= top - height && page.top <= top + 2 * height) void renderPage(index);
      else if (bottom < top - 3 * height || page.top > top + 4 * height) releasePage(index);
    });
    const current = positionAt(top + height / 3);
    if (current && current.page + 1 !== reportedPage.current) {
      reportedPage.current = current.page + 1;
      onPageChange?.(current.page + 1);
    }
  }, [layout, onPageChange, positionAt, releasePage, renderPage]);

  const ready = layout.length > 0;
  useEffect(() => {
    if (!targetPage || !ready) return;
    pendingHighlightScroll.current = highlightsRef.current?.some((highlight) => highlight.page === targetPage) ? targetPage : null;
    lastPosition.current = { page: targetPage - 1, fraction: 0 };
    applyPosition(lastPosition.current);
    // The page may already be drawn; otherwise its highlight is applied when it renders.
    applyHighlight(targetPage - 1);
    // Only a new target (or the document becoming ready) moves the view; later layout changes keep the reader's place.
  }, [targetPage, ready]);

  useEffect(() => {
    rendered.current.forEach((_entry, index) => applyHighlight(index));
  }, [applyHighlight, highlights]);

  // Keep the reading position when the layout changes (zoom, resize) and redraw at the new scale.
  useLayoutEffect(() => {
    if (lastPosition.current) applyPosition(lastPosition.current);
    updatePages();
  }, [applyPosition, updatePages]);

  function handleScroll() {
    const element = container.current;
    if (!element) return;
    const byUser = !programmatic.current;
    programmatic.current = false;
    lastPosition.current = positionAt(element.scrollTop);
    onScroll?.(byUser);
    cancelAnimationFrame(frame.current);
    frame.current = requestAnimationFrame(updatePages);
  }

  const totalHeight = layout.length ? layout[layout.length - 1].top + layout[layout.length - 1].height + PAGE_GAP : 0;

  return (
    <div ref={container} onScroll={handleScroll} className="relative min-h-0 flex-1 overflow-auto bg-muted/60 scrollbar-thin" aria-label={label}>
      {error && <div className="p-6 text-center text-sm text-muted-foreground">Could not display this PDF.</div>}
      {!error && !pdf && (
        <div className="flex h-full items-center justify-center gap-2 text-sm text-muted-foreground">
          <Loader2 className="h-4 w-4 animate-spin" />
          Loading PDF...
        </div>
      )}
      {pdf && (
        <div className="relative" style={{ height: totalHeight, minWidth: Math.max(...layout.map((page) => page.width)) + 2 * SIDE_PADDING }}>
          {layout.map((page, index) => (
            <div
              key={index}
              ref={(element) => {
                pageRefs.current[index] = element;
              }}
              className="absolute overflow-hidden bg-white shadow-sm ring-1 ring-black/5"
              style={{ top: page.top, left: `max(${SIDE_PADDING}px, calc(50% - ${page.width / 2}px))`, width: page.width, height: page.height }}
              data-page={index + 1}
            >
              <span className="absolute inset-0 flex items-center justify-center text-xs text-muted-foreground/60">{index + 1}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
});
