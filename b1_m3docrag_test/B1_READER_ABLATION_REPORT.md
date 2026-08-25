# B1.3 — Reader Capacity Ablation Report

> Historical local-extractor report. It is superseded for reader selection by
> `B1_READER_ABLATION_OPENAI_REPORT.md` and
> `outputs/oracle_3b_vs_7b_openai.json`.

Date: 2026-08-24  
Project: `b1_m3docrag_test`  
Hardware: NVIDIA GeForce RTX 3060, 12,288 MiB dedicated VRAM, Windows  
Decision: **KEEP_3B_HARDWARE_BASELINE**

## 1. Conclusion

Under the controlled local evaluation protocol, replacing Qwen2.5-VL-3B with
Qwen2.5-VL-7B alone does **not** solve the evidence interpretation or aggregation
problem. Oracle-7B is worse on the 37 audited samples:

- local-extracted ACC: 10.81% versus 17.71% for 3B;
- local-extracted F1: 12.31% versus 20.48% for 3B;
- cross-page ACC/F1: 0.00%/0.00% versus 9.09%/11.76%;
- table ACC/F1: unchanged at 5.26%/6.67%;
- chart/figure ACC/F1: unchanged at 0.00%/0.00%;
- average generation latency: 4.86 s versus 2.77 s, or 1.76× slower.

The 7B reader completed all 37 samples without a CUDA OOM or model CPU offload,
so it is technically runnable. It is not selected as the common reader because
it provides lower measured quality at substantially higher cost.

**Final milestone decision: `KEEP_3B_HARDWARE_BASELINE`.**

## 2. Controlled setup

Both readers used exactly the same:

- 37 answerable samples from the audited correction registry;
- audited gold evidence pages and page order;
- Oracle prompt;
- 512 visual tokens per page (`max_pixels = 401408`);
- `max_new_tokens = 32`;
- deterministic generation (`do_sample = false`);
- Hugging Face Transformers inference stack;
- NF4 4-bit quantization;
- local Qwen2.5-VL-3B answer extractor and local MMLongBench scoring code.

Only the Oracle reader checkpoint changed:

```text
Qwen/Qwen2.5-VL-3B-Instruct
→ Qwen/Qwen2.5-VL-7B-Instruct
```

These scores are **local-extracted diagnostic ACC/F1**, not official leaderboard
ACC/F1. No OpenAI or GPT-4o extraction API was used.

## 3. Staged feasibility gates

| Stage | Population | Result | Errors | OOM | Max allocated | Max reserved | Avg generation |
|---|---:|---|---:|---:|---:|---:|---:|
| Stage 1 | 5 fixed compatibility samples | PASS | 0 | 0 | 7,902.36 MB | 8,028 MB | 2,778.96 ms |
| Stage 2 | existing fixed 10-sample resolution subset | PASS | 0 | 0 | 8,077.89 MB | 8,196 MB | 2,504.18 ms |
| Stage 3 | full audited Oracle-37 | PASS | 0 | 0 | 18,792.79 MB | 18,988 MB | 4,861.05 ms |

Stage 1 contained two single-page and three cross-page questions, including
figure and table evidence. All five predictions were non-empty and every model
parameter was verified on `cuda:0`. Stage 2 and Stage 3 retained the same strict
CUDA-device check.

No gold pages were truncated, no resolution was reduced, and no failed sample
was removed. Completion was 37/37 (100%).

## 4. Quality comparison

| Metric/group | Samples | Oracle-3B | Oracle-7B | 7B − 3B |
|---|---:|---:|---:|---:|
| ACC | 37 | 17.71% | 10.81% | -6.90 pp |
| F1 | 37 | 20.48% | 12.31% | -8.17 pp |
| Single-page ACC | 26 | 21.35% | 15.38% | -5.97 pp |
| Single-page F1 | 26 | 23.63% | 16.33% | -7.30 pp |
| Cross-page ACC | 11 | 9.09% | 0.00% | -9.09 pp |
| Cross-page F1 | 11 | 11.76% | 0.00% | -11.76 pp |
| Text/layout ACC | 12 | 37.93% | 16.67% | -21.27 pp |
| Text/layout F1 | 12 | 39.58% | 16.67% | -22.92 pp |
| Table ACC | 19 | 5.26% | 5.26% | 0.00 pp |
| Table F1 | 19 | 6.67% | 6.67% | 0.00 pp |
| Chart/figure ACC | 5 | 0.00% | 0.00% | 0.00 pp |
| Chart/figure F1 | 5 | 0.00% | 0.00% | 0.00 pp |

At per-sample level, 7B improved two samples, tied 31, and regressed four under
the local scorer. Therefore there is no evidence that parameter count alone is
the main bottleneck, including on the intended table/chart/cross-page slices.

## 5. Resource comparison

The 3B resource row comes from a new non-overwriting telemetry rerun using the
same 37 samples and settings. Quality for 3B remains sourced from the original
B1.2 Oracle output.

| Resource | Oracle-3B | Oracle-7B | Difference/ratio |
|---|---:|---:|---:|
| Completion | 37/37 | 37/37 | equal |
| Average generation | 2,767.41 ms | 4,861.05 ms | 1.76× |
| Maximum generation | 33,265.22 ms | 60,690.58 ms | +27,425.36 ms |
| Max CUDA allocated | 15,399.31 MB | 18,792.79 MB | +3,393.48 MB |
| Max CUDA reserved | 15,666 MB | 18,988 MB | +3,322 MB |
| Failures | 0 | 0 | 0 |
| CUDA OOM | 0 | 0 | 0 |
| Parameter devices | `cuda:0` | `cuda:0` | no CPU parameter offload |

