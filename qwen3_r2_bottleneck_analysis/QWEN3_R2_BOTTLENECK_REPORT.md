# QWEN3 R2 Bottleneck Decomposition Report

Scientific status: SUPPLEMENTARY / POST-CONFIRMATORY / DIAGNOSTIC. R2.1 is a Qwen3 reader-conditioned gold-page Oracle, not production or retrieval performance and not a theoretical upper bound.

## R2.0 retrieval-conditioned analysis

- Branch: `r2-qwen3-oracle-decomposition`; rollback: `r1-qwen3-vl-8b-reader-upgrade-v1`.
- Provenance: R1 and F1.3 tags/locks PASS; exact final150 (150 QA, 30 PDFs); exact one-to-one sample_id join.
- NONE (n=36): ACC 4.72%, F1 6.94%.
- PARTIAL (n=27): ACC 10.05%, F1 12.34%.
- COMPLETE (n=87): ACC 47.22%, F1 54.41%.
- C3 score-zero failures: NONE 34/103 (33.01%); PARTIAL 24/103 (23.30%); COMPLETE 45/103 (43.69%).
- Old3B→Qwen3 COMPLETE transitions: rescue 15, regression 3, both correct 27, both wrong 42.

## R2.1 Qwen3 gold-page Oracle

- Exact reader: Qwen/Qwen3-VL-8B-Instruct@0c351dd01ed87e9c1b53cbc748cba10e6187ff3b; NF4 double-quant; BF16 compute; SDPA; 200704–401408 pixels; max_new_tokens=64; do_sample=false; exact R1 semantic prompt.
- Gold inputs: exact F1.3 zero-based audited pages, exact order, 260 PNG hashes verified; no offset/padding/truncation/filler/duplicate/rerank/substitution.
- Feasibility: PASS for 1–6 synthetic pages; device map cuda:0; CPU offload=false; no OOM.
- Raw completeness: 150/150, zero generation failures, zero generation restarts; raw locked and committed before evaluation.
- Qwen3 C3: ACC 30.33%, F1 37.29%.
- Qwen3 gold-page Oracle: ACC 35.96%, F1 39.95%.
- Oracle−C3: ACC +5.63%, F1 +2.66% (percentage-point interpretation).
- Paired bootstrap 95% CI: ACC [0.16%, 11.40%], F1 [-3.39%, 9.02%].
- Document-cluster bootstrap 95% CI: ACC [-0.55%, 12.40%], F1 [-4.42%, 10.45%].
- McNemar exact: rescue 14, regression 6, p=0.115318.
- Single-page C3→Oracle: ACC 40.15%→44.10%; F1 47.85%→47.66%.
- Cross-page C3→Oracle: ACC 16.77%→24.71%; F1 21.56%→28.57%.
- Table C3→Oracle: ACC 18.28%→18.92%; F1 21.82%→21.21%.
- Chart/figure C3→Oracle: ACC 32.31%→39.97%; F1 41.65%→45.51%.
- Oracle failures despite gold pages: 95/150 (63.33%) score-zero.

### Gold-page-count latency (descriptive only)

| Pages | n | ACC | F1 | Mean ms | Median ms |
|---:|---:|---:|---:|---:|---:|
| 1 | 88 | 44.64% | 48.20% | 955.91 | 806.29 |
| 2 | 38 | 18.32% | 22.46% | 1344.47 | 1222.24 |
| 3 | 12 | 47.62% | 49.69% | 2122.87 | 1993.02 |
| 4 | 4 | 0.00% | 0.00% | 3385.83 | 2446.14 |
| 5 | 4 | 24.40% | 27.89% | 3708.45 | 3528.33 |
| 6 | 4 | 25.00% | 28.57% | 3931.49 | 3921.07 |

Peak run telemetry: CUDA allocated 8352.53 MB, CUDA reserved 8476.00 MB, CPU RSS 1731.44 MB; OOM=0.

## Answers to the preregistered questions

A–C. NONE/PARTIAL/COMPLETE performance is reported above: 4.72/6.94, 10.05/12.34, and 47.22/54.41 ACC/F1 percent, respectively.

D. Of 103 C3 score-zero failures, 33.01% are NONE, 23.30% PARTIAL, and 43.69% COMPLETE.

E. Qwen3 rescued 15 old-3B failures in COMPLETE cases.

F–G. Oracle ACC/F1 is 35.96%/39.95%, a +5.63/+2.66 percentage-point gain over C3.

H. Statistical support is mixed, not robust across preregistered tests: paired ACC excludes zero narrowly, but document-cluster ACC, both F1 intervals, and McNemar do not.

I. Cross-page improves descriptively by +7.94 ACC and +7.00 F1 points; no subgroup significance test was run.

J. Table does not materially improve (+0.64 ACC, -0.61 F1 points).

K. 95 Oracle samples (63.33%) remain score-zero despite exact gold pages.

L. Page retrieval incompleteness explains some failures, but the modest/non-robust Oracle gain and high residual failure rate place evidence utilization/reasoning ahead of page retrieval. Page-level Oracle does not separately identify within-page localization versus reasoning.

M. A region/ROI diagnostic is not justified as the next priority by R2 alone; structured reasoning/evidence-utilization analysis is the stronger next hypothesis. Human review remains mandatory.

N. STOP_AND_KEEP_R1.

## Final interpretation

Remaining bottleneck ranking supported by R2:

1. Multi-page reasoning/evidence utilization — strongest supported residual bottleneck.
2. Evidence localization/resolution — plausible within the large gold-page residual, but not isolated from reasoning by this experiment.
3. Page retrieval incompleteness — real but lower priority; gold-page substitution yields only slight, statistically mixed headroom.

Decision: **STOP_AND_KEEP_R1**.

R2 did not modify R1, D1, BFULL, F1.0-F1.3, PC4, BEAI, or any deployment policy.

If R2 is rejected, the exact safe rollback remains r1-qwen3-vl-8b-reader-upgrade-v1.
