# B1.2 - Oracle Reader Diagnostic

> Historical local-extractor report. Re-evaluate the saved predictions through
> `OPENAI_API_EVALUATION.md` before using ACC/F1 as the final result.

Date: 2026-08-24

## 1. Oracle configuration

The primary diagnostic changes only the page source:

```text
B1:     ColPali top-3 pages -> Qwen reader -> answer
Oracle: audited gold pages  -> Qwen reader -> answer
```

Controlled settings shared with B1:

- Reader: `Qwen/Qwen2.5-VL-3B-Instruct`
- Quantization: bitsandbytes NF4 4-bit
- Visual budget: 512 tokens per page (`401408 = 512 * 28 * 28` pixels)
- `max_new_tokens=32`
- `do_sample=false`
- Same `QwenReader.answer` prompt and generation path
- All audited gold pages are passed in increasing zero-based PDF index order
- Same fixed local Qwen answer extractor used for B1 and Oracle
- Official extraction: `NOT_RUN_NO_OPENAI_API_KEY`

No ColPali run was performed. M3DocRAG upstream, the raw dataset, existing B1
retrieval/prediction files, and the correction registry were not modified.

## 2. Samples evaluated

| Population item | Count |
|---|---:|
| Smoke samples in registry | 50 |
| Valid answerable Oracle samples | 37 |
| Unanswerable excluded | 12 |
| Invalid/missing evidence excluded | 1 |

Excluded invalid sample: `mmlb-1084-0894a70fc8`. It asks about AMCOR FY2020
but is assigned the Best Buy 2023 10-K, so no supporting page exists in the PDF.
No evidence was fabricated for unanswerable questions.

Each Oracle JSONL row retains `raw_gold_pages`, `audited_gold_pages`, registry
status, whether conversion/correction was applied, ordered image paths, number
of gold pages, reader configuration, prediction, latency, and phase peak memory.

## 3. B1 versus Oracle

Scores below use the same local extraction and MMLongBench answer-scoring path.
They are not official leaderboard scores.

| Subset | QA | B1 ACC | Oracle ACC | ACC gain | B1 F1 | Oracle F1 | F1 gain |
|---|---:|---:|---:|---:|---:|---:|---:|
| All answerable | 37 | 15.01% | 17.71% | +2.70 pp | 17.35% | 20.48% | +3.13 pp |
| Single-page | 26 | 17.51% | 21.35% | +3.85 pp | 19.37% | 23.63% | +4.26 pp |
| Cross-page | 11 | 9.09% | 9.09% | +0.00 pp | 11.76% | 11.76% | +0.00 pp |
| Text/layout | 12 | 37.93% | 37.93% | +0.00 pp | 39.58% | 39.58% | +0.00 pp |
| Table | 19 | 0.00% | 5.26% | +5.26 pp | 0.00% | 6.67% | +6.67 pp |
| Chart/figure | 5 | 0.00% | 0.00% | +0.00 pp | 0.00% | 0.00% | +0.00 pp |

Evidence-source groups follow dataset labels and may overlap. One answerable
sample has no evidence-source label. Oracle changes the score of only one of 37
samples (`mmlb-1083-a3bca6b891`, basic EPS): B1 score 0, Oracle score 1.

## 4. Error decomposition

`reader correct` means local-extracted per-sample score is greater than zero.
`retrieval hit` means at least one audited gold page occurs in B1 top-3.

| Group | Meaning | Count | Rate |
|---|---|---:|---:|
| A | Retrieval hit + B1 reader correct | 6 | 16.22% |
| B | Retrieval hit + B1 reader wrong | 18 | 48.65% |
| C | Retrieval miss + Oracle correct | 1 | 2.70% |
| D | Retrieval miss + Oracle wrong | 12 | 32.43% |

Because Hit@3 requires only one gold page, group B does not always prove that
all required evidence was present. A stricter check finds 19 questions with all
gold evidence in B1 top-3; the reader is still wrong on 14 of those 19. This is
strong evidence of a reader/generation bottleneck independent of retrieval.

## 5. Single-page versus cross-page

Oracle single-page ACC improves by 3.85 points, but remains only 21.35%.
Cross-page Oracle ACC remains 9.09%, exactly equal to B1. Supplying every gold
page therefore does not repair multi-page evidence aggregation for this reader
configuration.

## 6. Evidence modality

- Text/layout: Oracle produces no gain because B1 and Oracle already succeed or
  fail on the same samples.
- Table: Oracle recovers one QA, but 18/19 table questions still receive zero
  score even with audited gold pages.
