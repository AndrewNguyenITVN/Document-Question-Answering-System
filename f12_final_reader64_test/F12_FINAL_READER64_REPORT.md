# F1.2 Final Reader64 Report

## 1. Scope

Final confirmatory Reader64 evaluation on the immutable 150-QA/30-document held-out population.

## 2. Confirmatory final status

No development, tuning, reranking, Oracle, OCR, agent, or BEAI integration.

## 3. Frozen protocol verification

PASS: protocol SHA-256 and final-protocol tag verified.

## 4. Frozen population verification

PASS: exact 150 QA, 30 documents, order, population hash, and correction hash.

## 5. Frozen F1.1 retrieval verification

PASS: F1.1 tag and C3/C5/S3 page-artifact hashes match the frozen manifest.

## 6. Exact C3/C5/S3 inputs

Ordered zero-based page indices and PNG hashes were verified before generation; no page order was changed.

## 7. Frozen Reader64

Qwen2.5-VL-3B NF4 double-quant, bf16, SDPA, 512 visual tokens/page, max_new_tokens=64, deterministic.

## 8. Frozen evaluator

GPT-4o snapshot gpt-4o-2024-08-06, frozen extraction prompt/config, followed by frozen MMLongBench score_answer.

## 9. Safe prediction reuse

C3 unique calls 150; C5 unique calls 150; S3 unique calls 132; S3 reused from C5 18.

## 10. Generation completeness

C3/C5/S3 each contain exactly 150 completed logical predictions.

## 11. Raw prediction lock

Raw predictions were committed before GPT extraction in `c66c0f838b9c58cafdcc0e2a9cedf6c909f1e433`.

## 12. Overall QA metrics

| System | Pages | ACC | F1 |
|---|---:|---:|---:|
| C3 | 3 | 23.80% | 28.12% |
| C5 | 5 | 21.46% | 24.95% |
| S3 | 5 | 22.65% | 25.84% |

## 13. Primary S3 vs C5

ACC delta 1.19%; F1 delta 0.89%.

## 14. Mandatory C3 vs C5

ACC delta 2.34%; F1 delta 3.16%; page delta -2.

## 15. Mandatory C3 vs S3

ACC delta 1.15%; F1 delta 2.28%; page delta -2.

## 16. Cross-page QA

| System | n | ACC | F1 |
|---|---:|---:|---:|
| C3 | 63 | 15.18% | 18.22% |
| C5 | 63 | 13.60% | 16.32% |
| S3 | 63 | 13.60% | 16.16% |

## 17. Single-page QA

| System | n | ACC | F1 |
|---|---:|---:|---:|
| C3 | 87 | 30.05% | 35.09% |
| C5 | 87 | 27.16% | 30.88% |
| S3 | 87 | 29.21% | 32.37% |

## 18. Text/layout QA

| System | n | ACC | F1 |
|---|---:|---:|---:|
| C3 | 71 | 25.13% | 29.02% |
| C5 | 71 | 23.73% | 27.39% |
| S3 | 71 | 23.76% | 26.99% |

## 19. Table QA

| System | n | ACC | F1 |
|---|---:|---:|---:|
| C3 | 37 | 15.58% | 18.90% |
| C5 | 37 | 13.51% | 15.62% |
| S3 | 37 | 12.88% | 14.89% |

## 20. Chart/figure QA

| System | n | ACC | F1 |
|---|---:|---:|---:|
| C3 | 78 | 20.83% | 25.19% |
| C5 | 78 | 21.15% | 24.99% |
| S3 | 78 | 22.43% | 25.92% |

## 21. S3-vs-C5 QA transitions

Persisted with raw/extracted answers and official per-sample scores.

## 22. C3 context transitions

Correct/wrong counts are descriptive; no causal distraction claim.

## 23. Retrieval + QA joint table

| System | Pages | Retrieval Hit | Retrieval Recall | Retrieval AllEv | ACC | F1 |
|---|---:|---:|---:|---:|---:|---:|
| C3 | 3 | 76.00% | 65.60% | 58.00% | 23.80% | 28.12% |
| C5 | 5 | 86.00% | 77.17% | 68.00% | 21.46% | 24.95% |
| S3 | 5 | 84.67% | 75.23% | 66.67% | 22.65% | 25.84% |

## 24. Paired bootstrap

S3-C5 overall ACC 95% CI [-1.98%, 4.54%]; overall F1 [-2.68%, 4.62%].

## 25. McNemar

S3-C5 overall exact two-sided p=0.687500.

## 26. Document-cluster robustness

S3-C5 ACC cluster CI [-1.93%, 4.55%]; F1 cluster CI [-2.72%, 4.57%].

## 27. Reader latency

| System | Avg ms | Median ms | P95 ms | Max ms |
|---|---:|---:|---:|---:|
| C3 | 5100.97 | 4928.60 | 6339.15 | 7292.56 |
| C5 | 37517.79 | 36178.13 | 43537.50 | 47475.61 |
| S3 | 37683.75 | 36453.25 | 43225.17 | 45726.84 |

## 28. Peak CUDA telemetry

- C3: allocated 7639.58 MB; reserved 7926.00 MB.
- C5: allocated 16789.23 MB; reserved 17054.00 MB.
- S3: allocated 16789.23 MB; reserved 17052.00 MB.

## 29. OOM/failure stability

- C3: 150/150 completed; OOM 0; failures 0; restarts 0.
- C5: 150/150 completed; OOM 0; failures 0; restarts 1.
- S3: 150/150 completed; OOM 0; failures 0; restarts 0.

## 30. End-to-end deployment cost summary

| System | Retrieval ms | Reader ms | Total ms |
|---|---:|---:|---:|
| C3 | 56.72 | 5100.97 | 5157.69 |
| C5 | 56.72 | 37517.79 | 37574.51 |
| S3 | 84.82 | 37683.75 | 37768.57 |

S3 logical BGE invocation rate is 90%; index/build time is excluded.

## 31. Future chatbot answer/source schema

A zero-based internal page_idx and one-based UI page_number example is persisted; no BEAI code changed.

## 32. Reproducibility

Use the preregistered config, frozen page inputs, raw locks, pinned environment, and commands in README.

## 33. Problems/deviations

- The C5 generation process was interrupted after 36 rows by the execution environment: the frozen run resumed from the validated per-QA checkpoint; 150/150 rows completed with one restart and no configuration change
- The first C3 GPT extraction attempt had no sandbox network access and persisted one failed checkpoint row: the genuine checkpoint-recovery bug was fixed in commit 5554414; only that failed sample was retried, the other 149 successful API responses were preserved, and evaluator/model/prompt/scoring remained frozen
- Windows WDDM CUDA allocator telemetry exceeded the nominal 12 GB dedicated VRAM value for five-page runs: reported allocated/reserved values are allocator telemetry, not physical dedicated-VRAM measurements; all runs completed with zero OOM

Final verification: 64/64 tests PASS and pip check PASS. Runtime warnings/errors are recorded in the manifest. No scientific configuration changed after preregistration.

## 34. Limitations

Answerable-only closed-document benchmark; categories overlap; GPT extraction is an evaluator stage; F1.3 decomposition is intentionally absent.

## 35. Final held-out QA interpretation

The frozen S3 policy improved final end-to-end QA relative to C5.

## 36. Recommendation for F1.3

After review, run frozen Oracle64 and retrieval/reader/evaluator decomposition. Do not start automatically.

## 37. STOP confirmation

F1.2 stops before F1.3 and deployment selection. Frozen retrieval, population, reader, evaluator, page budgets, and primary comparison were not modified.
