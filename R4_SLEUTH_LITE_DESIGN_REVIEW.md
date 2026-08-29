# R4-PRE — SLEUTH-Lite Feasibility and Experiment Design Review

**Review date:** 2026-08-29  
**Scope:** design review only; no R4 inference, evaluator call, implementation, deployment change, or historical-result modification  
**Repository state reviewed:** branch `r3c-minimal-quality-upgrade-shootout`, HEAD `204b2f4dc11b45acc2dff3097eb799c89028cbfc`  
**Final recommendation:** `GO_R4_WITH_MODIFICATIONS`

The modifications are mandatory:

1. Add a direct persisted-C5 + Qwen3 arm. **DIRECT QWEN3-C5 CONTROL IS MISSING.**
2. Use a two-call, non-iterative design only: one C5 screen/refinement call and one final-answer call.
3. Use selected images plus bounded, source-linked clues; do not use clue-only compression.
4. Pass a separate hardware/format technical gate before any final150 generation.
5. Treat the exact final150 experiment as exploratory because the population has already been repeatedly analyzed.

## 1. Current project status

| Milestone | Verified state | Main result / implication |
|---|---|---|
| Historical B1 | Frozen ColPali top-3 + Qwen2.5-VL-3B baseline | On its separate 37-answerable audited population: 15.95 ACC / 19.35 F1. This population/model is not directly comparable with current final150 Qwen3 results. |
| R1 C3 | Frozen safe baseline: persisted ColPali C3 -> Qwen3-VL-8B NF4, one call | 30.33 ACC / 37.29 F1. |
| R1 C4 | Same Qwen3 configuration, four pages | 30.48 ACC / 35.72 F1: approximately +0.15 ACC but -1.57 F1 percentage points versus C3. |
| R2 gold-page Oracle | Qwen3 with audited gold pages | 35.96 ACC / 39.95 F1; +5.63 ACC / +2.66 F1 points versus real C3, while 95/150 samples remained score-zero. |
| R3B-A | Gold pages + two AUTO-ROI images | 39.29 ACC / 43.33 F1; +3.33 ACC / +3.38 F1 points versus gold-page Oracle, but paired intervals crossed zero; locked decision `AUTO_ROI_WEAK_SIGNAL`. |
| R3C | Minimal-upgrade shootout preparation | `FAIL_CLOSED_BEFORE_FINAL150`; `SHOOTOUT_INCOMPLETE`; 0 final150 scientific Qwen outputs, 0 evaluator calls, 0 scientific scores. Prepared 329 persisted real-C3 pages, a real-C3 region cache, and exactly one ROI for 150/150 queries. |

The historical states and locks were not modified. Primary local evidence includes:

- `qwen3_reader_upgrade/outputs/QWEN3_READER_UPGRADE_RESULTS_LOCK.json`
- `qwen3_r2_bottleneck_analysis/outputs/QWEN3_R2_MAIN_RESULTS_LOCK.json`
- `qwen3_r3b_auto_roi_evaluation/outputs/R3B_A_MAIN_RESULTS_LOCK.json`
- `qwen3_r3c_minimal_quality_upgrade/outputs/R3C_FAILURE_EVIDENCE_LOCK.json`

## 2. Existing empirical evidence

### 2.1 Retrieval coverage versus QA

| Condition | Population/model | Pages | Retrieval Hit | Retrieval Recall | All-evidence | ACC | F1 | Interpretation |
|---|---|---:|---:|---:|---:|---:|---:|---|
| B1 historical | Separate audited 37, Qwen2.5-VL-3B | 3 | Hit@3 64.86 | not comparable | not comparable | 15.95 | 19.35 | Historical motivation for a stronger reader; not a current control. |
| C3 old reader | final150, Qwen2.5-VL-3B | 3 | 76.00 | 65.60 | 58.00 | 23.80 | 28.12 | Frozen evidence that retrieval success did not guarantee answer success. |
| C5 old reader | final150, Qwen2.5-VL-3B | 5 | 86.00 | 77.17 | 68.00 | 21.46 | 24.95 | Coverage rose while QA fell by 2.34 ACC / 3.16 F1 points versus C3. |
| C3 current | final150, Qwen3-VL-8B NF4 | 3 | 76.00 | 65.60 | 58.00 | 30.33 | 37.29 | Current safe baseline. |
| C4 current | final150, Qwen3-VL-8B NF4 | 4 | — | — | — | 30.48 | 35.72 | One extra page did not improve F1. |
| C5 current | final150, Qwen3-VL-8B NF4 | 5 | 86.00 | 77.17 | 68.00 | **missing** | **missing** | Required direct control. |
| Gold Oracle | final150, Qwen3-VL-8B NF4 | audited gold pages | oracle | oracle | oracle | 35.96 | 39.95 | Shows limited but real retrieval/context headroom; not a pure reasoning ceiling. |
| Gold + 2 ROI | final150, Qwen3-VL-8B NF4 | gold + 2 crops | oracle + regions | — | — | 39.29 | 43.33 | Positive but statistically weak localization signal, strongest descriptively for tables. |

