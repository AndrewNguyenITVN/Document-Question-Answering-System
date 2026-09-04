# FINAL-MMLONGBENCH-A3V2-ROBUSTNESS-DEPLOYMENT — Preregistration

STATUS = PREREGISTERED_BEFORE_NEW_MODEL_OUTPUT

QUALITY_RESEARCH = STOP

DATASET_STATUS = REUSED_EXPOSED

RESULT_SCOPE = POST_CONFIRMATORY_RETROSPECTIVE_FULL_CORPUS_ROBUSTNESS

METHOD = FROZEN_A3_V2

NO_POST_HOC_TUNING = TRUE

## Purpose

This is a finalization and deployment-robustness milestone. It asks whether the already independently confirmed A3-V2 method remains operational over the complete, previously exposed MMLongBench-Doc V1 population and whether it can run reliably on the current NVIDIA RTX 3060 12 GB machine. It is not a new confirmatory quality experiment and cannot alter the scientific state `INDEPENDENT_A3_V2_CONFIRMED`.

No quality optimization, model selection, prompt selection, token-budget tuning, span-policy tuning, reranker replacement, routing, OCR, ROI, C4/C5 expansion, quantization change, fine-tuning, or post-hoc exclusion is permitted.

## Immutable starting point

- Starting branch: `a3-v2-independent-confirmation`.
- Starting commit and dereferenced tag: `cdb3e9c547a15c46584b84cbb00a5c3f5a9a51c7`.
- Starting tag: `a3-v2-independent-confirmed-v1`.
- New branch: `final-mmlongbench-a3v2-robustness-deployment`.
- Independent scientific result: `INDEPENDENT_A3_V2_CONFIRMED`.
- Deployment state at entry: `DEPLOYMENT_NOT_EVALUATED`.

Frozen implementation identities:

- `a3_v2_independent_confirmation/run_retrieval.py`: `618ee94c1306ff2e9e35b6f8dbd7b92ea2e764aafc9e16a0b2eb628f5bac2f06`.
- `a3_v2_independent_confirmation/evaluate_retrieval.py`: `f4c6ce72a0ba4a052f66ee39c376337a221365157677e13c003923561e6c83e5`.
- `a3_v2_structure_rerank_smoke/run_smoke.py`: `c3c0379dcc644018a6c6433e04df613f404667c2da26c0d66c1b31d3e5c668c3`.
- `hybrid_v1_p1/core.py`: `b38a2c34da848e4a1570ccaf8c70df76540122d658dd74b400812919b9f786ae`.
- `a3_v2_independent_confirmation/run_qa.py`: `931d52be0cd47b0edf80bdb35aeb25f9428d967fb4f2ca79c14d190328416a54`.

The MMLongBench population adapter must import and call the frozen span construction, exact-span merge, span packing, cross-encoder scoring, message construction, and Qwen answer functions. It may adapt only file paths, manifest schemas, checkpointing, and telemetry. It may not reimplement or change the scientific operations.

## Frozen models and inference

- BGE candidates: `BAAI/bge-m3@5617a9f61b028005a4858fdac845db406aefb181`, dense top 20 from the locked page-local 512-token/64-overlap cache.
- Cross-encoder: `BAAI/bge-reranker-v2-m3@953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e`, pair max length 512, batch 8, CUDA FP16.
- Reader: `Qwen/Qwen3-VL-8B-Instruct@0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`, NF4, double quantization, BF16 compute, SDPA, min/max pixels 200704/401408, batch 1, deterministic decoding, `max_new_tokens=64`, exactly one generation call/query.
- Visual input: exact locked ColPali C3 page images and ordering from `bfull_c3_full_v1/outputs/bfull_c3_page_inputs.jsonl`; no ColPali rerun.
- Text packing: frozen structure-aware spans, exact and strong-near deduplication, deterministic final-span prefix truncation, at most 1,024 Qwen content tokens.
- Prompt tail: `Answer the question briefly using only the retrieved pages. If the answer is absent, say Not answerable.\nQuestion: {question}`.

### Frozen metadata defect

The independent A3-V2 config records the ColPali adapter revision as the 39-character string `6e6cf48566f6bb8eb429a4bf90f39006d703317`. The available historical snapshot has the 40-character identity `6e6cf48566f6fbb8eb429a4bf90f39006d703317`. This milestone does not resolve the typo by rerunning or substituting ColPali. It reuses the exact locked C3 input artifact with SHA-256 `d8c8688f878d842568e6102a2fe4cd115c54406434195e1b28a03461bb468389`, so this metadata defect is outside the new execution path and must remain disclosed in final reporting.

## Population lock

Use exactly `mayubo2333/MMLongBench-Doc` V1 at revision `2ff6aa9237fc777b6627dc57a486e9225ac5fb86`:

- 1,091 QA;
- 135 PDFs;
- 847 answerable;
- 244 unanswerable;
- `samples.json` SHA-256: `764560ad7757d20e5d6cc1662cccc23cf6e1f83b4585d027bb335b3a007b4876`;
- PDF aggregate SHA-256: `46452b3f7930ec18456a097d9efa1b8e30104cccbaa8dd6fc13f7aef58dc8a34`;
- population manifest SHA-256: `897a5d0ba1590121726d362c1f9d83d9cb29e5d804e53274aa3643020d022409`;
- sample-order SHA-256: `0715f30686b23b24a58b2aafa17dc11ed9497bbab96c0d6f97ab4568df219208`.

