# B2.1 — Page-level Reciprocal Rank Fusion Retrieval Report

## 1. Scope

B2.1 tests one controlled question: can fixed, equal-weight, rank-level fusion exploit the measured complementarity between the frozen BGE-M3 text retriever and ColPali visual retriever? This milestone performs retrieval only. It does not run Qwen, GPT-4o, reranking, query rewriting, an agent, or parameter tuning.

All conclusions below apply only to the audited pilot subset of 37 answerable questions from 3 PDFs, not to the full MMLongBench-Doc benchmark.

## 2. Frozen B0/B1 references

| Input | Frozen commit | Tag |
|---|---|---|
| B0 BGE-M3 | `c282026` | `b0-bge-m3-smoke-v1` |
| B1 ColPali | `7878642` | `b1-m3docrag-smoke-v1` |

B0 and B1 files were not modified. Their input artifact hashes are recorded in `outputs/b2_experiment_manifest.json`.

## 3. Population integrity

The BGE, ColPali and RRF sample IDs are identical and identically ordered: 37 audited answerable QA over 3 PDFs. All systems use the same correction registry with SHA-256 `9071ee2efe2fa4ebae2893e8a5071743def4e8fb1d80c1cbf16bb4ed2a2b2b30`. Page identity is the canonical `(doc_id, page_idx)` pair, with zero-based audited PDF indices.

## 4. RRF definition

The fixed, preregistered score is:

```text
RRF(page) = 1 / (60 + rank_bge(page))
          + 1 / (60 + rank_colpali(page))
```

Ranks are 1-based, `K_RRF=60`, and both weights are exactly `1.0`. Raw BGE and ColPali scores are never normalized, calibrated, or combined. No parameter was changed after inspecting the result.

## 5. Ranking depth

Frozen B0/B1 outputs contained top-5 only, so complete rankings were regenerated from frozen embeddings. BGE query embeddings were scored against frozen chunk embeddings and aggregated to pages by the frozen MAX rule. ColPali queries were scored against frozen page embeddings with M3DocRAG's `processor.score_multi_vector` MaxSim. No PDF, document embedding, page embedding, chunking configuration, model, or query format was regenerated or changed.

Both systems rank every page. Per-sample depth is the document page count: 17, 20, or 75. Regenerated top-5 rankings match the frozen top-5 for all 37 samples.

## 6. Missing-rank policy

All pages have both ranks in this experiment. The implementation nevertheless defines an absent rank's contribution as zero and never assigns rank zero.

## 7. Tie-breaking rule

Fused pages sort by: descending RRF score, ascending best individual rank, then ascending `page_idx`.

For ColPali full-ranking regeneration, the frozen top-5 is retained as an anchor because `torch.topk(k=5)` and `torch.topk(k=page_count)` may order equal MaxSim scores differently. Scores and the top-5 cutoff are verified; remaining pages sort by score descending then `page_idx` ascending. This preserves B1 and makes the reconstructed tail deterministic.

## 8. B2 retrieval metrics

| Metric | B2 RRF |
|---|---:|
| Hit@1 | 37.84% |
| Hit@3 | 45.95% |
| Hit@5 | 64.86% |
| Recall@1 | 32.43% |
| Recall@3 | 41.62% |
| Recall@5 | 58.92% |
| AllEvidenceRecall@1 | 27.03% |
| AllEvidenceRecall@3 | 37.84% |
| AllEvidenceRecall@5 | 51.35% |
| MRR (frozen top-5 cutoff) | 45.63% |

## 9. B0 vs B1 vs B2

| Metric | B0 BGE-M3 | B1 ColPali | B2 RRF | B2 − B1 |
|---|---:|---:|---:|---:|
| Hit@1 | 27.03% | 51.35% | 37.84% | −13.51 pp |
| Hit@3 | 48.65% | 64.86% | 45.95% | −18.92 pp |
| Hit@5 | 54.05% | 70.27% | 64.86% | −5.41 pp |
| Recall@1 | 20.27% | 43.92% | 32.43% | −11.49 pp |
| Recall@3 | 42.97% | 57.16% | 41.62% | −15.54 pp |
| Recall@5 | 48.92% | 62.30% | 58.92% | −3.38 pp |
| AllEvidenceRecall@1 | 13.51% | 37.84% | 27.03% | −10.81 pp |
| AllEvidenceRecall@3 | 37.84% | 51.35% | 37.84% | −13.51 pp |
| AllEvidenceRecall@5 | 43.24% | 54.05% | 51.35% | −2.70 pp |
| MRR@5 | 38.15% | 59.32% | 45.63% | −13.69 pp |

The primary reference is B1. Equal RRF underperforms B1 on every overall metric. At Hit@3 it also falls one sample below B0.

## 10. Category breakdown

Each cell is `Hit@3 / Recall@3 / AllEvidenceRecall@3`.

| Category (n) | B0 BGE-M3 | B1 ColPali | B2 RRF |
|---|---:|---:|---:|
| Single-page (26) | 46.15 / 46.15 / 46.15 | 65.38 / 65.38 / 65.38 | 42.31 / 42.31 / 42.31 |
| Cross-page (11) | 54.55 / 35.45 / 18.18 | 63.64 / 37.73 / 18.18 | 54.55 / 40.00 / 27.27 |
| Text/layout (12) | 66.67 / 57.50 / 50.00 | 83.33 / 78.33 / 75.00 | 58.33 / 53.33 / 50.00 |
| Table (19) | 52.63 / 47.37 / 42.11 | 47.37 / 39.47 / 31.58 | 47.37 / 42.11 / 36.84 |
| Chart/figure (5) | 0.00 / 0.00 / 0.00 | 80.00 / 65.00 / 60.00 | 20.00 / 20.00 / 20.00 |

