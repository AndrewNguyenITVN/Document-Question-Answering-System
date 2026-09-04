# A3-V2 Deployment Robustness Report (pre-evaluator)

## Decision

`DEPLOYMENT_PASS_WITH_CONSTRAINTS`

The frozen A3-V2 pipeline completed all 1,091 MMLongBench requests on the RTX 3060 12 GB with zero OOM, zero CPU offload, zero failed requests, and zero retries. Production must use concurrency=1 and mutually exclusive reranker/Qwen GPU residency.

## Environment

- GPU: NVIDIA GeForce RTX 3060 (12288 MiB), driver 560.94
- CPU: Intel(R) Core(TM) i5-14600KF
- RAM: 63.835 GiB
- PyTorch/CUDA: 2.6.0+cu126 / 12.6
- Transformers/bitsandbytes: 4.57.6 / 0.45.3
- Attention: SDPA; Qwen3-VL-8B-Instruct NF4, BF16 compute

## Full 1,091-request run

- Qwen generation mean/P50/P95/P99: 4126.61 / 3832.56 / 8588.89 / 9230.71 ms
- Total mean/P50/P95/P99: 4756.93 / 4667.00 / 9429.49 / 10087.47 ms
- Peak CUDA allocated/reserved: 10526.81 / 10974.00 MB
- Exactly-64-token diagnostic: 101/1091 (9.26%)

## Warm benchmark (100 fixed queries per arm)

| Arm | Mean total ms | Median | P95 | Peak allocated MB | Peak reserved MB |
|---|---:|---:|---:|---:|---:|
| A0 | 2166.72 | 2027.44 | 3295.61 | 6903.27 | 6986.00 |
| A3 | 3945.41 | 3743.56 | 8504.53 | 8393.74 | 8524.00 |
| A3-V2 | 4749.44 | 4643.11 | 9381.87 | 10527.88 | 10982.00 |

Frozen C3 and BGE top-20 candidate generation were not rerun. A3-V2 totals combine newly measured Qwen E2E with per-sample rerank/pack latency from the current-hardware full retrieval pass.

## Sustained stability and concurrency

The 1,091-request single-process run exceeds the required 200-request sustained test. CUDA allocated-after and reserved-after deltas from first to last request were 0.00 MB and 0.00 MB; no progressive leak was observed.

Concurrency=2 completed 20/20 requests without OOM, but only 17/20 outputs matched the deterministic sequential hashes. The sequential warm control matched 100/100. Therefore concurrency=2 is unsupported due to output-integrity failure, not due to OOM.

## Cold start and memory handoff

Five cold starts were not run after the user explicitly waived this test. No cold-start latency claim is made. Full reranker and Qwen passes succeeded sequentially in separate processes; deployment must preserve this mutually exclusive GPU lifecycle. A same-process unload handoff was not directly measured.

## Scope

This report is engineering-only. No answer quality was evaluated, no gold answer was loaded, and no external API was called. Official full-corpus ACC/F1 still requires the frozen external evaluator and separate user consent.