The C3-to-C5 retrieval change raised overall Hit by 10.00 points, Recall by 11.57 points, and all-evidence coverage by 10.00 points. Cross-page Recall rose from 49.84% to 64.68%, table Recall from 61.49% to 68.24%, and chart/figure Recall from 68.03% to 81.58%. The old 3B reader nevertheless became worse with C5. The current Qwen3 C4 result similarly gained an input page without gaining F1. These observations are **consistent with**, but do not causally prove, context dilution.

The old C3/C5 context-burden analysis recorded 9 C3-correct -> C5-wrong transitions and 5 C5 rescues. It also found cases where added pages changed the answer without adding audited gold evidence. That is descriptive association, not an isolated distraction experiment.

### 2.2 Headroom and weak categories

- Gold pages increased Qwen3 by +5.63 ACC but only +2.66 F1 points versus C3; 95/150 remained score-zero. Better evidence access alone is therefore insufficient.
- Gold-page sample-count groups were 88 with one page, 38 with two, 12 with three, and only 4 each with four, five, or six pages. Results for 4–6 pages are too small for stable conclusions, but they disallow assuming that three pages always contain all true evidence.
- R2 cross-page performance remained weak even when audited evidence was supplied. This supports investigating evidence utilization and multi-page integration, not just retrieval depth.
- R3B-A showed a descriptive table gain of +10.81 ACC / +11.62 F1 points, while chart benefit was negligible or slightly negative in F1. Fine-grained localization is therefore a plausible table-specific mechanism, but the overall signal was not conclusive.

### 2.3 Hypotheses ranked by current support

1. **Better evidence utilization/context selection — strongest.** C5 retrieves more evidence but the old reader performs worse; Qwen3 C4 also loses F1; gold pages improve Qwen3 but leave substantial failures.
2. **Stronger bounded reasoning over supplied evidence — moderate.** Cross-page and gold-page failures leave room, but R3C did not test a valid prompt-only arm because its output contract failed technically.
3. **Higher-resolution localization — moderate-to-weak.** R3B-A is positive overall and large for tables, but confidence intervals cross zero and chart results do not generalize the effect.
4. **More retrieval pages by themselves — weak/mixed.** Coverage clearly rises, but observed downstream QA does not.
5. **A larger reader — already supported historically but outside the current constraint.** Qwen3 improved on the 3B reader, but models larger than 8B would increase hardware/system cost and would not isolate context refinement.

No causal claim is made from this ranking.

## 3. Persisted C5 availability

**Status: COMPLETE. No page-retrieval rerun is required or recommended.**

The exact final150 C5 inputs are present in:

- `f12_final_reader64_test/outputs/f12_c5_page_inputs.jsonl`
- `f11_final_retrieval_test/outputs/f11_c5_pages.jsonl`

Read-only verification found:

- 150 rows and 150 unique sample IDs;
- exact sample order/alignment with final150;
- exactly five ordered page IDs and five ordered PNG paths per sample;
- document ID and question hash recorded per sample;
- all referenced images present locally;
- no stored image-hash mismatch;
- 468 unique page images across the 750 logical page slots;
- SHA-256 of `f12_c5_page_inputs.jsonl`: `b0e1bf539e108cc642f523e8f2661bad9f9e0a74d858aff2d930773f1339c772`.