- Chart/figure: all five remain zero with gold pages.

The modality results point to visual reading, calculation, and answer synthesis
limitations rather than page retrieval alone.

## 7. Resolution diagnostic

A fixed 10-QA subset was selected after Oracle-512. It contains primary errors
or partial errors, covers single/cross-page, text, table, and chart/figure, and
uses at most two gold pages per question for safe comparison.

| Tokens/page | QA | ACC | F1 | Avg generation | Peak PyTorch reserved | OOM |
|---:|---:|---:|---:|---:|---:|---:|
| 512 | 10 | 6.77% | 7.97% | 2.05 s | 6,816 MB | 0 |
| 768 | 10 | 6.77% | 7.97% | 3.22 s | 8,278 MB | 0 |
| 1024 | 10 | 6.77% | 7.97% | 13.82 s | 12,962 MB | 0 |

Increasing resolution produces zero ACC/F1 gain on this fixed subset. At 1024,
latency is 6.76 times the 512 run and PyTorch reserved memory exceeds the 12 GB
dedicated-memory capacity under Windows/WDDM. This diagnostic does not support
image downsampling as the main cause of current errors.

## 8. VRAM, latency, and failures

Primary Oracle-512:

- Average reader generation: 4,058.84 ms/QA
- Phase peak PyTorch reserved memory: 17,306 MB
- Local answer extraction: 584.72 ms/QA average, 3,032 MB peak reserved
- Failures: 0
- OOM: 0
- Maximum gold pages in one sample: 5

The five-page sample `mmlb-0398-c3013cd546` took 45.23 seconds and established
the 17,306 MB phase peak. This number is PyTorch peak reserved memory, not
dedicated physical VRAM; it can exceed the RTX 3060's 12,288 MB under WDDM via
shared/system memory. The run completed, but this spill and latency are a
resource warning for full-scale multi-page evaluation.

## 9. Bottleneck conclusion

Oracle is only slightly better than B1: +2.70 ACC points and +3.13 F1 points.
Only one sample improves, cross-page does not improve, and higher visual
resolution adds no score on the diagnostic subset. Therefore this experiment
supports the following bounded conclusion:

```text
The present Qwen2.5-VL-3B 4-bit reader, visual interpretation, calculation,
and multi-page evidence aggregation are the dominant observed bottlenecks on
this smoke set. Retrieval remains imperfect, but it is not the main cause of
the current low answer score.
```

This conclusion is limited to the fixed 37-answerable sample population across
three PDFs. It is not a full 1,091-QA or paper-comparable result.

## 10. Freeze recommendation

```text
B1_READER_NEEDS_ADJUSTMENT
```

The B1 pipeline is technically reproducible and may be retained as a historical
baseline, but it should not be frozen as the reader configuration for later
retrieval ablations. With Oracle ACC only 17.71%, improvements to retrieval may
be hidden by reader failures. A later authorized milestone should first improve
reader prompting/output constraints, visual table/chart handling, calculation,
or multi-page aggregation while keeping the audited evaluation protocol fixed.

Per the milestone stop condition, no reader adjustment, hybrid retrieval,
adaptive retrieval, or agent work is implemented here.

## Reproduction commands

```powershell
.\.venv\Scripts\python.exe -m b1_m3docrag.cli generate-oracle --registry audit\smoke50_page_corrections.json --output outputs\oracle_reader_predictions.jsonl --population-output outputs\oracle_reader_population.json --visual-tokens-per-page 512 --max-new-tokens 32
.\.venv\Scripts\python.exe -m b1_m3docrag.cli extract-local-answers --input outputs\oracle_reader_predictions.jsonl --output outputs\oracle_reader_local_extracted.jsonl --max-new-tokens 128
.\.venv\Scripts\python.exe -m b1_m3docrag.cli compare-oracle --b1-input outputs\smoke50_local_extracted.jsonl --oracle-input outputs\oracle_reader_local_extracted.jsonl --registry audit\smoke50_page_corrections.json --output outputs\oracle_reader_metrics.json
.\.venv\Scripts\python.exe -m b1_m3docrag.cli compare-oracle-resolutions --input-512 outputs\oracle_reader_512_subset_local_extracted.jsonl --input-768 outputs\oracle_reader_768_local_extracted.jsonl --input-1024 outputs\oracle_reader_1024_local_extracted.jsonl --sample-ids outputs\oracle_resolution_sample_ids.json --output outputs\oracle_resolution_metrics.json
```

Set `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1` when using the existing
local Hugging Face cache without network access.
