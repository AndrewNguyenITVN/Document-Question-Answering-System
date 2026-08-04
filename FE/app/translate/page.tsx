"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { Download, FileText, Languages, Loader2, RefreshCw, X } from "lucide-react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { AppShell } from "@/components/app-shell";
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

const languages = [
  { value: "en", label: "English" },
  { value: "vi", label: "Vietnamese" },
  { value: "ja", label: "Japanese" },
  { value: "ko", label: "Korean" },
  { value: "zh", label: "Chinese" },
  { value: "fr", label: "French" },
  { value: "de", label: "German" },
];

const outputFormats = [
  {
    value: "mono",
    label: "Translated only",
    description: "Replace source text with translated text in the exported PDF.",
  },
  {
    value: "dual",
    label: "Dual-language only",
    description: "Export a PDF that keeps source and translated text together.",
  },
];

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

function base64ToBlobUrl(base64: string, type: string) {
  return URL.createObjectURL(new Blob([base64ToBytes(base64)], { type }));
}

function base64ToText(base64: string) {
  return new TextDecoder("utf-8").decode(base64ToBytes(base64));
}

export default function TranslatePage() {
  const fileInput = useRef<HTMLInputElement | null>(null);
  const [file, setFile] = useState<File | null>(null);
  const [dragging, setDragging] = useState(false);
  const [services, setServices] = useState<Record<string, TranslationService>>({});
  const [models, setModels] = useState<string[]>([]);
  const [service, setService] = useState("google");
  const [model, setModel] = useState("");
  const [langIn, setLangIn] = useState("en");
  const [langOut, setLangOut] = useState("vi");
  const [thread, setThread] = useState(4);
  const [outputFormat, setOutputFormat] = useState("mono");
  const [skipSubsetFonts, setSkipSubsetFonts] = useState(false);
  const [apiKey, setApiKey] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState<TranslationResult | null>(null);
  const [previewUrl, setPreviewUrl] = useState("");
  const [markdownPreview, setMarkdownPreview] = useState("");

  const selectedService = services[service];
  const documentKind = fileKind(file);
  const isPdf = documentKind === "pdf";
  const canTranslate = Boolean(file) && !busy && (!selectedService?.requires_api_key || apiKey.trim().length > 0);

  const resultItems = useMemo(() => {
    if (!result) return [];
    const keys = documentKind === "markdown" ? (["translated"] as const) : (["mono", "dual"] as const);
    return keys
      .filter((key) => result[key])
      .map((key) => ({
        key,
        label: key === "translated" ? "Translated Markdown" : key === "mono" ? "Translated PDF" : "Dual-language PDF",
        value: result[key] as string,
      }));
  }, [documentKind, result]);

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
    async function loadModels() {
      if (!service) return;
      if (service === "ollama") {
        setThread(1);
      }
      const res = await endpoints.translationServiceModels(service);
      const nextModels = (res.data.models || []) as string[];
      setModels(nextModels);
      setModel(res.data.default || nextModels[0] || "");
    }
    loadModels().catch(() => {
      setModels([]);
      setModel("");
    });
  }, [service]);

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl]);

  function acceptFile(nextFile?: File) {
    setError("");
    setResult(null);
    setMarkdownPreview("");
    if (previewUrl) {
      URL.revokeObjectURL(previewUrl);
      setPreviewUrl("");
    }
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
    if (nextFile.name.toLowerCase().endsWith(".md")) {
      setOutputFormat("mono");
      setSkipSubsetFonts(false);
    }
  }

  function openPreview(value: string) {
    if (documentKind === "markdown") {
      if (previewUrl) {
        URL.revokeObjectURL(previewUrl);
        setPreviewUrl("");
      }
      setMarkdownPreview(base64ToText(value));
      return;
    }
    setMarkdownPreview("");
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setPreviewUrl(base64ToBlobUrl(value, "application/pdf"));
  }

  function downloadResult(value: string, suffix: string) {
    const extension = documentKind === "markdown" ? "md" : "pdf";
    const mimeType = documentKind === "markdown" ? "text/markdown;charset=utf-8" : "application/pdf";
    const url = base64ToBlobUrl(value, mimeType);
    const link = document.createElement("a");
    link.href = url;
    link.download = `${file?.name.replace(/\.(?:pdf|md)$/i, "") || "translated"}-${suffix}.${extension}`;
    link.click();
    URL.revokeObjectURL(url);
  }

  function resetForm() {
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setFile(null);
    setDragging(false);
    setLangIn("en");
    setLangOut("vi");
    setThread(4);
    setOutputFormat("mono");
    setSkipSubsetFonts(false);
    setApiKey("");
    setBusy(false);
    setError("");
    setResult(null);
    setPreviewUrl("");
    setMarkdownPreview("");
    if (fileInput.current) fileInput.current.value = "";

    const defaultService = services.google ? "google" : Object.keys(services)[0] || "google";
    setService(defaultService);
  }

  async function submit() {
    if (!file) return;
    setBusy(true);
    setError("");
    setResult(null);
    if (previewUrl) {
      URL.revokeObjectURL(previewUrl);
      setPreviewUrl("");
    }
    setMarkdownPreview("");

    const form = new FormData();
    form.append("file", file);
    form.append("langIn", langIn);
    form.append("langOut", langOut);
    form.append("service", service);
    form.append("model", model);
    form.append("thread", String(thread));
    if (isPdf) {
      form.append("outputFormat", outputFormat);
      form.append("skipSubsetFonts", String(skipSubsetFonts));
    }
    form.append("returnType", "base64");
    if (apiKey.trim()) form.append("apiKey", apiKey.trim());

    try {
      const res = isPdf ? await endpoints.translatePdf(form) : await endpoints.translateMarkdown(form);
      setResult(res.data);
    } catch (err: any) {
      setError(err?.response?.data?.message || err?.response?.data?.detail || "Document translation failed.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <Protected>
      <AppShell>
        <div className="mb-5 flex flex-col gap-3 md:flex-row md:items-end md:justify-between">
          <div>
            <h1 className="text-2xl font-semibold">Translate documents</h1>
            <p className="text-sm text-muted-foreground">Translate PDF or Markdown while preserving the structure appropriate to each format.</p>
          </div>
          <Button onClick={submit} disabled={!canTranslate}>
            {busy ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <Languages className="mr-2 h-4 w-4" />}
            {busy ? "Translating..." : "Translate"}
          </Button>
        </div>

        <div className="grid gap-5 xl:grid-cols-[minmax(0,420px)_minmax(0,1fr)]">
          <Card>
            <CardHeader>
              <CardTitle>{documentKind === "markdown" ? "Source Markdown" : documentKind === "pdf" ? "Source PDF" : "Source document"}</CardTitle>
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

              <div className={cn("grid gap-3", isPdf && "grid-cols-2")}>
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

              <div className="grid grid-cols-2 gap-3">
                <label className="space-y-1 text-sm">
                  <span className="font-medium">Threads</span>
                  <Input
                    type="number"
                    min={1}
                    max={8}
                    value={thread}
                    disabled={service === "ollama"}
                    onChange={(event) => setThread(Number(event.target.value))}
                  />
                </label>
                {isPdf && (
                  <label className="flex items-end gap-2 pb-2 text-sm">
                    <input className="h-4 w-4" type="checkbox" checked={skipSubsetFonts} onChange={(event) => setSkipSubsetFonts(event.target.checked)} />
                    <span>Skip font subsetting</span>
                  </label>
                )}
              </div>

              {isPdf ? <div className="space-y-2">
                <div className="text-sm font-medium">Output</div>
                {outputFormats.map((item) => (
                  <button
                    key={item.value}
                    type="button"
                    className={cn(
                      "w-full rounded-md border p-3 text-left text-sm transition hover:bg-muted",
                      outputFormat === item.value && "border-primary bg-primary/5 ring-1 ring-primary",
                    )}
                    onClick={() => setOutputFormat(item.value)}
                  >
                    <span className="block font-medium">{item.label}</span>
                    <span className="mt-1 block text-xs leading-5 text-muted-foreground">{item.description}</span>
                  </button>
                ))}
              </div> : documentKind === "markdown" ? (
                <div className="rounded-md border bg-muted/30 p-3 text-sm text-muted-foreground">
                  Markdown is exported as a UTF-8 <code>.md</code> file. YAML front matter, fenced code, URLs, formulas, and table delimiters are kept unchanged.
                </div>
              ) : null}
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

              {resultItems.length > 0 && (
                <div className="grid gap-3 md:grid-cols-2">
                  {resultItems.map((item) => (
                    <div key={item.key} className="rounded-lg border p-4">
                      <div className="font-medium">{item.label}</div>
                      <div className="mt-3 flex gap-2">
                        <Button variant="outline" onClick={() => openPreview(item.value)}>Preview</Button>
                        <Button onClick={() => downloadResult(item.value, item.key)}>
                          <Download className="mr-2 h-4 w-4" />
                          Download
                        </Button>
                      </div>
                    </div>
                  ))}
                </div>
              )}

              {previewUrl && (
                <div className="overflow-hidden rounded-lg border">
                  <div className="flex items-center justify-between border-b px-3 py-2">
                    <span className="text-sm font-medium">Preview</span>
                    <Button variant="ghost" className="h-8 w-8 px-0" onClick={() => {
                      URL.revokeObjectURL(previewUrl);
                      setPreviewUrl("");
                    }}>
                      <X className="h-4 w-4" />
                    </Button>
                  </div>
                  <iframe className="h-[640px] w-full bg-white" src={previewUrl} title="Translated PDF preview" />
                </div>
              )}

              {markdownPreview && (
                <div className="overflow-hidden rounded-lg border">
                  <div className="flex items-center justify-between border-b px-3 py-2">
                    <span className="text-sm font-medium">Markdown preview</span>
                    <Button variant="ghost" className="h-8 w-8 px-0" onClick={() => setMarkdownPreview("")}>
                      <X className="h-4 w-4" />
                    </Button>
                  </div>
                  <div className="max-h-[640px] overflow-auto bg-white p-5 text-sm text-slate-900">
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
                      {markdownPreview}
                    </ReactMarkdown>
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