C5 page images already exist under `f11_final_retrieval_test/cache/pages_144dpi`. ColPali page-embedding artifacts also exist under `f11_final_retrieval_test/cache/colpali` (60 files, approximately 307 MB). R4 should consume the persisted ordered page identities and images directly. Embeddings need not be loaded unless an integrity check requires their metadata; no retrieval or embedding recomputation belongs in R4.

## 4. Direct Qwen3-C5 control status

**DIRECT QWEN3-C5 CONTROL IS MISSING.**

The repository contains direct C5 outputs for Qwen2.5-VL-3B, not for the frozen Qwen3-VL-8B NF4 configuration. R1 contains Qwen3 C3 and C4 only.

Future R4 therefore requires:

- **B0:** frozen Qwen3 C3 result; no rerun;
- **B1:** persisted direct C5 -> Qwen3, one call;
- **A:** persisted C5 -> Qwen3 screen/refine -> 1–3 selected pages + clues -> Qwen3 final answer, two calls.

Without B1, an A-over-B0 gain cannot distinguish the value of extra C5 coverage from the value of screening/refinement. Therefore: **DIRECT_C5_CONTROL_REQUIRED**.

## 5. Literature mechanism review

Published scores are not numerically comparable with this project's exact final150 because benchmark population/version, evaluator, prompting, quantization, inference engine, and hardware differ. The literature is used only for mechanism plausibility.

