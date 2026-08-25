# B1 ColPali top-3 — GPT-4o extracted evaluation

## Scope

This report evaluates the existing `outputs/smoke50_predictions.jsonl` only.  No PDF
rendering, ColPali embedding/retrieval, Qwen reader inference, or GPU model was run.
The original raw output remains unchanged.  A new extraction artifact was written to
`outputs/smoke50_openai_extracted.jsonl`.

## Extraction protocol and integrity

| Item | Value |
|---|---|
| Input | 50 saved B1 top-3 predictions |
| Extractor requested/returned model | `gpt-4o-2024-08-06` |
| Temperature | 0.0 |
| `max_tokens` / `top_p` | 256 / 1 |
| Frequency / presence penalty | 0 / 0 |
| Extraction prompt SHA-256 | `ceff04362f04f4d79fd34df36951da22f46eff07c1caf60e3708161e3f2197b3` |
| API failures | 0 / 50 |
| Stored per-row fields | raw prediction, extracted answer/format, request ID, actual/requested model, prompt SHA, configuration, usage, and score |

The answer score uses the MMLongBench scoring implementation already used by this
project.  This is a smoke-set result, not a full-benchmark leaderboard number.

## Audited retrieval

The correction registry excludes one confirmed question/document mismatch and does
not globally shift page indices.  Retrieval is therefore measured on 37 answerable
samples, while 12 audited unanswerable samples are excluded.

| Metric | Value |
|---|---:|
| Hit@1 / Recall@1 | 51.35% / 43.92% |
| Hit@3 / Recall@3 | 64.86% / 57.16% |
| Hit@5 / Recall@5 | 70.27% / 62.30% |
| MRR | 59.32% |
| AllEvidenceRecall@3 / @5 | 51.35% / 54.05% |

## GPT-4o-extracted QA

`All 50` is retained for traceability.  The audited overall value excludes the one
invalid question/document pairing (`clean 49`), and the answerable subset is the
appropriate B1 top-3 QA result.

| Population | N | ACC | F1 |
|---|---:|---:|---:|
| All raw smoke rows | 50 | 27.80% | 17.89% |
| Audited overall (clean) | 49 | 28.37% | 18.16% |
| Answerable | 37 | 15.95% | 19.35% |
| Single-page | 26 | 18.86% | 22.28% |
| Cross-page | 11 | 9.09% | 11.76% |
| Text/layout evidence | 12 | 40.85% | 44.57% |
| Table evidence | 19 | 0.00% | 0.00% |
| Chart/figure evidence | 5 | 0.00% | 0.00% |

Evidence-type groups are not necessarily mutually exclusive.  They are assigned from
the dataset evidence-source metadata and are reported only when that metadata exists.

## Controlled B1 top-3 vs Oracle-3B comparison

Both systems use the identical 37 audited answerable sample IDs, GPT-4o snapshot,
prompt SHA, decoding configuration, and scoring code.  The Oracle reader receives
audited gold pages; B1 receives its ColPali-retrieved top-3 pages.  Thus the gap is an
upper-bound diagnostic for the combined retrieval/context quality of B1, rather than a
pure reader-model comparison.

| Population | N | B1 top-3 ACC / F1 | Oracle-3B ACC / F1 | Oracle minus B1 (ACC / F1 pp) |
|---|---:|---:|---:|---:|
| All eligible answerable | 37 | 15.95% / 19.35% | 18.66% / 21.57% | +2.70 / +2.22 |
| Single-page | 26 | 18.86% / 22.28% | 22.70% / 25.66% | +3.85 / +3.38 |
| Cross-page | 11 | 9.09% / 11.76% | 9.09% / 11.11% | +0.00 / -0.65 |
| Text/layout | 12 | 40.85% / 44.57% | 40.85% / 44.57% | +0.00 / +0.00 |
| Table | 19 | 0.00% / 0.00% | 5.26% / 6.45% | +5.26 / +6.45 |
| Chart/figure | 5 | 0.00% / 0.00% | 0.00% / 0.00% | +0.00 / +0.00 |

## Interpretation

The audited retrieval result is materially stronger than the original un-audited
metric: B1 reaches 64.86% Hit@3.  However, correct evidence retrieval does not make
the current reader reliable on table and chart/figure questions.  Even with gold
pages, Oracle-3B reaches only 18.66% ACC / 21.57% F1 on the same 37 samples.

Therefore B1 is a valid visual-retrieval baseline, but it is not yet a strong end-to-
end multimodal QA baseline.  The next research iteration should preserve this frozen
B1 result and target structured visual reading (especially tables) before attributing
the remaining QA gap solely to ColPali retrieval.

## Reproduce the evaluation only

```powershell
.\.venv\Scripts\python.exe -m b1_m3docrag.cli extract-openai-answers `
  --input outputs\smoke50_predictions.jsonl `
  --output outputs\smoke50_openai_extracted.jsonl `
  --model gpt-4o-2024-08-06

.\.venv\Scripts\python.exe -m b1_m3docrag.cli evaluate-audited `
  --input outputs\smoke50_openai_extracted.jsonl `
  --registry audit\smoke50_page_corrections.json `
  --output outputs\smoke50_audited_openai_metrics.json `
  --prediction-field api_extracted_answer

.\.venv\Scripts\python.exe -m b1_m3docrag.cli compare-oracle `
  --b1-input outputs\smoke50_openai_extracted.jsonl `
  --oracle-input outputs\oracle_reader_openai_extracted.jsonl `
  --registry audit\smoke50_page_corrections.json `
  --output outputs\b1_top3_vs_oracle_3b_openai.json `
  --prediction-field api_extracted_answer
```
