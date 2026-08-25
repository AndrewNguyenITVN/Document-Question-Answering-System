# B3.0 — Evidence-aware Oracle Reader Diagnostic

## 1. Scope

B3.0 is an Oracle reader diagnostic on the frozen 37-answerable-QA, 3-PDF audited pilot subset. Retrieval is perfect by construction: every reader receives audited gold evidence pages. No ColPali, BGE, RRF, OCR, reranker, controller, agent, training, or full-benchmark expansion was run.

## 2. Research question

Does independent question-focused extraction from each gold page, followed by a separate text-only synthesis stage, improve evidence utilization by the frozen Qwen2.5-VL-3B reader compared with fair direct joint reading?

## 3. Frozen references

| Milestone | Commit | Tag |
|---|---|---|
| B0 BGE-M3 | `c282026218f8247effc6e8ad5402834ceffb398b` | `b0-bge-m3-smoke-v1` |
| B1 ColPali/Oracle | `787864290e615482336777d277769c7e06f5edad` | `b1-m3docrag-smoke-v1` |
| B2 equal RRF | `8c02157` | `b2-equal-rrf-negative-v1` |

B3 implementation, prompts, token budgets, tests, and decision rule were committed as `35c8348ab1ea77f27ebf974fe04cc6017f59d0a6` before the first GPU result was observed.

## 4. Audited population

All three systems use the same ordered 37 sample IDs, doc IDs, audited gold pages, answer formats, evidence metadata, page images, and zero-based page convention. There are 26 single-page and 11 cross-page questions, with 53 gold page calls total (1.432 pages/question). Correction registry SHA-256: `9071ee2efe2fa4ebae2893e8a5071743def4e8fb1d80c1cbf16bb4ed2a2b2b30`.

## 5. Direct Oracle reference

Frozen Direct-32 uses Qwen2.5-VL-3B NF4, all gold images in one joint prompt, 512 visual tokens/page (`max_pixels=401408`), deterministic decoding, and 32 output tokens. Historical overall ACC/F1 are 18.66%/21.57%. It is retained as historical context, not the primary control.

## 6. Direct-Control design

Direct-Control reproduces the frozen direct joint-reading prompt, model, quantization, page order, images, image budget, and decoding. Only the preregistered answer budget changes to 64 tokens so it matches Structured synthesis. It writes a new artifact and does not overwrite Direct-32.

## 7. Structured extraction design

Each audited gold page is processed independently with exactly one image. The extractor receives the original question and zero-based page index, and must emit only question-relevant evidence from that page. Calls are sequential. After all pages, parsed evidence is deterministically serialized. The same Qwen checkpoint then receives only text for synthesis; image count is asserted/logged as zero.

## 8. Exact JSON schema

```json
{
  "page_idx": 7,
  "relevant": true,
  "evidence": [
    {
      "text": "25%",
      "relation_to_question": "female employees in new salaried field positions"
    }
  ]
}
```

The parser accepts exact JSON or a single enclosing JSON markdown fence. It validates exact keys, types, non-empty evidence fields, relevance consistency, and page-index equality. Malformed output is preserved with the raw output and parse error; it is never repaired using the gold answer or GPT-4o.

## 9. Extraction prompt/hash

The fixed prompt is `prompts/evidence_extraction.txt`, SHA-256 `b93edd9c7cf151c1e128364a8319ce9a3f85bc1c49d24823b206aa6443f529a5`. Extraction budget is 128 tokens. It contains no sufficiency decision, modality routing, tool call, next query, confidence, agent action, or gold answer.

## 10. Synthesis design

Evidence is represented as ordered page-indexed text. Synthesis receives the original question, allowed answer-format metadata, and extracted evidence only. It may combine list elements or perform evidence-supported arithmetic. It never receives page images or the gold answer.

## 11. Synthesis prompt/hash

The fixed prompt is `prompts/answer_synthesis.txt`, SHA-256 `1a4c249e3e8ff4f1babe41e5c1b3b771d72be821253df6f607d661c1767d1a41`. Synthesis budget is 64 tokens, identical to Direct-Control's final-answer budget.

## 12. Fairness controls

| Control | Status |
|---|---|
| Same 37 sample IDs/order | PASS |
| Same audited gold pages/order | PASS |
| Same Qwen checkpoint | PASS |
| Same NF4 4-bit configuration | PASS |
| Same 512 visual tokens/page | PASS |
| Same deterministic decoding | PASS |
| Same final answer budget (64) | PASS |
| Same GPT-4o snapshot/prompt/config | PASS |
| No CPU parameter offload | PASS (`cuda:0`) |