| Method | Full method | Backbone/system assumptions | Likely useful mechanism | Cheap transferable idea | Rejected elements for RTX 3060 |
|---|---|---|---|---|---|
| [SLEUTH](https://arxiv.org/abs/2511.22850) | ColPali retrieval plus four agents: page-wise clue discovery, page screening, difficulty assessment, and core decision. It builds textual clues plus retained visual pages. | Reports Qwen3-VL-8B and GLM-4.1V-Thinking-8B variants. Calls scale with retrieved pages and modules; it is training-free but materially more than two fixed calls. | Removing redundant images while retaining source-linked multimodal clues; its ablation explicitly studies clue and page-screen modules. | Over-retrieve to C5 once, then use one bounded screen to select evidence-dense pages while preserving images. | Four-agent orchestration, per-page/region calls, difficulty routing, alternate thinking model, CoT/rationale records. |
| [MARDoc](https://arxiv.org/abs/2606.05749) | Explorer retrieves with multi-granularity text/image/metadata tools; Refiner overwrites accumulated traces with structured evidence/reasoning memory; Reflector checks sufficiency and iterates. | Qwen3-VL-8B and Qwen3-VL-30B-A3B; up to 3 reflection iterations and 10 tool calls per exploration stage; vLLM on four A800 80GB GPUs; training-free. | Compacting transient interaction traces prevents context growth and evidence dilution. | Keep only a tiny, replace-not-append evidence note between screen and final answer. | Explorer tool suite, OCR/metadata parsing, iterative reflection, long context, 4×A800 serving assumptions. |
| [DocAgent](https://aclanthology.org/2025.emnlp-main.893/) | Parsed XML document outline, actor tool loop, reviewer tool loop, and cross-task reflection memory. Five retrieval tools cover text, sections, images, pages, and tables. | GPT-4o, Claude 3.5 Sonnet, and Gemini 2.0 Flash APIs; Adobe PDF extraction; up to 10 tool rounds for actor and reviewer. No task-specific model training is central. | Separate navigation from final answering and keep provenance for retrieved evidence. | Pass stable C5 rank/page identifiers with each clue and retain the original page image. | PDF parsing/OCR-like preprocessing, external APIs, two agent loops, reviewer, persistent cross-task memory. |
| [MACT](https://arxiv.org/abs/2508.03404) | Planning, execution, judgment, and answer agents; multiple plans/executions, reward-model scoring, and correction loops. | 24B/28B aggregate variants; two-stage SFT plus GRPO/RL and external reward models; corrections up to three rounds. | Functional separation and explicit verification can improve procedural reasoning. | Only the general principle that evidence selection and answering are distinct functions. | Multi-model stack, SFT/RL, reward models, test-time scaling, parallel candidates, correction loops. |

The central transferable principle is not “use agents”; it is **construct a smaller, source-preserving multimodal context before final reasoning**.

## 6. SLEUTH-Lite hypothesis assessment

Hypothesis: C5 may contain useful evidence missed by C3, while all five pages may add redundant visual/context load; a bounded screening pass may recover that coverage and present at most three evidence-dense pages to the final reader.

| Dimension | Rating | Evidence |
|---|---|---|
| Scientific plausibility | **HIGH** | C5 has materially higher retrieval coverage; old direct C5 QA is worse; Qwen3 C4 F1 is worse than C3; gold-page Oracle and ROI results show remaining evidence-access/utilization headroom. Direct Qwen3 C5 is still missing, so this is plausibility rather than confirmation. |
| Engineering plausibility on RTX 3060 | **MEDIUM** | Qwen3 C3 and C4 ran without OOM/offload at about 6.91 and 7.33 GiB peak allocated. Calls are sequential, so their VRAM does not add. A five-image Qwen3 call has not been measured, and allocator cleanup must be verified. |
| Expected complexity | **MEDIUM** | No new model/retriever/OCR is added, but the system gains a second call, a bounded parser, page-selection state, clue provenance, and an additional failure point. |
| Expected quality upside | **MEDIUM** | The mechanism matches observed coverage/utilization tension, but no Qwen3 direct-C5 or Qwen3 screening result exists. R3B-A suggests potential table benefit but does not validate page screening. |

Arguments for proceeding are the reusable C5 pool, higher C5 evidence coverage, evidence consistent with dilution, and a clean thesis mechanism. Arguments against are the missing direct C5 control, two-call latency, page-discard risk, clue anchoring risk, and repeated exposure of final150.

## 7. Candidate design comparison

| Design | Quality upside | Interpretability | VRAM | Latency | Implementation risk | Decision |
|---|---|---|---|---|---|---|
| A — page selection only | Medium | High | Medium risk | High cost | Low–medium | **BACKUP/ABLATION**, safest format but leaves the final reader to rediscover evidence. |
| B — page selection + compact clues | Medium–high | Medium–high | Medium risk | High cost | Medium | **PREFERRED**, if clues are bounded, source-linked, and treated as untrusted aids. |
| C — clue compression only | Low–medium | Medium | Low final-call risk | High cost | Medium | **REJECTED**: loses table structure, chart relations, layout, and visual grounding. |
| D — iterative/multi-agent | Uncertain | Low for this study | High | Very high | High | **REJECTED**: exceeds the hardware and minimal-system objective. |

## 8. Preferred minimum viable design

**Design B: page selection + compact clues.**

```text
persisted ColPali C5 (fixed IDs/order/images)
  -> Qwen3-VL-8B NF4 screen, one call
  -> select 1–3 C5 ranks + at most 3 source-linked factual clues
  -> selected full-page images in original C5 order + clues
  -> same Qwen3-VL-8B NF4 final answer, one call
```

Fixed exclusions: no retrieval rerun, ROI, OCR, new model, page router, evaluator feedback, reviewer, reflection, agent loop, chain-of-thought request, or cross-arm tuning.

This is a SLEUTH-inspired context-refinement ablation, not an implementation or reproduction of full SLEUTH.

## 9. Conceptual screen output contract

Use a small plain-text grammar, not JSON. JSON adds quoting/bracket failure modes without scientific benefit, and R3A/R3C already demonstrated format fragility.

Conceptual form:

```text
PAGES: 1,3,5
MORE_THAN_3: NO
CLUE 1 [P1]: concise factual evidence
CLUE 2 [P3]: concise factual evidence
CLUE 3 [P5]: concise factual evidence
```

Contract rules:

- `PAGES` contains 1–3 distinct C5 ranks from `{1,2,3,4,5}` only.
- The final pipeline preserves original C5 retrieval order among selected pages; the screen cannot invent a new semantic page order.
- `MORE_THAN_3` records whether the model believes relevant evidence is spread over more than three pages. It is diagnostic only; it does not trigger a router or fallback in the scientific arm.
- At most three one-line clues; each clue must cite a selected C5 rank.
- Clues contain short observable facts, not reasoning traces or an answer draft.
- Numeric values may be copied verbatim only when visibly legible and tied to a cited page; uncertain values must be omitted rather than guessed.
- The final answer call receives both selected images and clues. It is instructed that clues are fallible navigation notes and that the images are authoritative.
- Recommended initial screen budget: 128 new tokens, deterministic decoding. The technical gate must show zero ceiling hits; any adjustment must be frozen before scientific generation and cannot use final150 quality.
- Parser should ignore harmless whitespace/case/bullet variation but fail closed on invalid or duplicate ranks. No silent repair that changes scientific treatment.

**Clue decision: USE_CLUES.** The expected benefits are reduced visual search burden and support for table/multi-page comparison. Token cost is small relative to image processing. The main risks are hallucination and anchoring, mitigated by page provenance, a three-clue cap, image retention, and explicit image verification. Clue-only final context remains rejected.

## 10. Page-selection semantics

1. Selection is restricted to the exact persisted C5 pages.
2. The model selects C5 ranks, not filesystem paths or free-form page numbers.
3. Select 1–3 distinct pages; zero pages is not allowed because the final call must retain multimodal grounding.
4. Selected images are passed in their original C5 rank order, removing reordering as an uncontrolled treatment.
5. If the screen believes evidence spans more than three pages, it sets `MORE_THAN_3: YES` and still selects the best three. The scientific arm does not switch to C5 or add a third call.
6. Report the frequency of `MORE_THAN_3: YES` and outcomes by audited gold-page count descriptively. Do not infer much from the 4/5/6-page groups because each has only four samples.
7. An unanswerable/insufficient-evidence case still selects the single most diagnostic page and may use a clue such as `insufficient evidence located`; it must not fabricate evidence.

The fixed three-page cap tests the stated resource-constrained hypothesis; it is not a claim that all questions require at most three pages.

## 11. Resource feasibility and latency

Measured Qwen3 telemetry available before R4:

| Existing arm | Images | Mean generation | P95 | Peak CUDA allocated | OOM/offload |
|---|---:|---:|---:|---:|---|
| R1 C3 | 3 | 2.12 s | 3.24 s | 6.91 GiB | 0 / false |
| R1 C4 | 4 | 2.78 s | 4.06 s | 7.33 GiB | 0 / false |
| R3B-A gold + 2 ROI | variable full pages + crops | about 2.73 s mean | — | near 10 GiB allocator | 0 / false in completed run |

No exact Qwen3 five-image measurement exists. It is reasonable to expect a higher peak and latency than C4, but an exact value must not be invented. Sequential calls make simultaneous model-memory addition unlikely, yet cached tensors or allocator growth can persist between calls.

- **VRAM risk: MEDIUM.** Five images are unmeasured; the final 1–3-image call should be near or below C3 only if the first call releases intermediates correctly.
- **Latency risk/cost: HIGH.** Two sequential generations cannot match the one-call C3 baseline. An always-two-call production path is justified only by a material quality gain.
- **CPU-offload risk: LOW–MEDIUM but must be hard-gated.** Existing Qwen3 arms avoided offload, but five images could change behavior.
- **Context/token risk: MEDIUM.** Image tokens dominate; the bounded screen text is small. The principal text risk is output truncation/format failure, as seen in R3C.

Selective escalation is a plausible later deployment optimization—easy queries use C3, hard queries use C5 screening—but no router should be designed or tested until fixed-policy R4 establishes a benefit.

## 12. Future technical gate (no evaluator, no quality scores)

Before any final150 Qwen generation, run a separately approved technical-only gate on 20 fixed development/validation questions outside final150, including single-page, cross-page, table, chart, and text/layout examples. Use exact persisted-style five-image inputs and the frozen proposed prompts/configuration.

The gate must test the full sequential lifecycle in the same process:

1. Load the same Qwen3-VL-8B NF4 once.
2. Run five-image screen call.
3. Parse 1–3 valid ranks and 0–3 clues.
4. Release screen intermediates using the future production code path.
5. Run selected-image final call.
6. Record per-call and end-to-end latency, peak allocated/reserved CUDA memory, CPU RSS, offload, OOM, token count, ceiling hit, parser status, and repeated-output anomalies.

Hard scientific-feasibility acceptance:

- OOM = 0;
- CPU offload = 0;
- exactly 2 Qwen calls/query;
- 100% valid parser output; no silent semantic repair;
- 0 token-ceiling hits and 0 blank/incomplete outputs;
- every selected rank belongs to C5 and count is 1–3;
- peak CUDA allocated < 10.5 GiB;
- mean screen latency <= 5.0 s, mean final latency <= 4.0 s;
- mean total latency <= 9.0 s and P95 total <= 15.0 s.

Stricter deployment-acceptability targets:

- peak CUDA allocated < 10.0 GiB;
- mean screen <= 4.0 s, mean final <= 3.0 s;
- mean total <= 7.0 s and P95 total <= 11.0 s.

Passing the scientific ceiling but missing the deployment target permits an exploratory experiment only with explicit human approval; it cannot support an “efficient production system” claim.

## 13. Future scientific experiment

Only after preregistration, technical-gate pass, and human approval:

| Arm | Definition | Calls/query |
|---|---|---:|
| B0 | Frozen existing ColPali C3 -> Qwen3 result; do not rerun | 1 historical |
| B1 | Exact persisted C5 -> same Qwen3 direct-answer configuration | 1 |
| A | Exact persisted C5 -> preferred bounded screen -> 1–3 images + clues -> same Qwen3 final answer | 2 |

Protocol:

- Population: exact 150 QA / 30 documents, explicitly labeled exploratory/reused.
- Retriever: persisted ColPali C5 only; verify IDs/order/hashes, no rerun.
- Reader: same Qwen3-VL-8B NF4, deterministic settings.
- Evaluator: same frozen evaluator and metric implementation.
- Metrics: ACC, F1, rescues/regressions, latency, peak CUDA allocated/reserved, OOM/offload, and calls/query.
- Statistics: paired sample bootstrap, document-cluster bootstrap, McNemar for binary exact correctness.
- Subgroups: single-page, cross-page, table, chart/figure, text/layout, plus descriptive gold-page-count and `MORE_THAN_3` flags.
- Raw-lock B1 and A predictions before evaluator access.
- Generate both new arms under one preregistered protocol. No evaluator between arms, no prompt/config change after seeing arm results, and no A+B follow-up in the same milestone.
- Do not tune screen prompts, clue counts, page cap, output budget, or parser behavior using final150.

## 14. Proposed quality decision gates

These thresholds should be approved before generation. The +3.0 F1-point practical threshold follows the prior R3C project standard; the +2.0 incremental threshold reflects the need for the second call to beat direct C5 materially.

Minimum practical gain for A versus frozen C3:

- delta ACC >= 0.0 points;
- delta F1 >= +3.0 points;
- rescues > regressions;
- no subgroup gate, but all preregistered subgroup results are reported.

Added-call justification for A versus direct C5:

- delta ACC >= 0.0 points;
- delta F1 >= +2.0 points;
- rescues > regressions.

Decision labels:

- **STRONG_CONTEXT_REFINEMENT_SIGNAL:** A passes both practical comparisons, engineering scientific-feasibility gates pass, and the paired and document-cluster F1 intervals both exclude zero in A's favor.
- **PROMISING_BUT_EXPENSIVE:** A passes practical quality gates but misses deployment latency/memory targets, or practical gains are positive while confidence intervals remain inconclusive.
- **DIRECT_C5_SUFFICIENT:** B1 passes versus C3, while A fails the +2.0 F1 incremental gate or lowers ACC versus B1.
- **SCREENING_HARMFUL:** A is lower than B1 on both ACC and F1, or A has regressions >= rescues with no compensating practical F1 gain.
- **NO_CONTEXT_REFINEMENT_BENEFIT:** neither B1 nor A passes the practical gain against C3.

Statistical significance is reported, not used as the sole pass/fail rule. Practical gain, transition direction, and resource cost are jointly interpreted.

## 15. Scientific interpretation matrix

| Observed ordering | Interpretation |
|---|---|
| C3 < direct C5 < SLEUTH-Lite | Extra coverage helps and refinement adds value. |
| direct C5 <= C3 < SLEUTH-Lite | Evidence is consistent with refinement mitigating C5 context burden; screening/clues, not page count alone, add value. |
| C3 ≈ direct C5 ≈ SLEUTH-Lite | No useful evidence that this refinement is worthwhile. |
| direct C5 > SLEUTH-Lite | Screening/clues likely discard, distort, or anchor away from useful evidence. |
| C3 < direct C5 ≈ SLEUTH-Lite | Direct C5 is sufficient; the second call is unjustified. |
| SLEUTH-Lite > direct C5 but SLEUTH-Lite <= C3 | Screening reduces C5 harm but fails to upgrade the frozen system. |
| C3 > direct C5 and C3 > SLEUTH-Lite | More pages and refinement both fail; keep C3. |
| Quality passes; scientific engineering passes; deployment target fails | Scientifically informative but too expensive for always-on deployment; consider selective escalation only later. |
| Format/memory gate fails before scoring | Fail closed; no scientific inference about quality. |

## 16. Table and cross-page hypotheses

These are preregistered reporting motivations, not predictions and not routing rules:

- **Table:** compact value/label clues plus retained full pages may reduce search burden. R3B-A's large descriptive table gain motivates careful reporting, but screen clues could also miscopy cells.
- **Cross-page:** C5 substantially improves audited cross-page recall, so selection may recover pages missed by C3; the three-page cap may harm questions needing 4–6 pages.
- **Single-page:** screening may remove distractors, but a wrong screen decision can discard the only correct page.
- **Chart/figure:** images must remain because clue text cannot preserve axes, trends, legends, and spatial relations. R3B-A did not show a clear chart gain.
- **Text/layout:** bounded clues may help navigation, but C3 retrieval is already relatively strong and extra processing may add little.

No subgroup router is allowed in R4.

## 17. Comparison with alternative directions

Ratings are qualitative under the current RTX 3060 / thesis constraints.

| Direction | Quality upside | Complexity | VRAM risk | Latency cost | Implementation risk | Thesis value | Status |
|---|---|---|---|---|---|---|---|
| C3 + one cached ROI | Medium | Medium | Medium | Low–medium | Medium | High for localization | **BACKUP**; R3C prepared it but never produced scientific results. |
| One-call evidence prompt | Low–medium | Low | Low | Low | Medium due output behavior | Medium | **DEFERRED**; exact R3C contract failed technically and cannot be counted as a negative quality result. |
| Direct Qwen3 C5 | Medium | Low | Medium | Medium | Low | Medium | **ACTIVE REQUIRED CONTROL**, not sufficient as the entire R4 design question. |
| Direct C4/C5 only | Low–medium | Low | Medium | Medium | Low | Low | C4 already mixed; C5 remains only as control. |
| SLEUTH-Lite two-call | Medium | Medium | Medium | High | Medium | High | **ACTIVE**, subject to modifications/gates. |
| Full MARDoc | Uncertain | High | High | Very high | High | Low under resource claim | **REJECTED**. |
| Full DocAgent | Uncertain | High | High/external | Very high | High | Low under local-system claim | **REJECTED**. |
| MACT-style multi-agent | Potentially high elsewhere | Very high | Very high | Very high | Very high | Low for this thesis constraint | **REJECTED**. |
| Model >8B | Medium–high | Medium | High | High | Medium | Low–medium | **DEFERRED/REJECTED for current hardware**. |
| OCR | Medium for text, uncertain multimodal | High | Low–medium | Medium | High | Dilutes pure visual pipeline | **REJECTED for R4**. |
| Fine-tuning/LoRA | Uncertain | High | High | Medium at inference | High experimental risk | Potentially high but different thesis | **DEFERRED**. |

Compared with C3 + one ROI, SLEUTH-Lite has stronger direct motivation from the measured C3-to-C5 coverage gap and tests a broader context mechanism, but costs a second reader call. The ROI arm remains the best rollback/backup if R4 fails its technical gate or quality gate.

## 18. Thesis fit

**Thesis value: HIGH**, provided the experiment stays minimal and controlled.

“We added two pages” is a weak contribution because existing results already show that retrieval coverage and QA can diverge. “We over-retrieve for evidence coverage, then refine the candidate context before final multimodal reasoning on a consumer GPU” produces a clearer retrieval-reader decomposition:

- ColPali supplies high-recall visual candidates;
- the same 8B reader performs bounded context refinement;
- the same reader answers from a compact, source-preserving multimodal context;
- the experiment isolates direct C5 from refined C5;
- resource gates make the consumer-GPU claim falsifiable.

The thesis would be diluted if R4 grows into multi-agent orchestration, OCR, a new learned model, adaptive routing, or iterative reflection.

## 19. Risk register

| ID | Risk | Probability | Impact | Mitigation |
|---|---|---|---|---|
| R1 | Five-page screen exceeds desired latency | High | Medium–high | Technical gate; bounded output; report screen/final/total; require material quality gain. |
| R2 | Screen discards the correct page | Medium | High | Restrict to C5; select up to three; source-linked output; compare against direct C5; report gold-page retention diagnostically after raw lock. |
| R3 | Clues hallucinate intermediate evidence | Medium | High | Three-clue cap, page provenance, observable facts only, images authoritative, no answer draft. |
| R4 | Two calls are too expensive for deployment | High | High | Separate scientific and deployment gates; reject always-on deployment if targets fail; selective escalation only as later work. |
| R5 | Repeated final150 exposure biases research choices | High | High | Preregister once, label exploratory/reused, no cross-arm tuning, raw-lock both arms before evaluation. |
| R6 | Screen prompt overfits known benchmark patterns | Medium | High | Generic document-grounded contract; freeze on non-final150 technical data; no category router or benchmark-specific examples. |
| R7 | Direct C5 already solves the issue | Medium | Medium | Mandatory direct C5 arm; choose `DIRECT_C5_SUFFICIENT` if A adds <2 F1 points or lowers ACC. |
| R8 | Screening improves ACC but hurts F1 | Medium | Medium–high | Require nonnegative ACC and +3 F1 versus C3; report both and transitions. |
| R9 | Clue compression loses table/chart structure | Medium | High | Retain full selected images; reject clue-only design; require page-linked clues. |
| R10 | Parser/format fails like R3A/R3C | Medium–high | High | Plain-text grammar, 128-token budget, tolerant syntax but strict semantics, 100% non-final parser gate, fail closed. |
| R11 | Evidence truly spans more than three pages | Low–medium overall; high for affected cases | High | `MORE_THAN_3` flag, best-three fixed policy, descriptive page-count analysis, no claim that cap is universally sufficient. |
| R12 | First call leaves cached tensors and inflates second-call peak | Medium | High | Test two-call same-process lifecycle and allocated/reserved memory; require no offload/OOM. |
| R13 | Screen simply echoes ColPali top ranks, adding no information | Medium | Medium | Analyze selection distribution after raw lock; direct C5 and C3 controls determine whether cost is justified. |
| R14 | Small subgroup results invite post-hoc claims | High | Medium | Predeclare subgroup list; label as descriptive; no router or subgroup-specific deployment claim. |

## 20. Exact reasons for the decision

The direction is justified because:

1. persisted C5 raises evidence coverage materially and is complete, hashed, and reusable;
2. more pages have not reliably increased downstream QA, creating a concrete context-selection question;
3. gold-page and ROI results leave evidence-utilization/localization headroom;
4. the cheap literature principle—evidence-dense, source-preserving context—is mechanistically aligned with those observations;
5. one model, two sequential calls, no OCR, and no learned component remain plausible on 12 GB, subject to a real five-image gate;
6. B0/B1/A can separate more-context gain from refinement gain and is thesis-relevant.

An unconditional `GO_R4_SLEUTH_LITE` is not justified because direct Qwen3 C5 is absent, the five-image/two-call lifecycle is unmeasured, final150 is reused, and the prior format failures demand a stronger pre-scientific gate.

## 21. Final decision and STOP confirmation

`GO_R4_WITH_MODIFICATIONS`

Required categorical decisions:

- `USE_CLUES`
- `DIRECT_C5_CONTROL_REQUIRED`
- expected calls/query for SLEUTH-Lite: `2`
- expected VRAM risk: `MEDIUM`
- expected latency cost: `HIGH`
- expected scientific upside: `MEDIUM`
- thesis value: `HIGH`

No scientific lock or tag was created.

**No R4 scientific inference, evaluator call, deployment modification, or historical-result modification was performed during this design review.**

STOP.