RRF improves cross-page Recall@3 and AllEvidenceRecall@3 relative to B1, and improves table Recall/AllEvidence at unchanged table Hit@3. Those local gains do not compensate for severe single-page, text/layout, and chart/figure regressions. In particular, RRF fails to retain ColPali's visual advantage: chart Hit@3 falls from 4/5 to 1/5.

## 11. Complementarity capture

At frozen Hit@3, the input partition was 3 BGE-only, 9 ColPali-only, 15 both-hit, and 10 both-miss. RRF captures 0/3 BGE-only successes, retains only 2/9 ColPali-only successes, retains 15/15 both-hit successes, and rescues 0/10 both-miss samples.

Thus fixed equal RRF does not convert the measured complementarity into useful top-3 coverage. Agreement between retrievers is rewarded, but a strong modality-specific page can be demoted when the weaker retriever ranks it poorly.

## 12. Rescue/regression

Relative to B1 Hit@3:

- Rescues: 0
- Regressions: 7
- Net hit gain: −7

Regression sample IDs and their question, gold pages, BGE top-5, ColPali top-5, and RRF top-5 are preserved in `outputs/b2_rescue_regression.json`. The failures include visual and table/text questions where a ColPali top-ranked gold page is pushed below rank 3.

## 13. All-evidence analysis

Relative to B1 AllEvidenceRecall@3, B2 records 1 rescue and 6 regressions, for a net change of −5 fully covered questions. The one rescue is `mmlb-0380-cb75d613f4`, whose two gold pages move into RRF top-3. Cross-page AllEvidenceRecall@3 rises from 18.18% to 27.27%, but overall AllEvidenceRecall@3 falls from 51.35% to 37.84%.

## 14. Union upper-bound diagnostic

| Metric | B1 ColPali | B2 RRF | Diagnostic union |
|---|---:|---:|---:|
| Hit@1 | 51.35% | 37.84% | 56.76% |
| Hit@3 | 64.86% | 45.95% | 72.97% |
| Hit@5 | 70.27% | 64.86% | 78.38% |
| AllEvidence@1 | 37.84% | 27.03% | 43.24% |
| AllEvidence@3 | 51.35% | 37.84% | 62.16% |
| AllEvidence@5 | 54.05% | 51.35% | 62.16% |

The union is not a retriever and is not B2 performance. It shows that complementarity exists, while fixed symmetric rank fusion captures none of its potential at Hit@3 and loses existing ColPali coverage.

## 15. Resource cost

RRF fusion itself is CPU-only: 0.103 ms/query average, 0.463 ms maximum, 5.764 ms total, 30.567 ms ranking-load time, and 0.176 MiB peak Python allocation measured by `tracemalloc`. GPU use for fusion is false.

Ranking regeneration is separate. Query encoding and scoring from frozen embeddings used the RTX 3060: BGE averaged 35.22 ms/query with 1,094.84 MiB peak CUDA allocation; ColPali averaged 64.46 ms/query with 5,705.29 MiB peak allocation. These costs are not attributed to RRF.

## 16. Reproducibility

Implementation commit: `bfd8ce527340b06ed35fd3df261f739e145a124c` on branch `b2-page-rrf`. The manifest pins frozen references, population IDs, artifact hashes, formula, ranking convention, tie rules, depths, metric implementation, and telemetry.

From `b2_page_rrf_test/`, reproduce with:

```powershell
..\b0_bge_m3_test\.venv\Scripts\python.exe scripts\regenerate_bge_full_rankings.py
..\b1_m3docrag_test\.venv\Scripts\python.exe scripts\regenerate_colpali_full_rankings.py
.\.venv\Scripts\python.exe -m b2_rrf.cli fuse
.\.venv\Scripts\python.exe -m b2_rrf.cli evaluate
.\.venv\Scripts\python.exe -m b2_rrf.cli analyze
.\.venv\Scripts\python.exe -m b2_rrf.cli manifest
.\.venv\Scripts\python.exe scripts\verify_acceptance.py
```

## 17. Problems/deviations

- Frozen outputs stored top-5 rather than full rankings. Full rankings were therefore regenerated by query encoding and exact scoring from frozen embeddings, as allowed by the protocol.
- PEFT attempted remote metadata requests even with cached files. B2 resolves the frozen Hugging Face snapshots locally before loading; no model was downloaded or changed.
- ColPali MaxSim has score ties, and `torch.topk` tie order depends on requested `k`. The frozen B1 top-5 was anchored after score/cutoff verification; only the reconstructed tail receives a deterministic page-index tie break.
- The first analysis run correctly failed because full-depth MRR did not match frozen B0/B1 MRR. B2 now explicitly uses their top-5 cutoff; a regression test covers this convention.
- The sample is small (37 QA, 3 PDFs), and category memberships may overlap. Results are diagnostic only.

## 18. Final decision

**RRF_HURTS_COLPALI**

On the audited pilot subset, equal-weight `K=60` page-level RRF materially degrades the stronger ColPali baseline: Hit@3 drops by 18.92 percentage points, with 0 rescues and 7 regressions. The negative result is retained without post-hoc tuning.

The next recommended experiment is a separately preregistered, ColPali-preserving selective fusion or reranking design evaluated on a larger held-out validation population. Its goal should be to invoke BGE only as a rescue signal when retriever disagreement is informative, rather than symmetrically rewarding agreement. This recommendation is not implemented in B2.1.

## 19. STOP confirmation

B2.1 stops after retrieval evaluation and reporting. No Qwen, GPT-4o, weighted RRF, RRF-`k` tuning, B3, adaptive retrieval, `retrieve_more`, agent, or full-benchmark expansion was run or implemented.