The independent variable in the primary comparison is therefore joint direct reading versus page-wise structured extraction plus text-only synthesis.

## 13. Overall metrics

| Metric | Frozen Direct-32 | Direct-Control-64 | Structured |
|---|---:|---:|---:|
| ACC | 18.66% | 23.92% | 13.51% |
| F1 | 21.57% | 27.23% | 21.74% |

Primary Structured − Direct-Control deltas are −10.41 percentage points ACC and −5.50 points F1. Structured is only +0.17 F1 points above historical Direct-32 while ACC is −5.14 points; that is not evidence of a structured gain because output budgets differ.

Direct-Control itself improves over Direct-32 by +5.27 ACC and +5.66 F1 points. The 32-token historical output budget was a meaningful confounder and should not remain the main reader baseline.

## 14. Category metrics

Each cell is `ACC / F1`.

| Category (n) | Frozen Direct-32 | Direct-Control | Structured |
|---|---:|---:|---:|
| Single-page (26) | 22.70 / 25.66 | 30.20 / 33.41 | 19.23 / 29.41 |
| Cross-page (11) | 9.09 / 11.11 | 9.09 / 11.11 | 0.00 / 0.00 |
| Text/layout (12) | 40.85 / 44.57 | 57.09 / 59.58 | 16.67 / 26.67 |
| Table (19) | 5.26 / 6.45 | 5.26 / 6.45 | 10.53 / 17.39 |
| Chart/figure (5) | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 |

Structured improves table ACC/F1 locally, but collapses cross-page and text/layout performance. It does not solve chart/figure reading.

## 15. Direct vs Structured comparison

The primary controlled comparison rejects the hypothesis. Sequential extraction reduces visual context pressure but introduces a lossy interface: relevant information must first survive constrained JSON generation and strict parsing, then survive evidence serialization and a second generation. The higher answer precision (55.56%) is caused largely by frequent `Not answerable`; recall falls to 13.51%.

## 16. Rescue/regression analysis

Relative to Direct-Control per-sample MMLongBench scores:

- Rescues: 2 — `mmlb-0373-f607af1fe1`, `mmlb-1081-13ea05fd06`
- Regressions: 6 — `mmlb-0386-5af4bc90fc`, `mmlb-0398-c3013cd546`, `mmlb-0364-618dad6e71`, `mmlb-1080-e7e1038399`, `mmlb-1083-a3bca6b891`, `mmlb-1077-bee6115c0a`
- Net rescue minus regression: −4

Raw predictions, extracted answers, scores, gold pages, evidence metadata, and page evidence JSON are stored in `outputs/b3_structured_rescue_regression.json`.

## 17. Table analysis

There are 19 table-tagged questions. Structured obtains a positive score on 2/19 versus 1/19 for Direct-Control. The automatic literal-component diagnostic finds every gold component in the parsed evidence pool for only 1/19 questions. This suggests most table failures occur during visual extraction or row/column association, before synthesis. The diagnostic is post-hoc and conservative; formatting/paraphrase can cause false negatives, so it does not alter any score.

## 18. Cross-page analysis

There are 11 cross-page questions. Direct-Control has one positive-score sample; Structured has none. Across the 11 samples, only two gold pages were successfully parsed and marked relevant in total, and only one question's complete gold-answer components appear in its evidence pool. Independent reading therefore did not improve multi-page aggregation: the extraction interface discarded too much evidence before synthesis.

## 19. Error taxonomy

Automatic post-hoc taxonomy counts:

| Category | Count |
|---|---:|
| H — JSON/parser failure | 15 |
| D — table visual/association failure | 9 |
| Correct | 5 |
| A/G — extraction failure or ambiguous evidence | 3 |
| F — visual recognition failure | 2 |
| C — incomplete list extraction | 2 |
| B — extraction correct, synthesis wrong | 1 |

There were 24 failed page parses among 53 extraction calls, affecting 15 questions. These labels are deterministic diagnostic heuristics and were generated only after scores were frozen; uncertain cases remain combined/unknown rather than being manually forced into a category.

## 20. Resource comparison

