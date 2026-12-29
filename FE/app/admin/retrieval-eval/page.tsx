"use client";

import { useCallback, useEffect, useMemo, useState, type ReactNode } from "react";
import { AxiosError } from "axios";
import { Download, Loader2, Play, RefreshCw, Square, UploadCloud } from "lucide-react";
import { AppShell } from "@/components/app-shell";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Table, TBody, TD, TH, THead, TR } from "@/components/ui/table";
import { Protected } from "@/lib/auth";
import { endpoints } from "@/lib/api";
import { formatDate } from "@/lib/utils";
import type { BenchmarkRun, BenchmarkRunConfig, BenchmarkSuite, MMLongBenchStatus } from "@/types/api";

const initialConfig: BenchmarkRunConfig = {
  retrievalMode: "dense_rerank",
  contextMode: "retrieved",
  contextStrategy: "page",
  topK: 15,
  finalTopK: 8,
  corpusMode: "single_document",
  evidenceSource: "text",
  maxQuestions: 50,
  samplingMode: "random",
  sampleSeed: 42,
  generateAnswers: true,
  adaptiveRouting: false,
  questionScope: "all",
  fixedCohort: false,
  rgbTrack: "all",
  passageCount: 5,
  noiseRate: 0.8,
  correctRate: 0,
};

const suiteNames: Record<BenchmarkSuite, string> = {
  qasper: "QASPER",
  "qasper-v2": "QASPER v2 paragraph/section",
  scifact: "BEIR SciFact",
  rgb: "RGB English",
  mmlongbench: "MMLongBench-Doc",
};

function configForSuite(value: BenchmarkSuite): BenchmarkRunConfig {
  if (value === "qasper-v2") return { ...initialConfig, retrievalMode: "hybrid_rrf", topK: 20, finalTopK: 10, evidenceSource: "text", questionScope: "cross_page", maxQuestions: 100, samplingMode: "random", sampleSeed: 42, generateAnswers: false, adaptiveRouting: false, fixedCohort: true };
  if (value === "scifact") return { ...initialConfig, retrievalMode: "hybrid_rrf", topK: 100, finalTopK: 10, corpusMode: "open_corpus", evidenceSource: "all", maxQuestions: 0, samplingMode: "ordered", generateAnswers: false };
  if (value === "rgb") return { ...initialConfig, retrievalMode: "controlled_context", evidenceSource: "all", maxQuestions: 40, samplingMode: "random", generateAnswers: true };
  if (value === "mmlongbench") return { ...initialConfig, evidenceSource: "text", maxQuestions: 0 };
  return { ...initialConfig, retrievalMode: "hybrid_rrf", evidenceSource: "text", maxQuestions: 100, samplingMode: "random", sampleSeed: 42, generateAnswers: false, adaptiveRouting: true };
}