No row, document, hard sample, token-ceiling case, category, evidence annotation, question, or reference may be added, removed, repaired, or substituted.

## Reused historical comparators

A0 and A3 are not regenerated for the full 1,091 population.

- A0 raw SHA-256: `da698a5778699fc38758dc10cdef415cb1beec943f55a613c3754687c52f6f76`.
- A0 evaluated SHA-256: `308ac58b7acddd4f470706d40eebc960090a16d0a63974eb47c613dbe121d64b`.
- A3 raw SHA-256: `927817fa1d4e63c6dcddb517ede62e59375a1e21c96dd3961a87eebadd39437e`.
- A3 evaluated SHA-256: `0025b45f18656764732923769fce706689dad8a15e4c5757e2b0d46c93fa7967`.

They may be used only after row identity, order, raw hash, evaluated hash, evaluator identity, and population identity pass exact verification.

## Phase 1: frozen retrieval

For every one of the 1,091 rows, reuse the exact dense BGE ranking and exact C3 input, construct spans from the first 20 dense candidates, cross-encoder rerank, deduplicate, and pack at most 1,024 tokens. Save per-span provenance and retrieval/reranking telemetry without loading gold evidence.

Raw retrieval must contain exactly 1,091 unique sample IDs, be hashed, locked, and committed before any retrieval evaluation loads evidence labels. Retrieval quality is descriptive robustness only; there is no new gate.

After the raw retrieval commit, report text-only and C3-union EvidenceHit, EvidenceRecall, and AllEvidenceRecall on the historically valid evidence-labeled answerable subset, together with packing, duplication, page coverage, latency, and memory telemetry. Comparisons against frozen A3 are retrospective.

## Phase 2: frozen A3-V2 generation

Generate exactly one new A3-V2 answer for each of the 1,091 rows. Checkpoint only after successful rows. Existing valid rows may be resumed but never regenerated. Retry is allowed only after an objectively logged process, filesystem, or CUDA infrastructure failure and must reuse identical input and configuration. Quality inspection and reference-answer access are forbidden during generation.

Record sample/document identity, non-gold category and answerability metadata, C3 pages, packed tokens/spans/pages, reranking latency, Qwen generation latency, total latency, generated tokens, exact 64-token ceiling status, available finish information, CUDA allocated/reserved, and failure/retry fields.

The completed raw output must have 1,091 unique rows, no missing or duplicate rows, zero quality retries, and matching config/population hashes. It must be hashed, locked, and committed before answer evaluation.

## External-evaluator firewall

The historical official evaluator is `gpt-4o-2024-08-06`, temperature 0, prompt SHA-256 `ceff04362f04f4d79fd34df36951da22f46eff07c1caf60e3708161e3f2197b3`, score function SHA-256 `a6bcf5d6f2a8e8ecfb6b30a0cfb15fb08d670ac0797eab304281202e9845ae5e`, and at most five identical transport attempts per unique payload.

This preregistration does not authorize any external request. After the A3-V2 raw lock commit, execution must stop before the first external call and report the exact payload count, fields, model, evaluator prompt/hash, temperature, retry policy, transmitted reference/document fields, and maximum request count. Quality evaluation proceeds only after new explicit user consent.

## Hardware validation

Record OS, CPU, RAM, GPU, VRAM, driver, CUDA runtime, Python, PyTorch, transformers, bitsandbytes, and attention configuration.

Create a deterministic 100-QA engineering subset with fixed seed `20260904`, stratified without reference answers or model outcomes across answerability and the frozen historical subgroup tags. Save and commit its manifest before benchmarking.

Engineering-only measurements:

1. Warm sequential single-request benchmark of A0, A3, and A3-V2 on the 100 rows. Regenerated outputs are not quality-scored.
2. At least five clean A3-V2 cold starts, measuring load and time to first answer.
3. At least 200 sequential A3-V2 requests, with memory snapshots every 10 requests and no answer scoring.
4. Explicit reranker-to-Qwen sequential memory handoff.
5. Required concurrency 1 validation, followed by a fail-safe concurrency 2 probe on 10 deterministic engineering rows. Stop that probe immediately on OOM, allocator failure, corrupted generation, or severe thrashing. Do not test concurrency 4.

Hardware results may not change any scientific input, model, quantization, prompt, span rule, token cap, or output cap.

## Deployment decision

Select exactly one, based only on engineering behavior:

- `DEPLOYMENT_PASS_SINGLE_REQUEST`;
- `DEPLOYMENT_PASS_WITH_CONSTRAINTS`;
- `DEPLOYMENT_FAIL`.

Slower latency alone is a reported tradeoff and does not imply failure. Normal concurrency-1 OOM, progressive memory growth, repeat crashes, or a need to change the frozen architecture implies failure. Stable sequential operation with narrow VRAM or unsupported concurrency 2 implies pass with constraints.

## Final interpretation

All MMLongBench quality and significance results must be labeled `POST_CONFIRMATORY_RETROSPECTIVE_FULL_CORPUS_ROBUSTNESS` and `RETROSPECTIVE_ROBUSTNESS_ANALYSIS_ON_REUSED_POPULATION`. They are never independent confirmation.

Final state after completion:

- independent SciEGQA evidence remains unchanged;
- `QUALITY_RESEARCH = STOP`;
- `FINALIZATION = COMPLETE`;
- no A3-V3.