| Phase | Average latency | Max latency | Max CUDA allocated | Max CUDA reserved |
|---|---:|---:|---:|---:|
| Direct-Control/question | 3.334 s | 39.004 s | 15,399 MB | 15,666 MB |
| Extraction/page | 4.795 s | 8.723 s | 2,954 MB | 3,354 MB |
| Extraction/question | 6.868 s | — | — | — |
| Synthesis/question | 0.309 s | 1.216 s | 2,395 MB | 2,624 MB |
| Structured total/question | 7.178 s | 38.045 s | phase-specific above | phase-specific above |

Structured p50/p95 end-to-end latency is 6.108/25.118 seconds. It has no OOM or generation failure, and dramatically lowers per-call CUDA allocation, but is about 2.15× slower on average due to 53 extraction calls plus 37 synthesis calls.

The 15.4/15.7 GB Direct-Control values are CUDA allocator allocated/reserved telemetry under Windows WDDM, not a claim that dedicated VRAM exceeded the RTX 3060's physical 12,288 MiB. No CPU parameter offload occurred.

## 21. Reproducibility

Runtime: Python 3.10.8, torch 2.6.0+cu126, transformers 4.49.0, bitsandbytes 0.45.3, OpenAI SDK 3.3.1, RTX 3060 driver 560.94. GPT evaluator is pinned to `gpt-4o-2024-08-06`, temperature 0, with official prompt SHA-256 `ceff04362f04f4d79fd34df36951da22f46eff07c1caf60e3708161e3f2197b3`. The frozen evaluator records actual model, completion/request identifier, usage, latency, and per-sample score.

From `b3_evidence_reader_test/`:

```powershell
..\b1_m3docrag_test\.venv\Scripts\python.exe -m pip install --no-build-isolation --no-deps -e .
..\b1_m3docrag_test\.venv\Scripts\python.exe -m unittest discover -s tests -v
..\b1_m3docrag_test\.venv\Scripts\python.exe -m b3_reader.cli direct-control
..\b1_m3docrag_test\.venv\Scripts\python.exe -m b3_reader.cli structured
..\b1_m3docrag_test\.venv\Scripts\python.exe -m b3_reader.cli extract-openai direct
..\b1_m3docrag_test\.venv\Scripts\python.exe -m b3_reader.cli extract-openai structured
..\b1_m3docrag_test\.venv\Scripts\python.exe -m b3_reader.cli metrics
..\b1_m3docrag_test\.venv\Scripts\python.exe -m b3_reader.cli analyze
..\b1_m3docrag_test\.venv\Scripts\python.exe -m b3_reader.cli manifest
..\b1_m3docrag_test\.venv\Scripts\python.exe scripts\verify_acceptance.py
```

## 22. Problems/deviations

- Editable installation first attempted build isolation and could not reach PyPI. It was rerun with `--no-build-isolation --no-deps`, using the exact frozen B1 environment; no dependency changed.
- Strict schema generation is unreliable for this 3B reader: 24/53 page outputs failed parsing. Failures were preserved and no selective retry or semantic repair was performed.
- Direct-Control CUDA allocator telemetry exceeds physical dedicated VRAM under WDDM, as also observed in the frozen run. It is reported with the correct allocator field names and caveat.
- Table/component coverage and error taxonomy are post-hoc automatic diagnostics, not manually verified ground truth and not inputs to scores or prompt changes.

## 23. Limitations

This population contains only 37 answerable QA from 3 PDFs and has already been used repeatedly for development. Results are diagnostic only and do not establish performance on MMLongBench-Doc. The experiment tests one strict JSON decomposition; it does not prove that every possible structured reader design must fail. Post-hoc prompt repair on this population would, however, invalidate a controlled thesis claim.

## 24. Final decision

**STRUCTURED_READER_HURTS_ORACLE**

On the audited pilot subset, Structured loses 5.50 F1 points and 10.41 ACC points versus the fair Direct-Control, with 2 rescues and 6 regressions. Extraction/parser losses outweigh the reduced visual-context pressure.

## 25. Next recommendation

Freeze Direct-Control-64 as the reader baseline. Do not adopt the current structured JSON reader in the later adaptive system. The next milestone should build a larger held-out retrieval validation population and evaluate non-destructive fixed expansion baselines before designing a controller. If evidence extraction is revisited, its prompt/schema must be developed on a different document-disjoint development set, never tuned on these 37 samples and reused as validation.

## 26. STOP confirmation

B3.0 stops here. No B3.1/B3.2, retrieval, fixed expansion, adaptive controller, `retrieve_more`, or agent was implemented.
