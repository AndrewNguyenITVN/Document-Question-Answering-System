"use client";

import { ChangeEvent, Fragment, useEffect, useMemo, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Table, TBody, TD, TH, THead, TR } from "@/components/ui/table";
import { Textarea } from "@/components/ui/textarea";
import { AppShell } from "@/components/app-shell";
import { Protected, useAuth } from "@/lib/auth";
import { endpoints } from "@/lib/api";
import { CLOUD_COMPUTING_EVAL_QUESTIONS, CLOUD_COMPUTING_PDF_PATH } from "@/lib/retrieval-eval-dataset";
import type {
  DocumentItem,
  RetrievalEvaluationQuestion,
  RetrievalEvaluationResponse,
  RetrievalEvaluationResult,
  RetrievalEvaluationSummary,
} from "@/types/api";

type AblationRun = {
  id: string;
  mode: RetrievalMode;
  topK: number;
  finalTopK: number;
  summary: RetrievalEvaluationSummary;
};

type RetrievalMode = "dense" | "dense_rerank" | "hybrid" | "hybrid_rerank";

const ABLATION_CONFIGS: Array<Pick<AblationRun, "mode" | "topK" | "finalTopK">> = [
  { mode: "dense", topK: 10, finalTopK: 10 },
  { mode: "dense", topK: 15, finalTopK: 15 },
  { mode: "dense", topK: 20, finalTopK: 20 },
  { mode: "hybrid", topK: 10, finalTopK: 10 },
  { mode: "hybrid", topK: 15, finalTopK: 15 },
  { mode: "hybrid", topK: 20, finalTopK: 20 },
  { mode: "dense_rerank", topK: 10, finalTopK: 8 },
  { mode: "dense_rerank", topK: 15, finalTopK: 8 },
  { mode: "dense_rerank", topK: 20, finalTopK: 8 },
  { mode: "hybrid_rerank", topK: 10, finalTopK: 8 },
  { mode: "hybrid_rerank", topK: 15, finalTopK: 8 },
  { mode: "hybrid_rerank", topK: 20, finalTopK: 8 },
];

