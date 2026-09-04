# A3-V2 Structure-Aware Span + Cross-Encoder Rerank Smoke Preregistration

STATUS = EXPLORATORY_SMOKE_ONLY

POPULATION = REUSED / EXPOSED

NO_NEW_SCIENTIFIC_CLAIM

This milestone is a small retrieval-only diagnostic. It does not modify frozen A0, frozen A3, Hybrid-V1, Hybrid-V2, or any prior LOCKED/TAGGED/STOP decision. It cannot create a confirmatory or deployment claim.

## Question

Does deterministic structure-aware evidence span construction followed by an unfine-tuned cross-encoder produce enough fixed-budget C3-union retrieval signal to justify a later independent A3-V2 milestone?

## Lineage and firewalls

- Starting locked HEAD: eb0e7b16b73011230ab7ba4d98fac2bde32860c8.
- Starting tag: hybrid-v2-text-p1e-ocr-rank-pre-headroom-audit-v1.
- Branch: a3-v2-structure-rerank-smoke.
- No Qwen3 generation, OpenAI/GPT/API/evaluator call, ColPali rerun, BGE retrieval rerun, OCR, PDF render, RRF, sparse retrieval, multi-vector scoring, fine-tuning, query rewrite, learned selector, or gold-conditioned runtime feature.
- Gold evidence labels are prohibited during population selection, span creation, reranking, and packing. They may be loaded only by the post-raw-lock offline evaluation command.
- Existing user/untracked workspace files are outside scope and must not be committed.

## Frozen inputs

- Audited identity: 838 answerable MMLongBench-Doc V1 samples from Hybrid-V2 P0.
- Exact dense top-20 candidates: hybrid_v2_text_p1c/outputs/hybrid_v2_text_p1c_candidate_manifest.json, SHA-256 62fd53ca302fbaf77260e0bee1dda8fef887b31f6db57b31830efc1cd4bdea33.
- Frozen A3 preparation: hybrid_v1_p1/outputs/hybrid_v1_prepared_evidence.jsonl, SHA-256 0520083b7ff3552c3b81800b5e303e25d73be8f0df053865818df68828a0b6d9.
- Frozen C3 pages: bfull_c3_full_v1/outputs/bfull_c3_page_inputs.jsonl, SHA-256 d8c8688f878d842568e6102a2fe4cd115c54406434195e1b28a03461bb468389.
- Evaluation-only labels: hybrid_v2_text_p0/outputs/hybrid_v2_text_p0_audited_population.json, SHA-256 72740fce0ee9355d91f5d4227b899b84f6b1ebeb03a8dbbfa756c777a7105b3b.
- Frozen samples: b1_m3docrag_test/data/MMLongBench-Doc/samples.json, SHA-256 764560ad7757d20e5d6cc1662cccc23cf6e1f83b4585d027bb335b3a007b4876.
- Existing BGE-M3 chunk/native-text caches are reused and fingerprinted in config_manifest.json.

## Population

- Target n = 120, seed 20260904.
- Source rows are the 838 candidate-manifest rows, which contain no gold labels.
- Group by doc_id and order documents by SHA-256 of 20260904|doc|doc_id.
- Select the first 120 documents.
- Within each selected document, take the row with smallest SHA-256 of 20260904|sample|sample_id.
- Result must be exactly 120 QA from 120 distinct documents.
- No answer correctness, gold hit/miss, failure taxonomy, evidence pages, A0/A3 answers, or evaluator output participates in selection.

## Comparator: A3_TEXT_FROZEN

- Reuse frozen independent BGE-M3 ranking and frozen A3 accepted text evidence.
- Do not change chunking, scores, deduplication, packing, tokenizer, maximum three chunks, or the 1,024 Qwen content-token cap.
- Read comparator evidence from the frozen prepared-evidence artifact; do not regenerate it.

## Candidate: A3_V2_RERANK

### Candidate pool

- Use only spans originating from the exact frozen dense top-20 chunks for each selected query.
- Do not inject a new page or chunk.
- Documents with fewer than 20 frozen candidates use all available candidates.

### Structure-aware spans

