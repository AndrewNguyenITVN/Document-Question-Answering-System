# TEXT-A3-V2-P1E-OCR-1 — Selective Local OCR Extraction Shootout

## Locked outcome

OCR-1 completed under the preregistered fixed configuration. The frozen D0 replay matched the existing 838-sample baseline exactly. Both OCR engines recovered the previously missing text channel strongly, but neither passed the system-level C3-union gates. Therefore the winner is `null` and the current frozen pipeline is retained.

- Decision: `TEXT_A3_V2_P1E_OCR_NO_MEANINGFUL_SYSTEM_GAIN`
- Interpretation: `OCR_RECOVERS_TEXT_BUT_NOT_ENOUGH_SYSTEM_GAIN`
- Recommended next milestone: `RETAIN_CURRENT_FROZEN_TEXT_PIPELINE_AND_STOP_OCR_QUALITY_RESEARCH`
- Acceptance: `PASS` (103/103)

## Provenance and firewall

- Starting OCR-ENV commit: `fe9b3baf56514fcf75ff64b89b4bd7000f9b9c49`
- Preregistration commit: `0a4e8559d751a5375804a58449d542123da0cd2b`
- OCR raw-lock commit: `78665f2f568e0538c102dbc7c02bf81982123c7e`
- R0: 198 samples; 441 sample-page instances; 369 physical document pages; 366 exact render hashes.
- R3 excluded: 8 samples / 11 invalid label instances.
- No OpenAI, GPT, Qwen, Ollama, ColPali, reader, training, reranker, OCR parameter search, manual OCR-output inspection, or quality retry was used.
- OCR raw outputs were committed before any retrieval analysis.

## OCR extraction

| Measure | PaddleOCR | Tesseract |
|---|---:|---:|
| Unique render calls | 366 | 366 |
| Successful / failed | 366 / 0 | 366 / 0 |
| Nonempty mapped pages | 358/369 (97.02%) | 359/369 (97.29%) |
| R0 samples with nonempty OCR on a gold page | 196/198 (98.99%) | 194/198 (97.98%) |
| Characters over mapped pages | 236,498 | 211,831 |
| Serialized lines | 11,441 | 6,121 |
| Mean runtime per unique render | 1.119 s | 0.625 s |
| Total recognition runtime | 409.450 s | 228.885 s |
| Runtime retries / failures | 0 / 0 | 0 / 0 |

Paddle ran on `gpu:0` with no CPU fallback, CUDA exception, process crash, or OOM. The expected compiled-cuDNN 9.9 versus runtime-cuDNN 9.5 warning occurred once. The locked Paddle detector also logged its default internal max-side handling for a small number of inputs above 4000 pixels; no external render resize or configuration change was made.

## OCR chunks and embeddings

| Measure | PaddleOCR | Tesseract |
|---|---:|---:|
| OCR chunks | 394 | 390 |
| Page coverage | 358 | 359 |
| Mean / median / p95 BGE tokens | 161.48 / 105 / 512 | 146.72 / 93 / 512 |
| Embedding shape | 394×1024 | 390×1024 |

All 8,214 native BGE-M3 embeddings were reused. Only 784 OCR chunks and the 838 frozen raw questions were encoded. Heavy embeddings and the 302 MB transient lossless render cache were stored under `D:\LuanVan_OCR\hybrid_v2_text_p1e_ocr1`.

## Final packed evidence metrics, audited n=838

| Arm | Text Hit | Text Recall | Text AllRecall | C3∪Text Hit | C3∪Text Recall | C3∪Text AllRecall |
|---|---:|---:|---:|---:|---:|---:|
| D0 frozen | 48.21% | 39.73% | 32.94% | 82.22% | 72.11% | 63.37% |
| PA | 67.06% | 56.10% | 47.14% | 84.01% | 73.97% | 65.04% |
| TB | 67.66% | 56.08% | 46.78% | 83.77% | 73.92% | 65.16% |

Delta versus D0:

| Arm | Δ Text Hit | Δ Text Recall | Δ Text AllRecall | Δ Union Hit | Δ Union Recall | Δ Union AllRecall |
|---|---:|---:|---:|---:|---:|---:|
| PA | +18.85 pp | +16.36 pp | +14.20 pp | +1.79 pp | +1.86 pp | +1.67 pp |
| TB | +19.45 pp | +16.35 pp | +13.84 pp | +1.55 pp | +1.81 pp | +1.79 pp |

The result is internally coherent: OCR repairs a major text-availability defect, but most recovered gold pages are already covered by frozen C3, so the marginal system-union gain is smaller than the standalone text gain.

## R0 recovery and headroom

| Arm | Hit@3 | Recall@3 | AllRecall@3 | Hit@20 | Recall@20 | AllRecall@20 |
|---|---:|---:|---:|---:|---:|---:|
| PA | 79.80% | 69.24% | 60.10% | 97.47% | 94.99% | 90.40% |
| TB | 82.32% | 69.18% | 58.59% | 96.97% | 94.32% | 90.91% |

The R0 C3∪Text@20 oracle headroom is 97.98% Hit for both engines. Remaining PA failures at final top-3 packing were 2 empty-OCR samples, 3 top-20 misses, and 35 top20→top3 ranking losses; TB had 4, 2, and 29 respectively. No separate final-packing-loss case occurred after a gold page reached raw top-3.

## Complementarity and non-R0 stability

| Arm | Complementary hits | Rate | Conditional rate (n=357) | New gold pages beyond C3 |
|---|---:|---:|---:|---:|
| D0 | 92 | 10.98% | 25.77% | 98 |
| PA | 128 | 15.27% | 35.85% | 147 |
| TB | 126 | 15.04% | 35.29% | 146 |

For the frozen non-R0 population (n=640), both PA and TB changed C3-union Hit, Recall, and AllRecall by exactly 0.00 pp. This confirms that the selective population boundary was respected.

## Preregistered eligibility gates

| Gate | PA | TB |
|---|:---:|:---:|
| A operational success | PASS | PASS |
| B useful OCR availability | PASS | PASS |
| C R0 packed Text Hit | PASS | PASS |
| D full Text Hit gain | PASS | PASS |
| E union Hit gain ≥2 pp | FAIL | FAIL |
| F union Recall gain ≥2 pp | FAIL | FAIL |
| G union AllRecall gain ≥2 pp | FAIL | FAIL |
| H complementarity gain | PASS | PASS |
| I non-R0 regression ≤1 pp | PASS | PASS |
| J no unsupported mutation | PASS | PASS |

Because all gates were conjunctive, neither candidate is eligible. OCR-1 is a strong positive diagnostic for text recovery but a preregistered negative deployment decision for the current C3-union system.

## Scientific scope

This is a benchmark-tuned, post-selection, evidence-label-guided selective offline ingestion study. It is not independent confirmation and makes no external-generalization claim. The correct next action is to retain the frozen production/research text pipeline and stop OCR quality research rather than weakening the gates post hoc or launching another automatic reranker.
