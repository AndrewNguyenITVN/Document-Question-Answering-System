"use client";

import { ChangeEvent, useEffect, useMemo, useState } from "react";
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
import type { DocumentItem, RetrievalEvaluationQuestion, RetrievalEvaluationResponse } from "@/types/api";

export default function RetrievalEvaluationPage() {
  const { loading, user } = useAuth();
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [documentId, setDocumentId] = useState("");
  const [mode, setMode] = useState<"dense" | "dense_rerank">("dense_rerank");
  const [topK, setTopK] = useState(15);
  const [finalTopK, setFinalTopK] = useState(8);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState("");
  const [evaluation, setEvaluation] = useState<RetrievalEvaluationResponse | null>(null);
  const [questions, setQuestions] = useState<RetrievalEvaluationQuestion[]>(CLOUD_COMPUTING_EVAL_QUESTIONS);
  const [questionText, setQuestionText] = useState(() => JSON.stringify(CLOUD_COMPUTING_EVAL_QUESTIONS, null, 2));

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
          <CardContent className="grid gap-4 p-4 lg:grid-cols-[2fr_1fr_1fr_1fr_auto]">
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
                onChange={(event) => setMode(event.target.value as "dense" | "dense_rerank")}
              >
                <option value="dense_rerank">Dense + rerank</option>
                <option value="dense">Dense only</option>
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
                      <TR key={result.id}>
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