export default function RagBenchmarkPage() {
  const [suite, setSuite] = useState<BenchmarkSuite>("qasper");
  const [status, setStatus] = useState<MMLongBenchStatus>();
  const [selectedRun, setSelectedRun] = useState<BenchmarkRun>();
  const [config, setConfig] = useState(initialConfig);
  const [maxDocuments, setMaxDocuments] = useState(0);
  const [forceIndex, setForceIndex] = useState(false);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  const refresh = useCallback(async () => {
    try {
      const response = await endpoints.benchmarkStatus(suite);
      setStatus(response.data);
      setError("");
      if (!selectedRun && response.data.runs[0]?.id) {
        const detail = await endpoints.benchmarkRunDetail(suite, response.data.runs[0].id);
        setSelectedRun(detail.data);
      }
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [selectedRun, suite]);

  useEffect(() => { void refresh(); }, [refresh]);
  useEffect(() => {
    if (status?.activeJob?.status !== "running") return;
    const timer = window.setInterval(() => void refresh(), 2000);
    return () => window.clearInterval(timer);
  }, [status?.activeJob?.status, refresh]);

  const busy = status?.activeJob?.status === "running";
  const progress = status?.activeJob?.total
    ? Math.round((status.activeJob.completed / status.activeJob.total) * 100)
    : 0;

  async function action(work: () => Promise<unknown>) {
    setError("");
    try {
      await work();
      await refresh();
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  async function openRun(id: string) {
    await action(async () => {
      const response = await endpoints.benchmarkRunDetail(suite, id);
      setSelectedRun(response.data);
    });
  }

  async function exportRun(format: "json" | "csv") {
    if (!selectedRun) return;
    await action(async () => {
      const response = await endpoints.benchmarkExport(suite, selectedRun.id, format);
      const url = URL.createObjectURL(response.data);
      const link = document.createElement("a");
      link.href = url;
      link.download = `${suite}-${selectedRun.id}.${format}`;
      link.click();
      URL.revokeObjectURL(url);
    });
  }

  return (
    <Protected adminOnly>
      <AppShell adminOnly>
        <div className="space-y-5">
          <div>
            <h1 className="text-2xl font-semibold">RAG benchmark: {status?.benchmark ?? suiteNames[suite]}</h1>
            <p className="mt-1 text-sm text-muted-foreground">
              Evaluate the complete PDF → chunk → BGE-M3 → Qdrant → BGE reranker → Ollama pipeline, including retrieval, answers, and citations.
            </p>
          </div>

          <Card>
            <CardContent className="flex flex-wrap items-center gap-3 pt-5">
              <span className="text-sm font-medium">Benchmark suite</span>
              <Button variant={suite === "qasper" ? "default" : "outline"} onClick={() => {
                setSuite("qasper"); setStatus(undefined); setSelectedRun(undefined); setLoading(true);
                setConfig(configForSuite("qasper"));
              }} disabled={busy}>QASPER (primary)</Button>
              <Button variant={suite === "qasper-v2" ? "default" : "outline"} onClick={() => {
                setSuite("qasper-v2"); setStatus(undefined); setSelectedRun(undefined); setLoading(true);
                setConfig(configForSuite("qasper-v2"));
              }} disabled={busy}>QASPER v2 (cross-page)</Button>
              <Button variant={suite === "scifact" ? "default" : "outline"} onClick={() => {
                setSuite("scifact"); setStatus(undefined); setSelectedRun(undefined); setLoading(true);
                setConfig(configForSuite("scifact"));
              }} disabled={busy}>BEIR SciFact (retrieval)</Button>
              <Button variant={suite === "rgb" ? "default" : "outline"} onClick={() => {
                setSuite("rgb"); setStatus(undefined); setSelectedRun(undefined); setLoading(true);
                setConfig(configForSuite("rgb"));
              }} disabled={busy}>RGB English (robustness)</Button>
              <Button variant={suite === "mmlongbench" ? "default" : "outline"} onClick={() => {
                setSuite("mmlongbench"); setStatus(undefined); setSelectedRun(undefined); setLoading(true);
                setConfig(configForSuite("mmlongbench"));
              }} disabled={busy}>MMLongBench stress test</Button>
            </CardContent>
          </Card>

          <div className="rounded-lg border border-amber-300 bg-amber-50 p-4 text-sm text-amber-950">
            {suite === "qasper" && <><b>Primary public benchmark:</b> Text-only QASPER measures end-to-end QA over long scientific papers. Answer-F1 is the primary score; evidence and citations are reported separately.</>}
            {suite === "qasper-v2" && <><b>Text structure v2 experiment:</b> Paragraph/section chunks, heading hierarchy, parent-child retrieval, and context deduplication. The baseline QASPER index is not overwritten.</>}
            {suite === "scifact" && <><b>Standardized retriever:</b> SciFact queries the full scientific corpus using BGE-M3 dense retrieval or BM25 + BGE-M3 + RRF. Ollama is not used; the report includes nDCG@10, MAP@10, Recall@10/100, Precision@10, and MRR@10.</>}
            {suite === "rgb" && <><b>Text-only robustness:</b> RGB sends controlled correct and incorrect passages directly to Ollama to measure noise, rejection, integration, and counterfactual performance. Qdrant is excluded because retrieval would alter the official noise ratio.</>}
            {suite === "mmlongbench" && <><b>Secondary stress test:</b> Uses the Text/Layout preset for the text-only scope; charts and figures are excluded from the primary conclusion score.</>}
          </div>

          {error && <div className="rounded-md border border-destructive/40 bg-destructive/10 p-3 text-sm text-destructive">{error}</div>}

          <Card>
            <CardHeader className="flex-row items-center justify-between">
              <CardTitle>1. Dedicated dataset and index</CardTitle>
              <Button variant="outline" onClick={() => void refresh()} disabled={loading}><RefreshCw className="h-4 w-4" />Refresh</Button>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-7">
                <Stat label="Dataset" value={status?.dataset.ready ? "Ready" : ((status?.dataset.documents ?? 0) > 0 ? "Incomplete" : "Not downloaded")} />
                <Stat label={suite === "scifact" ? "Corpus documents" : suite === "rgb" ? "Source samples" : "PDF"} value={`${status?.dataset.documents ?? 0}/${status?.dataset.expectedDocuments ?? status?.dataset.documents ?? 0}`} />
                <Stat label="Questions" value={status?.dataset.questions ?? 0} />
                <Stat label={status?.indexRequired === false ? "Vector index" : suite === "scifact" ? "Indexed abstracts" : "Indexed PDF"} value={status?.indexRequired === false ? "Not required" : `${status?.index.indexedDocuments ?? 0}/${status?.dataset.documents ?? 0}`} />
                <Stat label="Index failed" value={status?.index.failedDocuments ?? 0} />
                <Stat label="Normal RAG reranker" value={status?.runtime.ragRerankerEnabled ? "Enabled" : "Disabled"} />
                <Stat label="Generator" value={status?.runtime.llmModel ? `${status.runtime.llmProvider ?? "ollama"}: ${status.runtime.llmModel}` : "Not used"} />
              </div>
              {status?.dataset.message && <p className="text-sm text-amber-700">{status.dataset.message}</p>}
              {suite === "qasper-v2" && status?.structureAudit && <p className="text-sm text-blue-700"><b>Structure audit:</b> section coverage {((status.structureAudit.sectionCoverage ?? 0) * 100).toFixed(1)}% · {status.structureAudit.parents ?? 0} paragraph parents · heading {status.structureAudit.headingContinuity ?? "unknown"}.</p>}
              <div className="flex flex-wrap items-end gap-3">
                <Button onClick={() => void action(() => endpoints.benchmarkDownload(suite, false))} disabled={busy}>
                  <Download className="h-4 w-4" /> Download official dataset
                </Button>
                {status?.indexRequired !== false && <label className="w-44 text-sm">{suite === "scifact" ? "Document limit" : "PDF limit"} (0 = all)
                  <Input type="number" min={0} value={maxDocuments} onChange={(e) => setMaxDocuments(Number(e.target.value))} />
                </label>}
                {status?.indexRequired !== false && <label className="flex h-10 items-center gap-2 text-sm">
                  <input type="checkbox" checked={forceIndex} onChange={(e) => setForceIndex(e.target.checked)} /> Re-index
                </label>}
                {status?.indexRequired !== false && <Button variant="secondary" onClick={() => void action(() => endpoints.benchmarkIndex(suite, { maxDocuments, force: forceIndex, ...(suite === "qasper-v2" ? { questionScope: config.questionScope, maxQuestions: config.maxQuestions, samplingMode: config.samplingMode, sampleSeed: config.sampleSeed } : {}) }))} disabled={busy || !status?.dataset.ready}>
                  <UploadCloud className="h-4 w-4" /> {suite === "scifact" ? "Index SciFact corpus" : "Index benchmark PDFs"}
                </Button>}
              </div>
              {status?.datasetDirectory && <p className="break-all text-xs text-muted-foreground">Storage: {status.datasetDirectory}{status.dataset.revision ? ` · revision ${status.dataset.revision}` : ""}</p>}
            </CardContent>
          </Card>

          {status?.activeJob && (
            <Card>
              <CardContent className="space-y-3 pt-5">
                <div className="flex items-center justify-between gap-4 text-sm">
                  <span className="flex items-center gap-2">{busy && <Loader2 className="h-4 w-4 animate-spin" />} {status.activeJob.kind}: {status.activeJob.message}</span>
                  <span>{status.activeJob.questionTotal ? `${status.activeJob.questionCompleted ?? 0}/${status.activeJob.questionTotal} QA · ` : ""}{progress}%</span>
                </div>
                <div className="h-2 overflow-hidden rounded bg-muted"><div className="h-full bg-primary transition-all" style={{ width: `${progress}%` }} /></div>
                {busy && <Button variant="destructive" onClick={() => void action(() => endpoints.benchmarkCancel(suite))}><Square className="h-4 w-4" />Cancel safely</Button>}
              </CardContent>
            </Card>
          )}

          <Card>
            <CardHeader><CardTitle>2. Configure and run benchmark</CardTitle></CardHeader>
            <CardContent className="space-y-4">
              {suite === "rgb" ? <div className="grid gap-4 md:grid-cols-3 lg:grid-cols-6">
                <Select label="RGB track" value={config.rgbTrack ?? "all"} onChange={(value) => setConfig({ ...config, rgbTrack: value as BenchmarkRunConfig["rgbTrack"] })} options={[["all", "All four tracks"], ["noise", "Noise robustness"], ["rejection", "Negative rejection"], ["integration", "Information integration"], ["counterfactual", "Counterfactual"]]} />
                <NumberField label="Passages/sample" value={config.passageCount ?? 5} onChange={(passageCount) => setConfig({ ...config, passageCount })} />
                <DecimalField label="Noise rate (0–1)" value={config.noiseRate ?? 0.8} onChange={(noiseRate) => setConfig({ ...config, noiseRate })} />
                <NumberField label="Max samples (0 = all)" value={config.maxQuestions} min={0} onChange={(maxQuestions) => setConfig({ ...config, maxQuestions })} />
                <Select label="Sampling" value={config.samplingMode} onChange={(value) => setConfig({ ...config, samplingMode: value as BenchmarkRunConfig["samplingMode"] })} options={[["random", "Balanced random"], ["ordered", "Balanced ordered"]]} />
                <NumberField label="Sample seed" value={config.sampleSeed} min={0} onChange={(sampleSeed) => setConfig({ ...config, sampleSeed })} />
              </div> : <div className="grid gap-4 md:grid-cols-3 lg:grid-cols-8">
                {suite === "scifact" ? <Select label="Retrieval" value={config.retrievalMode} onChange={(value) => setConfig({ ...config, retrievalMode: value as BenchmarkRunConfig["retrievalMode"] })} options={[["hybrid_rrf", "BM25 + BGE-M3 + RRF"], ["dense", "BGE-M3 dense only"]]} /> : <Select label="Retrieval" value={config.retrievalMode} onChange={(value) => setConfig({ ...config, retrievalMode: value as BenchmarkRunConfig["retrievalMode"] })} options={[["hybrid_rrf", "BM25 + BGE-M3 + RRF"], ["dense", "Dense only"], ["dense_rerank", "Dense + reranker (slow on CPU)"]]} />}
                {(suite === "qasper" || suite === "qasper-v2") && <Select label="Answer context" value={config.contextMode} onChange={(value) => setConfig({ ...config, contextMode: value as BenchmarkRunConfig["contextMode"] })} options={[["retrieved", "Retrieved chunks"], ["gold_evidence", "Gold evidence oracle"]]} />}
                <NumberField label={suite === "scifact" ? "Candidate depth (≥100)" : "Dense top K"} value={config.topK} onChange={(topK) => setConfig({ ...config, topK })} />
                {suite !== "scifact" && <NumberField label="Final top K" value={config.finalTopK} onChange={(finalTopK) => setConfig({ ...config, finalTopK })} />}
                {suite !== "scifact" && <Select label="Search scope" value={config.corpusMode} onChange={(value) => setConfig({ ...config, corpusMode: value as BenchmarkRunConfig["corpusMode"] })} options={[["single_document", "Gold document"], ["open_corpus", "All indexed PDFs"]]} />}
                {suite !== "scifact" && <Select label="Evidence subset" value={config.evidenceSource} onChange={(value) => setConfig({ ...config, evidenceSource: value as BenchmarkRunConfig["evidenceSource"] })} options={[["all", "All"], ["text", "Text/layout"], ["table", "Table"], ["visual", "Chart/figure"], ["answerable", "Answerable"], ["unanswerable", "Unanswerable"]]} />}
                <NumberField label={suite === "scifact" ? "Max queries (0 = all 300)" : "Max QA (0 = all)"} value={config.maxQuestions} min={0} onChange={(maxQuestions) => setConfig({ ...config, maxQuestions })} />
                <Select label="Sampling" value={config.samplingMode} onChange={(value) => setConfig({ ...config, samplingMode: value as BenchmarkRunConfig["samplingMode"] })} options={[["random", "Random (reproducible)"], ["ordered", "Dataset order"]]} />
                <NumberField label="Sample seed" value={config.sampleSeed} min={0} onChange={(sampleSeed) => setConfig({ ...config, sampleSeed })} />
                {(suite === "qasper" || suite === "qasper-v2") && <Select label="Question scope" value={config.questionScope ?? "all"} onChange={(value) => setConfig({ ...config, questionScope: value as BenchmarkRunConfig["questionScope"] })} options={[["all", "All"], ["cross_page", "Reliable cross-page"], ["single_page", "Single-page"]]} />}
              </div>}
              {suite !== "scifact" && suite !== "rgb" && <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={config.generateAnswers} onChange={(e) => setConfig({ ...config, generateAnswers: e.target.checked })} /> Generate answers and score {suite === "qasper" || suite === "qasper-v2" ? "QASPER token-F1" : "MMLongBench official-style ANLS/accuracy"} (disable for a faster retrieval-only test)</label>}
              {(suite === "qasper" || suite === "qasper-v2") && config.generateAnswers && <p className="text-xs text-blue-700"><b>Adaptive answer output:</b> Boolean/number/short answers use 64 tokens · abstractive answers use 192 · lists use 384. Lists must include every requested item; thinking remains OFF.</p>}
              {suite === "qasper" && <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={Boolean(config.adaptiveRouting)} onChange={(e) => setConfig({ ...config, adaptiveRouting: e.target.checked })} /> Adaptive query router (Simple/Moderate/Complex, CPU-only)</label>}
              {suite === "scifact" && <p className="text-xs text-blue-700">SciFact always runs against the open corpus without calling Ollama. Hybrid mode combines BM25 and BGE-M3 using RRF(k=60); candidate depth remains at least 100 so Recall@100 is meaningful.</p>}
              {suite === "rgb" && <p className="text-xs text-blue-700">RGB always calls Ollama with the official controlled passages; embeddings, Qdrant, and the reranker are excluded from this measurement.</p>}
              {!status?.runtime.ragRerankerEnabled && config.retrievalMode === "dense_rerank" && <p className="text-xs text-amber-700">RERANKER_ENABLED=false only disables reranking in the standard chatbot. Dense + reranker benchmark mode still explicitly runs the BGE reranker for a comparable ablation.</p>}
              {(suite === "qasper" || suite === "qasper-v2") && config.contextMode === "gold_evidence" && <p className="text-xs text-blue-700"><b>Gold-evidence oracle:</b> The generator receives human-annotated QASPER evidence, but not the gold answer. This is a diagnostic upper bound for answer generation, not an end-to-end RAG score.</p>}
              <div className="flex flex-wrap gap-3">
                <Button onClick={() => void action(() => endpoints.benchmarkRun(suite, config))} disabled={busy || !status?.dataset.ready || (status?.indexRequired !== false && !status?.index.indexedDocuments)}><Play className="h-4 w-4" />Run benchmark</Button>
              <p className="self-center text-xs text-muted-foreground">Recommended: run 50 QA samples with Random/seed 42 first, then set max QA to 0 for the full dataset.</p>
              </div>
              <div className="flex flex-wrap gap-2">
                {suite === "qasper" ? <Button variant="outline" onClick={() => setConfig(configForSuite("qasper"))}>Preset: QASPER retrieval 100 random (seed 42)</Button> : suite === "qasper-v2" ? <Button variant="outline" onClick={() => setConfig(configForSuite("qasper-v2"))}>Preset: Cross-page v2 parent top-10</Button> : suite === "scifact" ? <><Button variant="outline" onClick={() => setConfig(configForSuite("scifact"))}>Preset: Hybrid full test (300 queries)</Button><Button variant="outline" onClick={() => setConfig({ ...configForSuite("scifact"), retrievalMode: "dense" })}>Ablation: Dense full test</Button></> : suite === "rgb" ? <Button variant="outline" onClick={() => setConfig({ ...configForSuite("rgb"), maxQuestions: 0, samplingMode: "ordered" })}>Preset: RGB four tracks (800 evaluations)</Button> : <>
                  <Button variant="outline" onClick={() => setConfig({ ...initialConfig, evidenceSource: "text", maxQuestions: 0 })}>Preset: Text/Layout (182 QA)</Button>
                  <Button variant="outline" onClick={() => setConfig({ ...initialConfig, evidenceSource: "all", maxQuestions: 0 })}>Preset: Full stress (1.091 QA)</Button>
                </>}
              </div>
              <p className="text-xs text-emerald-700"><b>Thinking during evaluation: OFF.</b> The model only generates concise answers; citations are built separately from evidence metadata and are excluded from F1 scoring. The standard chatbot thinking option does not affect benchmarks.</p>
            </CardContent>
          </Card>

          <Card>
            <CardHeader><CardTitle>How to interpret the metrics</CardTitle></CardHeader>
            <CardContent className="grid gap-3 text-sm md:grid-cols-2 xl:grid-cols-3">
              {suite === "scifact" ? <>
                <MetricHelp name="nDCG@10">Ranks relevant documents within the top 10 with position-based discounting. This is the standard primary BEIR score.</MetricHelp>
                <MetricHelp name="Recall@100">The proportion of all relevant documents found in the top 100, indicating the upper bound for downstream reranking and generation.</MetricHelp>
                <MetricHelp name="MAP@10 / MRR@10">MAP rewards multiple relevant documents near the top; MRR measures the rank of the first relevant document.</MetricHelp>
              </> : suite === "rgb" ? <>
                <MetricHelp name="Noise robustness">Answers correctly when passages contain both relevant evidence and distracting context.</MetricHelp>
                <MetricHelp name="Negative rejection">Correctly declines to answer when none of the passages contains the answer.</MetricHelp>
                <MetricHelp name="Integration / Counterfactual">Combines multiple pieces of evidence and detects context containing false claims.</MetricHelp>
              </> : <>
              <MetricHelp name="Document Hit@K">Whether the gold PDF appears in the final K results. This matters most in All indexed PDFs mode.</MetricHelp>
              <MetricHelp name="Page Hit@K">Whether at least one gold page from the correct PDF appears in the K results; pages with the same number from another PDF do not count.</MetricHelp>
              <MetricHelp name="Mean page recall">The proportion of gold pages retrieved, making it stricter than Page Hit for questions requiring multiple pages.</MetricHelp>
              <MetricHelp name="MRR">The rank of the first relevant result; values closer to 100% mean relevant evidence appears nearer the top.</MetricHelp>
              <MetricHelp name="Answer accuracy / F1">Final answer quality using official-style ANLS; available only when answer generation with Ollama is enabled.</MetricHelp>
              <MetricHelp name="Citation precision / recall">How accurately evidence metadata points to gold pages and how completely those pages are covered. Citations are excluded from Answer-F1 scoring.</MetricHelp>
              <MetricHelp name="Gold document">Isolates page retrieval quality within the correct PDF; it does not measure document selection.</MetricHelp>
              <MetricHelp name="All indexed PDFs">The open-corpus mode closest to the production chatbot: it must select both the correct PDF and the correct page.</MetricHelp>
              <MetricHelp name="Dash (–)">The metric is not applicable, such as accuracy when answer generation is disabled; it does not mean 0%.</MetricHelp>
              </>}
            </CardContent>
          </Card>

          <Card>
            <CardHeader><CardTitle>3. Saved runs</CardTitle></CardHeader>
            <CardContent className="overflow-x-auto p-0">
              <Table>
                <THead><TR><TH>Run</TH><TH>Status</TH><TH>Time</TH><TH>Mode</TH><TH>QA answered/total</TH><TH>Primary score</TH><TH>{suite === "scifact" ? "Recall@100" : suite === "rgb" ? "Scope" : "Page Hit@K"}</TH><TH /></TR></THead>
                <TBody>{status?.runs.map((run) => <TR key={run.id}>
                  <TD className="font-mono text-xs">{run.id}</TD><TD>{run.status}</TD><TD>{formatDate(run.createdAt)}</TD><TD>{run.config?.retrievalMode}{run.config?.contextMode === "gold_evidence" ? " · oracle" : run.config?.contextStrategy && run.config.contextStrategy !== "page" ? ` · ${run.config.contextStrategy}` : ""}</TD>
                  <TD>{run.config?.generateAnswers ? `${run.summary?.answeredQuestions ?? 0}/${run.summary?.questions ?? 0}` : (run.summary?.questions ?? 0)}</TD><TD>{percent(run.summary?.primaryScore ?? run.summary?.answerAccuracy)}</TD><TD>{suite === "scifact" ? percent(run.summary?.recallAt100) : suite === "rgb" ? `${run.summary?.rgbTracks?.length ?? 0} tracks` : percent(run.summary?.pageHitRate)}</TD>
                  <TD><div className="flex gap-2"><Button variant="outline" onClick={() => void openRun(run.id)}>View</Button>{["failed", "cancelled"].includes(run.status) && run.config?.generateAnswers && run.config?.answerProtocol === "answer_only_metadata_citations_v2" && <Button variant="outline" disabled={busy} onClick={() => void action(() => endpoints.benchmarkResume(suite, run.id))}>Resume</Button>}</div></TD>
                </TR>)}</TBody>
              </Table>
            </CardContent>
          </Card>

          {selectedRun && <RunReport run={selectedRun} onExport={exportRun} />}
        </div>
      </AppShell>
    </Protected>
  );
}

function RunReport({ run, onExport }: { run: BenchmarkRun; onExport: (format: "json" | "csv") => Promise<void> }) {
  const summary = run.summary;
  const groups = useMemo(() => summary?.byEvidenceSource ?? [], [summary]);
  if (summary.ndcgAt10 != null) return <SciFactReport run={run} onExport={onExport} />;
  if (summary.rgbTracks?.length) return <RGBReport run={run} onExport={onExport} />;
  return <div className="space-y-5">
    <Card>
      <CardHeader className="flex-row items-center justify-between"><CardTitle>Report: {run.id}</CardTitle><div className="flex gap-2"><Button variant="outline" onClick={() => void onExport("json")}>JSON</Button><Button variant="outline" onClick={() => void onExport("csv")}>CSV</Button></div></CardHeader>
      <CardContent className="grid gap-3 sm:grid-cols-2 lg:grid-cols-6">
        <Stat label={summary.primaryMetric ?? "Primary answer score"} value={percent(summary.primaryScore ?? summary.answerAccuracy)} />
        <Stat label={`Conclusion score (${summary.conclusionQuestions ?? summary.questions} QA, excluding charts/figures)`} value={percent(summary.conclusionAnswerScore ?? summary.primaryScore ?? summary.answerAccuracy)} />
        <Stat label="Page Hit@K" value={percent(summary.pageHitRate)} />
        <Stat label="Document Hit@K" value={percent(summary.documentHitRate)} />
        <Stat label="Mean page recall" value={percent(summary.meanPageRecall)} />
        <Stat label="Citation recall" value={percent(summary.meanCitationRecall)} />
      </CardContent>
    </Card>
    {summary.meanEvidenceTokenRecall != null && <Card>
      <CardHeader><CardTitle>Evidence &amp; truncation diagnostics</CardTitle></CardHeader>
      <CardContent className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <Stat label="Retrieved evidence token recall" value={percent(summary.meanEvidenceTokenRecall)} />
        <Stat label="Prompt-visible evidence recall" value={percent(summary.meanPromptEvidenceTokenRecall)} />
        <Stat label="Exact evidence paragraph hit" value={percent(summary.evidenceParagraphHitRate)} />
        <Stat label="Evidence lost by truncation" value={percent(summary.meanTruncationLoss)} />
      </CardContent>
    </Card>}
    {summary.avgGenerationTokens != null && <Card>
      <CardHeader><CardTitle>Generation diagnostics</CardTitle></CardHeader>
      <CardContent className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <Stat label="Average generated tokens" value={summary.avgGenerationTokens.toFixed(1)} />
        <Stat label="Output truncation rate" value={percent(summary.generationTruncationRate)} />
        {(summary.byPromptAnswerFormat ?? []).map((row) => <Stat key={row.name} label={`${row.name} Answer-F1`} value={percent(row.answerAccuracy)} />)}
      </CardContent>
    </Card>}
    {summary.avgEffectiveFinalTopK != null && <Card>
      <CardHeader><CardTitle>Adaptive retrieval diagnostics</CardTitle></CardHeader>
      <CardContent className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <Stat label="Average candidate Top-K" value={summary.avgEffectiveTopK?.toFixed(1) ?? "-"} />
        <Stat label="Average final Top-K" value={summary.avgEffectiveFinalTopK.toFixed(1)} />
        {(summary.byQueryComplexity ?? []).map((row) => <Stat key={row.name} label={`${row.name} queries`} value={String(row.questions)} />)}
      </CardContent>
    </Card>}
    <Card>
      <CardHeader><CardTitle>Breakdown by evidence source</CardTitle></CardHeader>
      <CardContent className="overflow-x-auto p-0"><Table><THead><TR><TH>Source</TH><TH>QA</TH><TH>Answer acc.</TH><TH>Page Hit@K</TH></TR></THead><TBody>{groups.map((row) => <TR key={row.name}><TD>{row.name}</TD><TD>{row.questions}</TD><TD>{percent(row.answerAccuracy)}</TD><TD>{percent(row.pageHitRate)}</TD></TR>)}</TBody></Table></CardContent>
    </Card>
    <Card>
      <CardHeader><CardTitle>Per-question comparison ({run.results.length})</CardTitle></CardHeader>
      <CardContent className="max-h-[720px] overflow-auto p-0"><Table><THead><TR><TH># / Question</TH><TH>Gold / Prediction</TH><TH>Pages</TH><TH>Score</TH><TH>Latency</TH></TR></THead><TBody>{run.results.map((row) => <TR key={row.id}>
        <TD className="min-w-80"><div className="font-medium">{row.id}. {row.question}</div><div className="mt-1 text-xs text-muted-foreground">{row.docId} · {row.evidenceSources.join(", ") || "unanswerable"}</div></TD>
        <TD className="min-w-64"><div><b>Gold:</b> {row.expectedAnswer}</div><div className="mt-1"><b>Pred:</b> {row.prediction ?? "(retrieval only)"}</div><div className="mt-1 text-xs text-muted-foreground">Output format: {row.promptAnswerFormat ?? row.answerFormat}</div></TD>
        <TD className="min-w-40">Gold [{row.evidencePages.join(", ")}]<br />Found [{row.retrievedPages.join(", ")}]<br /><span className="text-xs text-muted-foreground">Doc {row.documentHitAtK == null ? "-" : row.documentHitAtK ? "hit" : "miss"}</span></TD>
        <TD>{row.answerScore == null ? "-" : percent(row.answerScore)}<br /><span className="text-xs text-muted-foreground">R@K {row.recallAtK == null ? "-" : percent(row.recallAtK)} · Evidence {row.promptEvidenceTokenRecall == null ? "-" : percent(row.promptEvidenceTokenRecall)}</span></TD>
        <TD>{row.latencyMs.total} ms</TD>
      </TR>)}</TBody></Table></CardContent>
    </Card>
  </div>;
}

function ReportHeader({ run, onExport }: { run: BenchmarkRun; onExport: (format: "json" | "csv") => Promise<void> }) {
  return <CardHeader className="flex-row items-center justify-between"><CardTitle>Report: {run.id}</CardTitle><div className="flex gap-2"><Button variant="outline" onClick={() => void onExport("json")}>JSON</Button><Button variant="outline" onClick={() => void onExport("csv")}>CSV</Button></div></CardHeader>;
}

function SciFactReport({ run, onExport }: { run: BenchmarkRun; onExport: (format: "json" | "csv") => Promise<void> }) {
  const summary = run.summary;
  return <div className="space-y-5">
    <Card><ReportHeader run={run} onExport={onExport} /><CardContent className="grid gap-3 sm:grid-cols-2 lg:grid-cols-6">
      <Stat label="nDCG@10 (primary)" value={percent(summary.ndcgAt10)} />
      <Stat label="MAP@10" value={percent(summary.mapAt10)} />
      <Stat label="Recall@10" value={percent(summary.recallAt10)} />
      <Stat label="Recall@100" value={percent(summary.recallAt100)} />
      <Stat label="Precision@10" value={percent(summary.precisionAt10)} />
      <Stat label="MRR@10" value={percent(summary.mrrAt10)} />
    </CardContent></Card>
    <Card><CardHeader><CardTitle>Retrieval comparison ({run.results.length} queries)</CardTitle></CardHeader><CardContent className="max-h-[720px] overflow-auto p-0"><Table><THead><TR><TH>Query</TH><TH>Gold document</TH><TH>Top retrieved</TH><TH>nDCG@10</TH><TH>R@100</TH></TR></THead><TBody>{run.results.map((row) => <TR key={row.id}>
      <TD className="min-w-80"><b>{row.queryId}</b>: {row.question}</TD>
      <TD>{(row.expectedDocuments ?? []).join(", ")}</TD>
      <TD className="max-w-72 truncate">{(row.retrievedDocuments ?? []).slice(0, 10).join(", ")}</TD>
      <TD>{percent(row.ndcgAt10)}</TD><TD>{percent(row.recallAt100)}</TD>
    </TR>)}</TBody></Table></CardContent></Card>
  </div>;
}

function RGBReport({ run, onExport }: { run: BenchmarkRun; onExport: (format: "json" | "csv") => Promise<void> }) {
  const tracks = run.summary.rgbTracks ?? [];
  return <div className="space-y-5">
    <Card><ReportHeader run={run} onExport={onExport} /><CardContent className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
      <Stat label="Four-track macro (diagnostic)" value={percent(run.summary.primaryScore)} />
      {tracks.map((track) => <Stat key={track.name} label={`${track.name} (${track.questions})`} value={percent(track.accuracy)} />)}
    </CardContent></Card>
    <Card><CardHeader><CardTitle>RGB track diagnostics</CardTitle></CardHeader><CardContent className="overflow-x-auto p-0"><Table><THead><TR><TH>Track</TH><TH>Samples</TH><TH>Accuracy</TH><TH>Rejection</TH><TH>Error detection</TH><TH>Correct when detected</TH></TR></THead><TBody>{tracks.map((track) => <TR key={track.name}><TD>{track.name}</TD><TD>{track.questions}</TD><TD>{percent(track.accuracy)}</TD><TD>{percent(track.rejectionRate)}</TD><TD>{percent(track.errorDetectionRate)}</TD><TD>{percent(track.correctRateWhenDetected)}</TD></TR>)}</TBody></Table></CardContent></Card>
    <Card><CardHeader><CardTitle>Per-sample comparison ({run.results.length})</CardTitle></CardHeader><CardContent className="max-h-[720px] overflow-auto p-0"><Table><THead><TR><TH>Track / question</TH><TH>Gold</TH><TH>Prediction</TH><TH>Correct</TH><TH>Latency</TH></TR></THead><TBody>{run.results.map((row) => <TR key={row.id}><TD className="min-w-80"><b>{row.track}</b>: {row.question}</TD><TD className="max-w-72">{JSON.stringify(row.expectedAnswer)}</TD><TD className="min-w-72">{row.prediction}</TD><TD>{row.correct ? "Yes" : "No"}</TD><TD>{row.latencyMs.total} ms</TD></TR>)}</TBody></Table></CardContent></Card>
  </div>;
}

function Stat({ label, value }: { label: string; value: string | number }) {
  return <div className="rounded-md border bg-muted/30 p-3"><div className="text-xs text-muted-foreground">{label}</div><div className="mt-1 text-lg font-semibold">{value}</div></div>;
}

function MetricHelp({ name, children }: { name: string; children: ReactNode }) {
  return <div className="rounded-md border bg-muted/20 p-3"><div className="font-medium">{name}</div><p className="mt-1 text-muted-foreground">{children}</p></div>;
}

function NumberField({ label, value, min = 1, onChange }: { label: string; value: number; min?: number; onChange: (value: number) => void }) {
  return <label className="text-sm">{label}<Input type="number" min={min} value={value} onChange={(event) => onChange(Number(event.target.value))} /></label>;
}

function DecimalField({ label, value, onChange }: { label: string; value: number; onChange: (value: number) => void }) {
  return <label className="text-sm">{label}<Input type="number" min={0} max={1} step={0.1} value={value} onChange={(event) => onChange(Number(event.target.value))} /></label>;
}

function Select({ label, value, options, onChange }: { label: string; value: string; options: string[][]; onChange: (value: string) => void }) {
  return <label className="text-sm">{label}<select className="h-10 w-full rounded-md border bg-card px-2 text-sm" value={value} onChange={(event) => onChange(event.target.value)}>{options.map(([key, text]) => <option key={key} value={key}>{text}</option>)}</select></label>;
}

function percent(value?: number | null) { return value == null ? "-" : `${(value * 100).toFixed(1)}%`; }

function errorMessage(error: unknown) {
  const axiosError = error as AxiosError<{ detail?: string | { message?: string } }>;
  const detail = axiosError.response?.data?.detail;
  if (typeof detail === "string") return detail;
  return detail?.message || axiosError.message || "Benchmark request failed";
}