- Recover candidate character windows from frozen native page text with the frozen BGE-M3 fast tokenizer and frozen content_token_start/end.
- Split source text deterministically at blank-line block boundaries.
- Use fixed surface rules only to label heading, paragraph, table-like, list, or caption blocks.
- A short immediately preceding heading may be attached to paragraph/table/list content when the source gap is at most 400 characters.
- A caption may attach the immediately following block when the source gap is at most 250 characters.
- Blocks longer than 1,800 characters are clipped around candidate overlap with at most 240 source characters of side context.
- Retain at most four blocks per frozen candidate: greatest overlap first, then restore source order.
- If offset mapping or intersection is unavailable, fall back to the exact frozen chunk text as plain_paragraph.
- Merge exact duplicate spans from overlapping chunks while preserving all source chunk IDs and ranks.
- No VLM, OCR, semantic parser, gold label, answer string, or evidence label.

Each span records document ID, zero/one-based page, source chunk IDs, BGE ranks/scores, character offsets when available, span type, and raw source text.

### Cross-encoder

- Model: BAAI/bge-reranker-v2-m3.
- Local snapshot/revision: 953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e.
- No fine-tuning.
- Input: exactly (raw benchmark question, candidate span).
- Pair max length 512, batch size 8, inference mode, CUDA FP16 when available and CPU FP32 otherwise.
- Score: single sequence-classification logit.
- Sort: reranker score descending, frozen dense score descending, frozen dense rank ascending, page ascending, character start ascending, span ID ascending.

### Fixed-budget packing

- Tokenizer: frozen Qwen3-VL-8B-Instruct revision 0c351dd01ed87e9c1b53cbc748cba10e6187ff3b.
- MAX_TEXT_TOKENS = 1024; it may not increase.
- Traverse reranked spans in order.
- Remove exact normalized-text duplicates.
- Remove strong same-page near duplicates when word-set Jaccard is at least 0.90, or normalized-text containment covers at least 90% of the longer text.
- Pack complete spans while budget remains. If the next nonduplicate span exceeds the remaining budget, retain its deterministic tokenizer prefix.
- No learned selector, LLM stage, or span-count limit beyond the token budget.

## Lifecycle

1. Commit this preregistration, code, population_manifest.json, and config_manifest.json before scoring.
2. Run span construction/reranking/packing without loading gold labels.
3. Write raw_rerank_results.jsonl and A3_V2_STRUCTURE_RERANK_RAW_LOCK.json.
4. Commit raw output and raw lock before metric calculation.
5. Only then load gold evidence labels for offline retrieval evaluation.
6. Write metrics, diagnostics, report, result lock, and acceptance in a separate commit.
7. Never run Qwen3 or an external evaluator in this milestone.

## Metrics

For A3_TEXT_FROZEN and A3_V2_RERANK:

- Text EvidenceHit, EvidenceRecall, AllEvidenceRecall.
- Frozen C3-union EvidenceHit, EvidenceRecall, AllEvidenceRecall.
- Absolute candidate-minus-baseline deltas.
- Paired EvidenceHit rescues, regressions, and net rescues for text-only and C3-union.
- Changed packed-evidence count.
- Mean/P50/P95 packed content tokens.
- Mean/P95 span-build, reranker scoring, packing, and total query-side latency.
- Model load time and CUDA/CPU memory when available.

Frozen diagnostics, never used for tuning:

- Baseline text miss to V2 text hit.
- Baseline text hit to V2 text miss.
- Baseline C3-union miss to V2 union hit.
- C3 hit-but-incomplete to V2 union complete.
- Representative failures selected deterministically by category then sample ID.

## Exploratory decision heuristic

This routes only whether to propose later independent work; it is not a scientific acceptance gate.

STRONG_SIGNAL_OPEN_INDEPENDENT_A3_V2_MILESTONE requires all:

1. Union Hit delta at least +0.015, or union Recall delta at least +0.020, or union AllEvidenceRecall delta at least +0.020.
2. Union EvidenceHit rescues exceed regressions by at least two samples.
3. No union metric delta is below -0.010.
4. Mean total query-side candidate latency is at most 1,000 ms and P95 at most 2,000 ms after model load.

NO_SIGNAL_STOP_A3_V2 applies if any:

- all three union deltas are nonpositive;
- union Hit regressions are at least rescues and neither union Recall nor AllEvidenceRecall improves by 0.020;
- union AllEvidenceRecall decreases by more than 0.010;
- mean total query-side candidate latency exceeds 3,000 ms.

All other completed outcomes are WEAK_SIGNAL_STOP_A3_V2. Any broken identity, forbidden call, missing raw lock, budget violation, model failure, or incomplete population is TECHNICAL_FAIL_CLOSED.

If strong, the only allowed next action is to report and propose an independent milestone. No QA generation may begin automatically. If weak/no-signal, stop this branch and retain frozen A0/A3 unchanged.

