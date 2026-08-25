# V1.1/V1.2 validation-150 retrieval report

## Outcome

B1 ColPali is the strongest frozen retriever on validation-150. Equal-weight RRF does not improve it; the negative pilot result reproduces on the document-disjoint validation population.

| System | Hit@1 | Hit@3 | Hit@5 | Recall@3 | AllEvidenceRecall@3 | MRR@5 |
|---|---:|---:|---:|---:|---:|---:|
| B0 BGE-M3 | 34.00% | 47.33% | 56.00% | 39.51% | 34.00% | 42.00% |
| B1 ColPali | 58.67% | 79.33% | 86.67% | 66.56% | 57.33% | 69.84% |
| B2 equal RRF | 48.67% | 68.67% | 74.00% | 57.58% | 48.67% | 58.87% |

Primary delta B2-B1 at Hit@3: **-10.67 percentage points**.

## Category results at Hit@3

Categories overlap and therefore must not be summed.

| Category (n) | B0 | B1 | B2 | B2-B1 |
|---|---:|---:|---:|---:|
| single_page (81) | 46.91% | 81.48% | 69.14% | -12.35 pp |
| cross_page (69) | 47.83% | 76.81% | 68.12% | -8.70 pp |
| text_layout (71) | 54.93% | 85.92% | 71.83% | -14.08 pp |
| table (35) | 42.86% | 77.14% | 65.71% | -11.43 pp |
| chart_figure (93) | 44.09% | 78.49% | 67.74% | -10.75 pp |

## V1.2 complementarity

| Cutoff | Both hit | BGE only | ColPali only | Both miss | Oracle union hit |
|---|---:|---:|---:|---:|---:|
| @1 | 38 | 13 | 50 | 49 | 67.33% |
| @3 | 61 | 10 | 58 | 21 | 86.00% |
| @5 | 77 | 7 | 53 | 13 | 91.33% |

At @3, BGE contributes 10 unique hits, but ColPali contributes 58. The 86.00% oracle union shows exploitable complementarity; equal RRF fails because it treats the weaker signal as equally reliable.

## B2 rescue/regression against B1 at Hit@3

- Rescue: 6
- Regression: 22
- Net gain: -16
- Paired bootstrap delta 95% CI: [-17.33%, -4.00%]
- Exact McNemar two-sided p: 0.003719

The interval excludes zero and McNemar rejects equal discordant outcomes: the degradation is not just a few accidental transitions.

## Post-hoc text-availability diagnostic

This diagnostic was added after the preregistered analysis and is descriptive only. 'No extractable text' means PyMuPDF produced zero BGE chunks; no OCR was introduced.

- No-extractable-text: 55 QA across 11 PDFs.
- Text-bearing: 95 QA across 18 PDFs.

- no_extractable_text: Hit@3 B0 10.91%, B1 90.91%, B2 60.00%.
- text_bearing: Hit@3 B0 68.42%, B1 72.63%, B2 73.68%.

## Resources

- B0 query average: 24.34 ms; peak VRAM 1095.15 MB.
- B1 query average: 45.16 ms; peak VRAM 5862.00 MB.
- B1 indexing peak VRAM: 6546.00 MB; batch size 1.
- B2 fusion is CPU-only and uses no learned parameters.

## Acceptance and interpretation

All 150 sample IDs match in the same order; each B0/B1/B2 ranking covers every zero-based page of its closed document. Only audited gold pages were scored. No Qwen, GPT-4o, OCR, reranker, or agent was run.

Decision: **RRF_HURTS_COLPALI**. Freeze B1 ColPali as the retrieval baseline. Do not use equal-weight RRF as the thesis contribution. The next justified direction is selective/adaptive rescue: preserve ColPali by default and invoke BGE only when a predeclared confidence or evidence-sufficiency gate predicts benefit.

## Limitations

- This is retrieval-only; it does not measure downstream answer ACC/F1.
- The validation population is audited and document-disjoint from the pilot, but remains 150/1,091 QA.
- Category memberships overlap.
- The text-availability split is post-hoc and must not be presented as preregistered evidence.
- For PDFs with zero extractable text, B0 deterministically appends all pages by page index with a sentinel score; this is a defined failure mode, not useful retrieval.
