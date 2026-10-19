"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { ArrowLeft, Columns2, Download, FileText, Languages, Loader2, RefreshCw } from "lucide-react";
import { AppShell } from "@/components/app-shell";
import { countPdfPages, MarkdownCompare, PdfCompare } from "@/components/translation-compare";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Protected } from "@/lib/auth";
import { endpoints } from "@/lib/api";
import { cn } from "@/lib/utils";

type TranslationService = {
  name: string;
  models: string[];
  requires_api_key: boolean;
  description: string;
};

type TranslationServicesResponse = {
  services: Record<string, TranslationService>;
  default_service: string;
};

type TranslationResult = {
  mono?: string;
  dual?: string;
  translated?: string;
};

type DocumentKind = "pdf" | "markdown";

/** What the side-by-side view shows; built once per translation so object URLs can be released together. */
type Comparison =
  | { kind: "pdf"; originalUrl: string; translatedUrl: string; pageCount?: number }
  | { kind: "markdown"; original: string; translated: string };

const languages = [
  { value: "en", label: "English" },
  { value: "vi", label: "Vietnamese" },
  { value: "ja", label: "Japanese" },
  { value: "ko", label: "Korean" },
  { value: "zh", label: "Chinese" },
  { value: "fr", label: "French" },
  { value: "de", label: "German" },
];

function languageLabel(value: string) {
  return languages.find((item) => item.value === value)?.label ?? value;
}

function fileKind(file: File | null): DocumentKind | null {
  if (!file) return null;
  const name = file.name.toLowerCase();
  if (name.endsWith(".pdf")) return "pdf";
  if (name.endsWith(".md")) return "markdown";
  return null;
}

function base64ToBytes(base64: string) {
  const bytes = window.atob(base64);
  const numbers = new Array(bytes.length);
  for (let i = 0; i < bytes.length; i += 1) {
    numbers[i] = bytes.charCodeAt(i);
  }
  return new Uint8Array(numbers);
}

function base64ToBlob(base64: string, type: string) {
  return new Blob([base64ToBytes(base64)], { type });
}

function base64ToText(base64: string) {
  return new TextDecoder("utf-8").decode(base64ToBytes(base64));
}

function releaseComparison(comparison: Comparison | null) {
  if (comparison?.kind !== "pdf") return;
  URL.revokeObjectURL(comparison.originalUrl);
  URL.revokeObjectURL(comparison.translatedUrl);
}

