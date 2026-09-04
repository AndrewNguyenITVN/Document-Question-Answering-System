# A3-V2-IND — Independent Structure-Aware Evidence Reranking

STATUS = PREREGISTERED_BEFORE_MODEL_RESULTS

QUALITY_RESEARCH = LAST_PLANNED_MILESTONE

## Scientific question

On a genuinely unseen document population, does frozen A3-V2 structure-aware span construction plus `BAAI/bge-reranker-v2-m3` and fixed 1,024-token packing improve downstream QA over frozen A3 while preserving exactly one Qwen generation call per query?

## Immutable lineage

- Start tag: `a3-v2-structure-rerank-smoke-v1`.
- Start commit: `5ce7931da74f396ec36a2897a48d7e231f183d68`.
- Branch: `a3-v2-independent-confirmation`.
- Historical scientific baseline A0 remains ColPali C3 -> Qwen3-VL-8B-Instruct NF4 -> one call.
- Historical Hybrid A3 remains directional-only.
- OCR, ROI, C4/C5 expansion, equal/sparse RRF, BGE multi-vector, selectors/SLEUTH, P1/P2/S3, structured JSON/two-call reasoning, and Qwen fine-tuning remain closed.

## Independent dataset and split policy

The only eligible local candidate is the pinned public SciEGQA benchmark snapshot `Yuwh07/SciEGQA-Bench@9bdca77be633cc3259d7e3739d35b38ab00bf5d9`, previously acquisition-audited at commit `2e007c89660bdda3b3aeff0331650fcc91067c9c`. That prior milestone ran zero A0/A3/Qwen scientific calls, zero external evaluator calls, and calculated no quality metric.

Before any model result, `prepare_population.py` must extend independence checks against MMLongBench-Doc V1 and the locally exposed QASPER corpus using PDF SHA-256, stable arXiv/source IDs, normalized title, normalized full-text fingerprint, exact normalized questions, and a conservative practical near-duplicate diagnostic based on normalized-title token overlap and bottom-k word-shingle sketches. Any confirmed or unresolved candidate-document overlap is excluded at document level. If fewer than 30 eligible documents or 230 eligible QA remain, stop as `NO_INDEPENDENT_POPULATION_AVAILABLE`.

Fixed seed: `20260904`.

- Within each of the eight SciEGQA categories, order eligible documents by SHA-256 of `20260904|doc|category|doc_name`.
- Assign the first two documents in each category to DEV and all remaining documents to TEST.
- Within each document, order QA by SHA-256 of `20260904|qa|category|doc_name|source_index|normalized_question`.
- Retain exactly five QA per selected document.
- Expected, subject only to fail-closed overlap exclusions: DEV = 80 QA / 16 documents; TEST = 320 QA / 64 documents.
- Manifests contain questions and identities but no answer, evidence page, bbox, or prior outcome.
- TEST gold remains unavailable to retrieval/generation code until the relevant raw output is locked and committed.

No gold-based filtering, baseline-failure selection, or favorable-category selection is allowed.

## Frozen candidate generator and comparator

For this new corpus, run the already frozen algorithms without using gold:

- BGE-M3: `BAAI/bge-m3`, revision `5617a9f61b028005a4858fdac845db406aefb181`, page-local 512-token chunks with 64-token overlap, dense cosine ranking, top 20.
- ColPali: `vidore/colpaligemma-3b-pt-448-base@30ab955d073de4a91dc5a288e8c97226647e3e5a` plus `vidore/colpali-v1.2@6e6cf48566f6bb8eb429a4bf90f39006d703317`, 144 DPI, official MaxSim, top three pages in score order.
- D0 / frozen A3 text: top three dense BGE chunks, historical exact deduplication and fixed Qwen content-token cap 1,024.

## DEV mechanistic ablation

DEV is retrieval-only and compares exactly:

- D0 `A3_FROZEN`: flat BGE chunks, dense ranking, frozen A3 packing.
- D1 `SPAN_BGE`: deterministic structure-aware spans, dense/BGE-derived ranking, no cross-encoder, at most 1,024 tokens.
- D2 `FLAT_CE`: exact flat candidate chunks, cross-encoder reranking, at most 1,024 tokens.
- D3 `SPAN_CE`: exact smoke A3-V2 structure-aware spans, cross-encoder reranking, deterministic deduplication, at most 1,024 tokens.

DEV may diagnose mechanism and implementation bugs only. No model, threshold, top-k, token budget, or heuristic may change after seeing DEV metrics. Any real implementation bug must be documented and DEV rerun before freeze.

