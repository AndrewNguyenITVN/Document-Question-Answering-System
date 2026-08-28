# R1 Qwen3-VL-8B Reader Upgrade Report

## 1. Scope and scientific status

R1 is SUPPLEMENTARY and POST-CONFIRMATORY. It does not modify F1.0-F1.3, PC4, D1, or BFULL. Retrieval and page inputs were frozen; only the reader changed.

## 2. Frozen provenance and page verification

All required tags, locks, 150 QA / 30 PDFs, C3/C4 prefixes, and all 600 C4 PNG hashes passed. ColPali was not instantiated and PDFs were not re-rendered.

## 3. Qwen3 model and environment

- Repository: `Qwen/Qwen3-VL-8B-Instruct`
- Revision: `0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`
- Snapshot: `C:\Users\Admin\.cache\huggingface\hub\models--Qwen--Qwen3-VL-8B-Instruct\snapshots\0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`
- Official BF16 weights loaded with runtime bitsandbytes NF4 double quantization; BF16 compute; SDPA; batch size 1.
- Python 3.10.8; PyTorch 2.6.0+cu126; CUDA runtime 12.6; Transformers 4.57.6; bitsandbytes 0.45.3; accelerate 1.4.0.
- Frozen processor: min_pixels=200704, max_pixels=401408; max_new_tokens=64; do_sample=false.
- Semantic prompt SHA-256: `93b16c935f386af4b17f91fa27fcc3eb5dee31057b55baaa35371f5d353176ac`; Qwen3 chat-template SHA-256: `3636d0f0bd6bef02654cdffdc447b79cb2cef8ab02cc75267345946291a489e4`.
- The Qwen3 processor uses its own vision tokenization. Per-call `image_grid_thw` and estimated post-merge visual tokens were recorded; no exact Qwen2.5 512-token claim is made.

## 4. RTX 3060 feasibility gate

Gate status: **PASS_C3_C4**.

| Input | Status | Latency | Peak allocated | Peak reserved |
|---|---:|---:|---:|---:|
| one_page | PASS | 1275.21 ms | 6303.79 MB | 6404.00 MB |
| C3 | PASS | 1855.48 ms | 6827.05 MB | 6896.00 MB |
| C4 | PASS | 2564.63 ms | 7219.90 MB | 7324.00 MB |

## 5. Main QA results

| Reader | C3 ACC | C3 F1 | C4 ACC | C4 F1 |
|---|---:|---:|---:|---:|
| Qwen2.5-VL-3B NF4 | 23.80% | 28.12% | 22.79% | 26.61% |
| Qwen3-VL-8B NF4 | 30.33% | 37.29% | 30.48% | 35.72% |

## 6. Paired statistics

All tests use the preregistered 10,000 draws and exact same-sample pairing.

| Comparison | Metric | Delta | Paired 95% CI | Document-cluster 95% CI |
|---|---|---:|---:|---:|
| Qwen3 C3 - old C3 | ACC | 6.52 pp | [0.78, 12.61] pp | [0.54, 12.55] pp |
| Qwen3 C3 - old C3 | F1 | 9.17 pp | [2.74, 15.96] pp | [2.54, 15.95] pp |
| Qwen3 C4 - Qwen3 C3 | ACC | 0.15 pp | [-3.38, 3.64] pp | [-3.48, 3.68] pp |
| Qwen3 C4 - Qwen3 C3 | F1 | -1.57 pp | [-5.82, 2.54] pp | [-5.83, 2.72] pp |

McNemar old C3 -> Qwen3 C3: rescue=16, regression=6, exact p=0.052479. Qwen3 C3 -> C4: rescue=4, regression=4, exact p=1.000000.

## 7. Frozen subgroups

| Category | n | Old C3 ACC/F1 | Qwen3 C3 ACC/F1 | Qwen3 C4 ACC/F1 |
|---|---:|---:|---:|---:|
| single_page | 87 | 30.05% / 35.09% | 40.15% / 47.85% | 41.48% / 47.17% |
| cross_page | 63 | 15.18% / 18.22% | 16.77% / 21.56% | 15.29% / 18.70% |
| text_layout | 71 | 25.13% / 29.02% | 30.53% / 37.05% | 33.59% / 38.78% |
| table | 37 | 15.58% / 18.90% | 18.28% / 21.82% | 20.95% / 23.85% |
| chart_figure | 78 | 20.83% / 25.19% | 32.31% / 41.65% | 32.31% / 39.07% |

Subgroups are secondary and overlapping; no subgroup-specific tuning was performed.

## 8. Resource telemetry

| System | Mean | Median | P95 | Max | Peak allocated | Peak reserved | OOM/failures |
|---|---:|---:|---:|---:|---:|---:|---:|
| C3 | 2121.78 ms | 1922.33 ms | 3235.31 ms | 5374.04 ms | 6911.63 MB | 6990.00 MB | 0/0 |
| C4 | 2782.98 ms | 2556.22 ms | 4059.56 ms | 6366.97 ms | 7334.65 MB | 7460.00 MB | 0/0 |

CUDA allocator telemetry is not interpreted as physical dedicated VRAM under Windows WDDM. CPU offload and the exact device map are reported in the resource artifact.
Both systems used device map `{'': '0'}` with CPU offload=false. C3/C4 process restart counts were zero within their respective phases.

## 9. Interpretation

- Reader bottleneck: **SUPPORTED** under the preregistered rule.
- Fourth-page result: **NO_BENEFIT_ON_BOTH_ACC_AND_F1**.
- Recommendation: **PROCEED_TO_REGION_OR_EVIDENCE_LOCALIZATION_AFTER_REVIEW**.

This study does not claim that all remaining errors are reader-caused, and it does not change the frozen D1 deployment policy.

## 10. Raw locks, evaluator, and reproducibility

C3 raw SHA-256: `33650a50596994c7ebd880442c4d39f8832fc8c5e8ce6e0431e0a9592ca2c184`. C4 raw SHA-256: `428b58dc593aa2f5872122fecda9f74793a119391f872f0d522be0fd82a7f666`. Both raw locks were committed before GPT extraction. Extraction used `gpt-4o-2024-08-06`, prompt SHA `ceff04362f04f4d79fd34df36951da22f46eff07c1caf60e3708161e3f2197b3`, temperature 0, max_tokens 256, and the unchanged frozen MMLongBench scorer. All 300 persisted rows include raw prediction, extracted answer, completion/request identifier, returned model version, and official sample score.

## 11. Acceptance and STOP

Acceptance: **PASS (38/38)**. R1 stops here. No ROI, agent, OCR, C5/S3, deployment revision, or BEAI integration was run.

## 12. Problems and deviations

The first evaluator attempt made one GPT extraction request and then stopped before persisting an extracted row because the frozen scorer was initially loaded as a standalone file, which broke its package-relative import. The implementation-only import path was corrected to load `b1_m3docrag.answer_eval` as a package. Raw predictions, API model, extraction prompt/configuration, scorer source, gold data, and scientific configuration were unchanged. The affected first extraction was repeated, so total billable API requests may exceed persisted rows by one.