The full-population peaks exceed the RTX 3060's 12,288 MiB dedicated VRAM on
the four- and five-page Oracle cases. Because all parameters remained on CUDA
and the runs completed, the likely explanation is Windows WDDM/shared-memory
paging rather than Transformers CPU parameter offload. This is a practical
warning: the full multi-page profile incurs severe paging/latency even when it
does not raise an OOM. Stage 1/2 samples with at most two pages stayed near
8.2 GB for 7B.

## 6. Interpretation and limitation

The controlled result supports:

> Increasing reader parameter count alone does not solve the observed evidence
> interpretation / aggregation problem.

It does not prove that every larger reader is ineffective. It only rejects the
specific change from Qwen2.5-VL-3B NF4 to Qwen2.5-VL-7B NF4 under this prompt,
resolution, output budget, local extractor, and 37-sample audited population.

The shared local extractor is itself imperfect. For example, some semantically
numeric 7B responses retained number words instead of being normalized to an
integer, causing the strict integer scorer to return zero. This affects absolute
scores, but changing or manually correcting the extractor only for 7B would
violate the controlled comparison. The retained raw response, extracted answer,
and per-sample score make this limitation auditable.

## 7. Artifacts

Primary requested outputs:

- `outputs/oracle_7b_predictions.jsonl` — 37 raw Oracle-7B generations and GPU telemetry;
- `outputs/oracle_7b_metrics.json` — grouped 7B local-extracted metrics;
- `outputs/oracle_3b_vs_7b.json` — controlled comparison, resources, and per-sample deltas.

Additional audit artifacts:

- `outputs/oracle_7b_local_extracted.jsonl`;
- `outputs/oracle_7b_stage1_sample_ids.json`;
- `outputs/oracle_7b_stage1_predictions.jsonl`;
- `outputs/oracle_7b_stage2_predictions.jsonl`;
- `outputs/oracle_3b_ablation_predictions.jsonl`;
- `outputs/oracle_7b_population.json`;
- `outputs/oracle_3b_ablation_population.json`.

Original B1.2 files `outputs/oracle_reader_predictions.jsonl` and
`outputs/oracle_reader_metrics.json` were not overwritten. ColPali was not run,
and the PDF/page cache was not regenerated.

## 8. Reproduction commands

Run from `b1_m3docrag_test` after the 7B checkpoint is cached:

```powershell
$env:HF_HUB_OFFLINE='1'
$env:TRANSFORMERS_OFFLINE='1'

.\.venv\Scripts\python.exe -m b1_m3docrag.cli generate-oracle --registry audit\smoke50_page_corrections.json --sample-ids outputs\oracle_7b_stage1_sample_ids.json --output outputs\oracle_7b_stage1_predictions.jsonl --population-output outputs\oracle_7b_stage1_population.json --reader-model Qwen/Qwen2.5-VL-7B-Instruct --visual-tokens-per-page 512 --max-new-tokens 32 --require-all-cuda

.\.venv\Scripts\python.exe -m b1_m3docrag.cli generate-oracle --registry audit\smoke50_page_corrections.json --sample-ids outputs\oracle_resolution_sample_ids.json --output outputs\oracle_7b_stage2_predictions.jsonl --population-output outputs\oracle_7b_stage2_population.json --reader-model Qwen/Qwen2.5-VL-7B-Instruct --visual-tokens-per-page 512 --max-new-tokens 32 --require-all-cuda

.\.venv\Scripts\python.exe -m b1_m3docrag.cli generate-oracle --registry audit\smoke50_page_corrections.json --output outputs\oracle_7b_predictions.jsonl --population-output outputs\oracle_7b_population.json --reader-model Qwen/Qwen2.5-VL-7B-Instruct --visual-tokens-per-page 512 --max-new-tokens 32 --require-all-cuda

.\.venv\Scripts\python.exe -m b1_m3docrag.cli extract-local-answers --input outputs\oracle_7b_predictions.jsonl --output outputs\oracle_7b_local_extracted.jsonl --max-new-tokens 128

.\.venv\Scripts\python.exe -m b1_m3docrag.cli generate-oracle --registry audit\smoke50_page_corrections.json --output outputs\oracle_3b_ablation_predictions.jsonl --population-output outputs\oracle_3b_ablation_population.json --reader-model Qwen/Qwen2.5-VL-3B-Instruct --visual-tokens-per-page 512 --max-new-tokens 32 --require-all-cuda

.\.venv\Scripts\python.exe -m b1_m3docrag.cli compare-readers --reader-3b-input outputs\oracle_reader_local_extracted.jsonl --reader-7b-input outputs\oracle_7b_local_extracted.jsonl --reader-3b-telemetry outputs\oracle_3b_ablation_predictions.jsonl --registry audit\smoke50_page_corrections.json --metrics-7b-output outputs\oracle_7b_metrics.json --comparison-output outputs\oracle_3b_vs_7b.json

.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Environment used:

```text
Python 3.10.8
torch 2.6.0+cu126
transformers 4.49.0
bitsandbytes 0.45.3
NVIDIA driver 560.94
```

## 9. Scope stop

B1.3 stops here. No BGE-M3, hybrid retrieval, RRF, agent, adaptive retrieval,
or `retrieve_more()` implementation was added.