## Frozen A3-V2 design

- Candidate source: frozen BGE-M3 dense top 20.
- Span rules: blank-line blocks; fixed heading/paragraph/table-like/list/caption surface classification; heading gap 400 chars; caption gap 250 chars; long-block limit 1,800 chars; candidate-centered side context 240 chars; at most four blocks per source chunk; exact frozen chunk fallback.
- Cross-encoder: `BAAI/bge-reranker-v2-m3@953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e`, no fine-tuning, `(question, span)`, pair max length 512, batch 8, CUDA FP16 when available.
- Sort: CE score descending, dense score descending, dense rank ascending, page ascending, character start ascending, span ID ascending.
- Packing tokenizer: Qwen3-VL-8B-Instruct revision `0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`.
- Exact and same-page strong-near deduplication: word-set Jaccard >= 0.90 or containment >= 0.90.
- Fixed content budget <= 1,024 tokens; deterministic final-span prefix truncation.

## Sealed TEST retrieval and gate

After DEV, code/config hashes are frozen in `A3_V2_FINAL_CONFIG.json` and committed with `TEST_RUN_AUTHORIZATION_LOCK.md`. TEST compares R0 frozen A3 text and R1 frozen SPAN_CE, plus each union with frozen C3.

Proceed to QA only if all hold:

1. C3-union EvidenceRecall delta >= +2.0 percentage points.
2. C3-union AllEvidenceRecall delta >= +2.0 percentage points.
3. C3-union EvidenceHit delta >= -0.5 percentage points.
4. C3-union EvidenceHit rescues > regressions.
5. Every manifest/hash/implementation check passes.
6. No protocol violation occurred.

Failure yields `INDEPENDENT_RETRIEVAL_GATE_FAIL` and no QA.

## QA Stage 2

Only after retrieval PASS, compare exactly:

- A0: frozen C3 images -> frozen Qwen3 -> one call.
- A3: same C3 images + frozen A3 text <=1,024 tokens -> same Qwen3 -> one call.
- A3-V2: same C3 images + frozen SPAN_CE text <=1,024 tokens -> same Qwen3 -> one call.

Qwen revision, NF4 double quantization, BF16 compute, SDPA, image preprocessing, C3 order, answer prompt, deterministic decoding, batch one, and `max_new_tokens=64` are identical. A3 and A3-V2 differ only in retrieved text. No second call, agent, OCR, selector, or prompt change.

Raw answers and telemetry for all arms must be hashed and committed before any answer scoring. Retry is allowed only for infrastructure failure with identical input/config and every retry logged.

## Answer metrics and evaluator firewall

Primary endpoint requested for this thesis milestone: deterministic normalized token F1, A3-V2 versus A3, using maximum F1 over provided SciEGQA reference-answer strings. Secondary local metrics are normalized exact match, A3-V2 versus A0, latency, memory, and paired transitions. These local metrics are explicitly not the official SciEGQA LLM-judged accuracy.

SciEGQA's official evaluator is external and LLM-based. No external evaluator is authorized by this preregistration. Before any external call, stop and report the exact payload count, fields, model, temperature, purpose, and retry policy for explicit consent.

Statistical analysis: 10,000-draw paired bootstrap, 10,000-draw document-cluster bootstrap, and McNemar for exact-match correctness. Fixed analysis seed: `20260904`.

## Scientific labels

- `INDEPENDENT_A3_V2_CONFIRMED`: A3-V2 F1 > A3, delta >= +1.5 pp, paired and document-cluster 95% CIs both exclude zero positively, no serious exact-match regression, and no protocol failure.
- `INDEPENDENT_A3_V2_DIRECTIONAL`: F1 delta > 0 but delta < +1.5 pp and/or either CI crosses zero.
- `INDEPENDENT_A3_V2_FAIL`: F1 delta <= 0, material regression, or retrieval gain does not convert to QA benefit.
- `TECHNICAL_FAIL_CLOSED`: technical/protocol failure.
- `NO_INDEPENDENT_POPULATION_AVAILABLE`: independence cannot be established.

Deployment is reported separately as `DEPLOYMENT_PASS`, `DEPLOYMENT_FAIL`, or `DEPLOYMENT_NOT_EVALUATED`.

After the final decision, `QUALITY_RESEARCH = STOP` regardless of outcome. No A3-V3/A3-V4 or TEST tuning is permitted.