export default function RetrievalEvaluationPage() {
  const { loading, user } = useAuth();
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [documentId, setDocumentId] = useState("");
  const [mode, setMode] = useState<RetrievalMode>("dense_rerank");
  const [topK, setTopK] = useState(15);
  const [finalTopK, setFinalTopK] = useState(8);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState("");
  const [evaluation, setEvaluation] = useState<RetrievalEvaluationResponse | null>(null);
  const [questions, setQuestions] = useState<RetrievalEvaluationQuestion[]>(CLOUD_COMPUTING_EVAL_QUESTIONS);
  const [questionText, setQuestionText] = useState(() => JSON.stringify(CLOUD_COMPUTING_EVAL_QUESTIONS, null, 2));
  const [ablationRuns, setAblationRuns] = useState<AblationRun[]>([]);
  const [expandedRows, setExpandedRows] = useState<Set<number>>(new Set());

  useEffect(() => {
    if (loading || user?.role !== "ADMIN") return;
    endpoints.documents().then((res) => {
      setDocuments(res.data);
      const cloudDocument = res.data.find((doc) =>
        `${doc.title} ${doc.originalFilename}`.toLowerCase().includes("cloud")
      );
      if (!documentId && cloudDocument) setDocumentId(String(cloudDocument.id));
    });
  }, [loading, user?.role, documentId]);

  const selectedDocument = useMemo(
    () => documents.find((document) => String(document.id) === documentId),
    [documents, documentId]
  );

  async function runEvaluation() {
    const id = Number(documentId);
    if (!id) {
      setError("Select a processed document before running evaluation.");
      return;
    }
    if (!questions.length) {
      setError("Question set is empty.");
      return;
    }

    setRunning(true);
    setError("");
    try {
      const res = await endpoints.retrievalEvaluation({
        userId: "default",
        documentIds: [id],
        questions,
        retrievalMode: mode,
        topK,
        finalTopK,
      });
      setEvaluation(res.data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Retrieval evaluation failed.");
    } finally {
      setRunning(false);
    }
  }

  async function runAblation() {
    const id = Number(documentId);
    if (!id) {
      setError("Select a processed document before running ablation.");
      return;
    }
    if (!questions.length) {
      setError("Question set is empty.");
      return;
    }

    setRunning(true);
    setError("");
    setAblationRuns([]);
    try {
      const runs: AblationRun[] = [];
      for (const config of ABLATION_CONFIGS) {
        const res = await endpoints.retrievalEvaluation({
          userId: "default",
          documentIds: [id],
          questions,
          retrievalMode: config.mode,
          topK: config.topK,
          finalTopK: config.finalTopK,
        });
        runs.push({
          id: `${config.mode}-${config.topK}-${config.finalTopK}`,
          mode: config.mode,
          topK: config.topK,
          finalTopK: config.finalTopK,
          summary: res.data.summary,
        });
        setAblationRuns([...runs]);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Ablation runner failed.");
    } finally {
      setRunning(false);
    }
  }

  function applyQuestionText() {
    try {
      const parsed = parseQuestionSet(questionText);
      setQuestions(parsed);
      setEvaluation(null);
      setError("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Invalid question set.");
    }
  }

  function resetQuestionSet() {
    setQuestions(CLOUD_COMPUTING_EVAL_QUESTIONS);
    setQuestionText(JSON.stringify(CLOUD_COMPUTING_EVAL_QUESTIONS, null, 2));
    setEvaluation(null);
    setError("");
  }

  async function importQuestionFile(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    if (!file) return;

    try {
      const text = await file.text();
      const parsed = parseQuestionSet(text);
      setQuestions(parsed);
      setQuestionText(JSON.stringify(parsed, null, 2));
      setEvaluation(null);
      setError("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Invalid question file.");
    } finally {
      event.target.value = "";
    }
  }

  function toggleExpanded(result: RetrievalEvaluationResult) {
    setExpandedRows((prev) => {
      const next = new Set(prev);
      if (next.has(result.id)) next.delete(result.id);
      else next.add(result.id);
      return next;
    });
  }

  function exportAblationCsv() {
    const rows = exportRows(ablationRuns, evaluation);
    downloadText("retrieval-ablation.csv", toCsv(rows), "text/csv;charset=utf-8");
  }

  function exportAblationJson() {
    const rows = exportRows(ablationRuns, evaluation);
    downloadText("retrieval-ablation.json", JSON.stringify(rows, null, 2), "application/json;charset=utf-8");
  }

  return (
    <Protected adminOnly>
      <AppShell adminOnly>
        <div className="mb-5 flex flex-col gap-2">
          <h1 className="text-2xl font-semibold">Retrieval Evaluation</h1>
          <p className="max-w-5xl text-sm text-muted-foreground">
            Benchmark vector retrieval over the Cloud Computing question set. Indexed PDF path: {CLOUD_COMPUTING_PDF_PATH}
          </p>
        </div>

        <Card className="mb-5">
          <CardContent className="grid gap-4 p-4 lg:grid-cols-[2fr_1fr_1fr_1fr_auto_auto]">
            <label className="space-y-1 text-sm">
              <span className="font-medium">Document</span>
              <select
                className="h-10 w-full rounded-md border bg-card px-3 text-sm outline-none focus:ring-2 focus:ring-ring"
                value={documentId}
                onChange={(event) => setDocumentId(event.target.value)}
              >
                <option value="">Select document</option>
                {documents.map((document) => (
                  <option key={document.id} value={document.id}>
                    #{document.id} {document.originalFilename}
                  </option>
                ))}
              </select>
            </label>

            <label className="space-y-1 text-sm">
              <span className="font-medium">Mode</span>
              <select
                className="h-10 w-full rounded-md border bg-card px-3 text-sm outline-none focus:ring-2 focus:ring-ring"
                value={mode}
                onChange={(event) => setMode(event.target.value as RetrievalMode)}
              >
                <option value="dense_rerank">Dense + rerank</option>
                <option value="dense">Dense only</option>
                <option value="hybrid_rerank">Hybrid + rerank</option>
                <option value="hybrid">Hybrid only</option>
              </select>
            </label>

            <label className="space-y-1 text-sm">
              <span className="font-medium">Top K</span>
              <Input type="number" min={1} max={50} value={topK} onChange={(event) => setTopK(Number(event.target.value))} />
            </label>

            <label className="space-y-1 text-sm">
              <span className="font-medium">Final K</span>
              <Input
                type="number"
                min={1}
                max={50}
                value={finalTopK}
                onChange={(event) => setFinalTopK(Number(event.target.value))}
              />
            </label>

            <Button className="self-end" onClick={runEvaluation} disabled={running || !documentId}>
              {running ? "Running..." : "Run"}
            </Button>
            <Button variant="outline" className="self-end" onClick={runAblation} disabled={running || !documentId}>
              Ablation
            </Button>
          </CardContent>
        </Card>

        {selectedDocument && (
          <div className="mb-5 text-sm text-muted-foreground">
            Evaluating #{selectedDocument.id} · {selectedDocument.originalFilename} · {selectedDocument.status}
          </div>
        )}

        <Card className="mb-5">
          <CardContent className="space-y-3 p-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <div className="text-sm font-medium">Question set</div>
                <div className="text-xs text-muted-foreground">{questions.length} questions loaded</div>
              </div>
              <div className="flex flex-wrap gap-2">
                <label className="inline-flex h-10 cursor-pointer items-center justify-center rounded-md border bg-card px-4 text-sm font-medium hover:bg-muted">
                  Import
                  <input type="file" accept=".json,.txt,.csv" className="hidden" onChange={importQuestionFile} />
                </label>
                <Button variant="outline" onClick={applyQuestionText}>
                  Apply
                </Button>
                <Button variant="outline" onClick={resetQuestionSet}>
                  Reset
                </Button>
              </div>
            </div>
            <Textarea
              className="max-h-64 min-h-40 font-mono text-xs"
              value={questionText}
              onChange={(event) => setQuestionText(event.target.value)}
            />
          </CardContent>
        </Card>

        {error && <div className="mb-5 rounded-md border border-red-200 bg-red-50 p-3 text-sm text-red-700">{error}</div>}

        {ablationRuns.length > 0 && (
          <Card className="mb-5">
            <CardContent className="space-y-4 p-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <div className="text-sm font-medium">Ablation summary</div>
                  <div className="text-xs text-muted-foreground">{ablationRuns.length} configurations completed</div>
                </div>
                <div className="flex gap-2">
                  <Button variant="outline" onClick={exportAblationCsv}>
                    Export CSV
                  </Button>
                  <Button variant="outline" onClick={exportAblationJson}>
                    Export JSON
                  </Button>
                </div>
              </div>

              <div className="overflow-auto">
                <Table>
                  <THead>
                    <TR>
                      <TH>Mode</TH>
                      <TH>Top K</TH>
                      <TH>Final K</TH>
                      <TH>Page Hit@K</TH>
                      <TH>Mean Recall@K</TH>
                      <TH>MRR</TH>
                      <TH>Avg latency</TH>
                      <TH>Avg rerank</TH>
                    </TR>
                  </THead>
                  <TBody>
                    {ablationRuns.map((run) => (
                      <TR key={run.id}>
                        <TD>{run.mode}</TD>
                        <TD>{run.topK}</TD>
                        <TD>{run.finalTopK}</TD>
                        <TD>{formatPercent(run.summary.pageHitRate)}</TD>
                        <TD>{formatScore(run.summary.meanRecallAtK)}</TD>
                        <TD>{formatScore(run.summary.meanReciprocalRank)}</TD>
                        <TD>{run.summary.avgTotalLatencyMs} ms</TD>
                        <TD>{run.summary.avgRerankLatencyMs} ms</TD>
                      </TR>
                    ))}
                  </TBody>
                </Table>
              </div>
            </CardContent>
          </Card>
        )}

        {evaluation && (
          <>
            <div className="mb-5 grid gap-4 md:grid-cols-4">
              <Stat title="Questions" value={String(evaluation.summary.totalQuestions)} />
              <Stat title="Page Hit@K" value={formatPercent(evaluation.summary.pageHitRate)} />
              <Stat title="Mean Recall@K" value={formatScore(evaluation.summary.meanRecallAtK)} />
              <Stat title="MRR" value={formatScore(evaluation.summary.meanReciprocalRank)} />
            </div>

            <div className="mb-5 grid gap-4 md:grid-cols-4">
              <Stat title="Answer overlap hit" value={`${Math.round(evaluation.summary.answerHitRate * 100)}%`} />
              <Stat title="Avg latency" value={`${evaluation.summary.avgTotalLatencyMs} ms`} />
              <Stat title="Avg rerank" value={`${evaluation.summary.avgRerankLatencyMs} ms`} />
              <Stat title="Ground truth pages" value={String(evaluation.summary.pageGroundTruthCount ?? 0)} />
            </div>

            <Card>
              <CardContent className="overflow-auto p-0">
                <Table>
                  <THead>
                    <TR>
                      <TH>ID</TH>
                      <TH>Question</TH>
                      <TH>Mode</TH>
                      <TH>Hit</TH>
                      <TH>Expected pages</TH>
                      <TH>Hit pages</TH>
                      <TH>Recall@K</TH>
                      <TH>MRR</TH>
                      <TH>Citation</TH>
                      <TH>Dense</TH>
                      <TH>Rerank</TH>
                      <TH>Overlap</TH>
                      <TH>Latency</TH>
                    </TR>
                  </THead>
                  <TBody>
                    {evaluation.results.map((result) => (
                      <Fragment key={result.id}>
                      <TR className="cursor-pointer hover:bg-muted/50" onClick={() => toggleExpanded(result)}>
                        <TD>{result.id}</TD>
                        <TD className="min-w-[280px]">
                          <div className="font-medium">{result.question}</div>
                          <div className="text-xs text-muted-foreground">{result.chapter}</div>
                        </TD>
                        <TD>{result.retrievalMode}</TD>
                        <TD>
                          <Badge
                            className={
                              result.hitAtK ?? result.answerFoundInTopK
                                ? "border-emerald-300 bg-emerald-50 text-emerald-700"
                                : "border-amber-300 bg-amber-50 text-amber-700"
                            }
                          >
                            {(result.hitAtK ?? result.answerFoundInTopK) ? "Hit" : "Review"}
                          </Badge>
                        </TD>
                        <TD>{result.expectedPages?.join(", ") || "-"}</TD>
                        <TD>{result.hitPages.join(", ") || "-"}</TD>
                        <TD>{formatScore(result.recallAtK)}</TD>
                        <TD>{formatScore(result.reciprocalRank)}</TD>
                        <TD className="max-w-[260px] truncate">{result.answerCitation || "-"}</TD>
                        <TD>{formatScore(result.topDenseScore)}</TD>
                        <TD>{formatScore(result.topRerankScore)}</TD>
                        <TD>{formatScore(result.bestAnswerOverlap)}</TD>
                        <TD>{result.totalLatencyMs} ms</TD>
                      </TR>
                      {expandedRows.has(result.id) && (
                        <TR>
                          <TD colSpan={13} className="bg-muted/30 p-4">
                            <div className="space-y-3">
                              {result.candidates.map((candidate) => (
                                <div key={`${result.id}-${candidate.rank}`} className="rounded-md border bg-background p-3">
                                  <div className="mb-2 flex flex-wrap items-center gap-3 text-xs text-muted-foreground">
                                    <span className="font-semibold text-foreground">Rank {candidate.rank}</span>
                                    <span>{candidate.citation}</span>
                                    <span>chunk {candidate.chunkIndex ?? "-"}</span>
                                    <span>dense {formatScore(candidate.denseScore)}</span>
                                    <span>rerank {formatScore(candidate.rerankScore)}</span>
                                    <span>overlap {formatScore(candidate.answerOverlap)}</span>
                                  </div>
                                  <p className="whitespace-pre-wrap text-sm leading-6">{candidate.excerpt}</p>
                                </div>
                              ))}
                            </div>
                          </TD>
                        </TR>
                      )}
                      </Fragment>
                    ))}
                  </TBody>
                </Table>
              </CardContent>
            </Card>
          </>
        )}
      </AppShell>
    </Protected>
  );
}

function Stat({ title, value }: { title: string; value: string }) {
  return (
    <Card>
      <CardContent className="p-4">
        <div className="text-sm text-muted-foreground">{title}</div>
        <div className="mt-2 text-2xl font-semibold">{value}</div>
      </CardContent>
    </Card>
  );
}

function formatScore(value?: number) {
  if (value === undefined || value === null) return "-";
  return value.toFixed(3);
}

function formatPercent(value?: number) {
  if (value === undefined || value === null) return "-";
  return `${Math.round(value * 100)}%`;
}

function exportRows(ablationRuns: AblationRun[], evaluation: RetrievalEvaluationResponse | null) {
  const rows =
    ablationRuns.length > 0
      ? ablationRuns
      : evaluation
        ? [
            {
              id: `${evaluation.retrievalMode}-${evaluation.topK}-${evaluation.finalTopK}`,
              mode: evaluation.retrievalMode as RetrievalMode,
              topK: evaluation.topK,
              finalTopK: evaluation.finalTopK,
              summary: evaluation.summary,
            },
          ]
        : [];

  return rows.map((row) => ({
    mode: row.mode,
    topK: row.topK,
    finalK: row.finalTopK,
    pageHitRate: row.summary.pageHitRate ?? 0,
    meanRecallAtK: row.summary.meanRecallAtK ?? 0,
    MRR: row.summary.meanReciprocalRank ?? 0,
    avgLatency: row.summary.avgTotalLatencyMs ?? 0,
    avgRerank: row.summary.avgRerankLatencyMs ?? 0,
  }));
}

function toCsv(rows: ReturnType<typeof exportRows>) {
  const headers = ["mode", "topK", "finalK", "pageHitRate", "meanRecallAtK", "MRR", "avgLatency", "avgRerank"];
  return [
    headers.join(","),
    ...rows.map((row) => headers.map((header) => csvValue(row[header as keyof typeof row])).join(",")),
  ].join("\n");
}

function csvValue(value: string | number) {
  const text = String(value);
  if (!/[",\n]/.test(text)) return text;
  return `"${text.replace(/"/g, '""')}"`;
}

function downloadText(filename: string, content: string, contentType: string) {
  const blob = new Blob([content], { type: contentType });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  anchor.click();
  URL.revokeObjectURL(url);
}

function parseQuestionSet(text: string): RetrievalEvaluationQuestion[] {
  const trimmed = text.trim();
  if (!trimmed) throw new Error("Question set is empty.");

  const rows = trimmed.startsWith("[") ? JSON.parse(trimmed) : parseCsvQuestions(trimmed);
  if (!Array.isArray(rows)) throw new Error("Question set must be an array.");

  const questions = rows.map((row, index) => normalizeQuestion(row, index + 1));
  if (!questions.length) throw new Error("Question set is empty.");
  return questions;
}

function normalizeQuestion(row: unknown, fallbackId: number): RetrievalEvaluationQuestion {
  if (!row || typeof row !== "object") throw new Error(`Invalid question row ${fallbackId}.`);
  const item = row as Record<string, unknown>;
  const question = String(item.question || "").trim();
  if (!question) throw new Error(`Missing question at row ${fallbackId}.`);

  return {
    id: Number(item.id || fallbackId),
    chapter: item.chapter ? String(item.chapter) : undefined,
    question,
    answer: item.answer ? String(item.answer) : undefined,
    expectedPages: parseExpectedPages(item.expectedPages),
  };
}

function parseExpectedPages(value: unknown): number[] {
  if (Array.isArray(value)) {
    return value.map(Number).filter((page) => Number.isFinite(page));
  }
  if (typeof value === "number") {
    return [value];
  }
  if (typeof value === "string" && value.trim()) {
    return value
      .split(/[;,| ]+/)
      .map(Number)
      .filter((page) => Number.isFinite(page));
  }
  return [];
}

function parseCsvQuestions(text: string): Record<string, string>[] {
  const lines = text.split(/\r?\n/).filter((line) => line.trim());
  if (lines.length < 2) throw new Error("CSV question set needs a header row.");

  const headers = splitCsvLine(lines[0]).map((header) => header.trim());
  return lines.slice(1).map((line) => {
    const values = splitCsvLine(line);
    return headers.reduce<Record<string, string>>((row, header, index) => {
      row[header] = values[index] || "";
      return row;
    }, {});
  });
}

function splitCsvLine(line: string): string[] {
  const values: string[] = [];
  let current = "";
  let quoted = false;

  for (let index = 0; index < line.length; index++) {
    const char = line[index];
    const next = line[index + 1];

    if (char === '"' && quoted && next === '"') {
      current += '"';
      index++;
    } else if (char === '"') {
      quoted = !quoted;
    } else if (char === "," && !quoted) {
      values.push(current);
      current = "";
    } else {
      current += char;
    }
  }

  values.push(current);
  return values;
}