export default function TranslatePage() {
  const fileInput = useRef<HTMLInputElement | null>(null);
  const [file, setFile] = useState<File | null>(null);
  const [dragging, setDragging] = useState(false);
  const [services, setServices] = useState<Record<string, TranslationService>>({});
  const [models, setModels] = useState<string[]>([]);
  const [modelsLoading, setModelsLoading] = useState(false);
  const [service, setService] = useState("google");
  const [model, setModel] = useState("");
  const [langIn, setLangIn] = useState("en");
  const [langOut, setLangOut] = useState("vi");
  const [apiKey, setApiKey] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState<TranslationResult | null>(null);
  const [comparison, setComparison] = useState<Comparison | null>(null);
  const [comparing, setComparing] = useState(false);
  // Languages and file name of the finished translation, which the form may since have changed.
  const [translated, setTranslated] = useState<{ fileName: string; langIn: string; langOut: string } | null>(null);
  const selectedService = services[service];
  const documentKind = fileKind(file);
  const isPdf = documentKind !== "markdown";
  const translationThread = service === "ollama" ? 2 : 4;
  const canTranslate = Boolean(file) && !busy && !modelsLoading && (!selectedService?.requires_api_key || apiKey.trim().length > 0);

  const resultItems = useMemo(() => {
    if (!result) return [];
    const keys = comparison?.kind === "markdown" ? (["translated"] as const) : (["mono", "dual"] as const);
    return keys
      .filter((key) => result[key])
      .map((key) => ({
        key,
        label: key === "translated" ? "Translated Markdown" : key === "mono" ? "Translated PDF" : "Dual-language PDF",
        description: key === "dual" ? "Original and translated pages interleaved in one file" : undefined,
        value: result[key] as string,
      }));
  }, [comparison?.kind, result]);

  useEffect(() => {
    async function loadServices() {
      const res = await endpoints.translationServices();
      const data = res.data as TranslationServicesResponse;
      setServices(data.services || {});
      setService(data.default_service || "google");
    }
    loadServices().catch(() => setError("Unable to load translation services."));
  }, []);

  useEffect(() => {
    let cancelled = false;
    async function loadModels() {
      if (!service) return;
      setModelsLoading(true);
      setModels([]);
      setModel("");
      try {
        const res = await endpoints.translationServiceModels(service);
        if (cancelled) return;
        const nextModels = (res.data.models || []) as string[];
        setModels(nextModels);
        setModel(res.data.default || nextModels[0] || "");
      } catch {
        if (!cancelled) {
          setModels([]);
          setModel("");
        }
      } finally {
        if (!cancelled) setModelsLoading(false);
      }
    }
    loadModels();
    return () => {
      cancelled = true;
    };
  }, [service]);

  useEffect(() => () => releaseComparison(comparison), [comparison]);

  function clearResult() {
    setResult(null);
    setComparison(null);
    setComparing(false);
    setTranslated(null);
  }

  function acceptFile(nextFile?: File) {
    setError("");
    clearResult();
    if (!nextFile) return;
    if (!fileKind(nextFile)) {
      setFile(null);
      setError("Only PDF (.pdf) and Markdown (.md) files are supported.");
      return;
    }
    if (nextFile.name.toLowerCase().endsWith(".md") && nextFile.size > 5 * 1024 * 1024) {
      setFile(null);
      setError("Markdown files must not exceed 5 MB.");
      return;
    }
    setFile(nextFile);
  }

  function downloadResult(value: string, suffix: string) {
    const markdown = comparison?.kind === "markdown";
    const url = URL.createObjectURL(base64ToBlob(value, markdown ? "text/markdown;charset=utf-8" : "application/pdf"));
    const link = document.createElement("a");
    link.href = url;
    link.download = `${translated?.fileName.replace(/\.(?:pdf|md)$/i, "") || "translated"}-${suffix}.${markdown ? "md" : "pdf"}`;
    link.click();
    URL.revokeObjectURL(url);
  }

  function resetForm() {
    setFile(null);
    setDragging(false);
    setLangIn("en");
    setLangOut("vi");
    setApiKey("");
    setBusy(false);
    setError("");
    clearResult();
    if (fileInput.current) fileInput.current.value = "";

    const defaultService = services.google ? "google" : Object.keys(services)[0] || "google";
    setService(defaultService);
  }

  async function buildComparison(source: File, data: TranslationResult, pdf: boolean): Promise<Comparison | null> {
    if (!pdf) {
      return data.translated ? { kind: "markdown", original: await source.text(), translated: base64ToText(data.translated) } : null;
    }
    if (!data.mono) return null;
    const translatedBlob = base64ToBlob(data.mono, "application/pdf");
    const pageCount = await countPdfPages(source).catch(() => undefined) ?? await countPdfPages(translatedBlob).catch(() => undefined);
    return {
      kind: "pdf",
      originalUrl: URL.createObjectURL(new Blob([source], { type: "application/pdf" })),
      translatedUrl: URL.createObjectURL(translatedBlob),
      pageCount,
    };
  }

  async function submit() {
    if (!file) return;
    setBusy(true);
    setError("");
    clearResult();

    const form = new FormData();
    form.append("file", file);
    form.append("langIn", langIn);
    form.append("langOut", langOut);
    form.append("service", service);
    if (model.trim()) form.append("model", model.trim());
    form.append("thread", String(translationThread));
    // One translation run produces both PDFs, so both are kept for download and the side-by-side view.
    if (isPdf) form.append("outputFormat", "both");
    form.append("returnType", "base64");
    if (apiKey.trim()) form.append("apiKey", apiKey.trim());

    try {
      const res = isPdf ? await endpoints.translatePdf(form) : await endpoints.translateMarkdown(form);
      const next = await buildComparison(file, res.data, isPdf);
      setResult(res.data);
      setTranslated({ fileName: file.name, langIn, langOut });
      setComparison(next);
      setComparing(Boolean(next));
    } catch (err: any) {
      setError(err?.response?.data?.message || err?.response?.data?.detail || "Document translation failed.");
    } finally {
      setBusy(false);
    }
  }

  const downloadButtons = resultItems.map((item) => (
    <Button key={item.key} variant="outline" className="h-8 px-3 text-xs" onClick={() => downloadResult(item.value, item.key)} title={item.description}>
      <Download className="h-3.5 w-3.5" />
      {item.label}
    </Button>
  ));

  if (comparing && comparison && translated) {
    const title = (
      <>
        <div className="truncate font-semibold" title={translated.fileName}>{translated.fileName}</div>
        <div className="text-xs text-muted-foreground">{languageLabel(translated.langIn)} → {languageLabel(translated.langOut)}</div>
      </>
    );
    const actions = (
      <>
        {downloadButtons}
        <Button variant="outline" className="h-8 px-3 text-xs" onClick={() => setComparing(false)}>
          <ArrowLeft className="h-3.5 w-3.5" />
          Back to settings
        </Button>
      </>
    );
    const originalLabel = `Original · ${languageLabel(translated.langIn)}`;
    const translatedLabel = `Translation · ${languageLabel(translated.langOut)}`;
    return (
      <Protected>
        <AppShell navCollapsedByDefault>
          {comparison.kind === "pdf" ? (
            <PdfCompare
              originalUrl={comparison.originalUrl}
              translatedUrl={comparison.translatedUrl}
              pageCount={comparison.pageCount}
              originalLabel={originalLabel}
              translatedLabel={translatedLabel}
              title={title}
              actions={actions}
            />
          ) : (
            <MarkdownCompare
              original={comparison.original}
              translated={comparison.translated}
              originalLabel={originalLabel}
              translatedLabel={translatedLabel}
              title={title}
              actions={actions}
            />
          )}
        </AppShell>
      </Protected>
    );
  }

  return (
    <Protected>
      <AppShell>
        <div className="mb-5 flex flex-col gap-3 md:flex-row md:items-end md:justify-between">
          <div>
            <h1 className="text-2xl font-semibold">Translate documents</h1>
            <p className="text-sm text-muted-foreground">Translate PDF or Markdown and compare the translation with the original side by side.</p>
          </div>
          <Button onClick={submit} disabled={!canTranslate}>
            {busy ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <Languages className="mr-2 h-4 w-4" />}
            {busy ? "Translating..." : "Translate"}
          </Button>
        </div>

        <div className="grid gap-5 xl:grid-cols-[minmax(0,420px)_minmax(0,1fr)]">
          <Card>
            <CardHeader>
              <CardTitle>Source document</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <button
                type="button"
                className={cn(
                  "flex min-h-52 w-full flex-col items-center justify-center rounded-lg border border-dashed bg-card p-6 text-center hover:bg-muted",
                  dragging && "border-primary bg-muted",
                )}
                onClick={() => fileInput.current?.click()}
                onDragOver={(event) => {
                  event.preventDefault();
                  setDragging(true);
                }}
                onDragLeave={() => setDragging(false)}
                onDrop={(event) => {
                  event.preventDefault();
                  setDragging(false);
                  acceptFile(event.dataTransfer.files[0]);
                }}
              >
                <FileText className="mb-3 h-10 w-10 text-primary" />
                <span className="max-w-full truncate font-medium">{file ? file.name : "Drop PDF or Markdown here, or browse"}</span>
                <span className="mt-1 text-sm text-muted-foreground">
                  {documentKind === "markdown"
                    ? "Headings, lists, links, code blocks, and table structure will be preserved"
                    : "PDF layout, formulas, and tables are preserved where possible"}
                </span>
                <input ref={fileInput} className="hidden" type="file" accept="application/pdf,text/markdown,.pdf,.md" onChange={(event) => acceptFile(event.target.files?.[0])} />
              </button>

              <div className="grid grid-cols-2 gap-3">
                <label className="space-y-1 text-sm">
                  <span className="font-medium">From</span>
                  <select className="h-10 w-full rounded-md border bg-background px-3" value={langIn} onChange={(event) => setLangIn(event.target.value)}>
                    {languages.map((item) => <option key={item.value} value={item.value}>{item.label}</option>)}
                  </select>
                </label>
                <label className="space-y-1 text-sm">
                  <span className="font-medium">To</span>
                  <select className="h-10 w-full rounded-md border bg-background px-3" value={langOut} onChange={(event) => setLangOut(event.target.value)}>
                    {languages.map((item) => <option key={item.value} value={item.value}>{item.label}</option>)}
                  </select>
                </label>
              </div>

              <label className="space-y-1 text-sm">
                <span className="font-medium">Service</span>
                <select className="h-10 w-full rounded-md border bg-background px-3" value={service} onChange={(event) => setService(event.target.value)}>
                  {Object.entries(services).map(([key, item]) => <option key={key} value={key}>{item.name}</option>)}
                </select>
              </label>

              {models.length > 1 && (
                <label className="space-y-1 text-sm">
                  <span className="font-medium">Model</span>
                  <select className="h-10 w-full rounded-md border bg-background px-3" value={model} onChange={(event) => setModel(event.target.value)}>
                    {models.map((item) => <option key={item} value={item}>{item}</option>)}
                  </select>
                </label>
              )}

              {selectedService?.requires_api_key && (
                <Input type="password" placeholder={`${selectedService.name} API key`} value={apiKey} onChange={(event) => setApiKey(event.target.value)} />
              )}

              <div className="rounded-md border bg-muted/30 p-3 text-sm text-muted-foreground">
                {documentKind === "markdown"
                  ? <>Markdown is exported as a UTF-8 <code>.md</code> file. YAML front matter, fenced code, URLs, formulas, and table delimiters are kept unchanged.</>
                  : "You get a translated PDF and a dual-language PDF, and the translation opens side by side with the original."}
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <CardTitle>Result</CardTitle>
              {result && (
                <Button variant="outline" className="h-8 px-3" onClick={resetForm}>
                  <RefreshCw className="mr-2 h-4 w-4" />
                  Reset
                </Button>
              )}
            </CardHeader>
            <CardContent className="space-y-4">
              {error && <div className="rounded-md border border-destructive/30 bg-destructive/10 px-3 py-2 text-sm text-destructive">{error}</div>}

              {!result && !busy && (
                <div className="flex min-h-80 items-center justify-center rounded-lg border bg-muted/30 text-sm text-muted-foreground">
                  Translated files will appear here after processing.
                </div>
              )}

              {busy && (
                <div className="flex min-h-80 items-center justify-center rounded-lg border bg-muted/30 text-sm text-muted-foreground">
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                  {isPdf ? "Processing PDF layout and translation" : "Translating Markdown sections and tables"}
                </div>
              )}

              {result && translated && (
                <div className="space-y-3 rounded-lg border p-4">
                  <div>
                    <div className="font-medium">{translated.fileName}</div>
                    <div className="text-xs text-muted-foreground">{languageLabel(translated.langIn)} → {languageLabel(translated.langOut)}</div>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    {comparison && (
                      <Button className="h-8 px-3 text-xs" onClick={() => setComparing(true)}>
                        <Columns2 className="h-3.5 w-3.5" />
                        Compare side by side
                      </Button>
                    )}
                    {downloadButtons}
                  </div>
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      </AppShell>
    </Protected>
  );
}
