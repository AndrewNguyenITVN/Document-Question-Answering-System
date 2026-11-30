# QASPER retrieval and context ablation — 2026-08-11

## Experimental protocol

- Dataset: QASPER validation, text evidence subset.
- Corpus scope: the gold document only.
- Retrieval model: BAAI/bge-m3 on CPU.
- Generator: qwen3.5:9b through Ollama, thinking disabled.
- Retrieval parameters: dense top K = 30, final K = 8.
- Sampling: random, seed 42.
- Primary answer metric: QASPER token-level F1, maximum over reference annotations.
- Every answer ablation used the same 50 questions in the same order.

## Retrieval-only diagnostic (200 questions)

| Strategy | Page Hit@K | Retrieved evidence token recall | Prompt-visible evidence recall | Exact evidence paragraph hit | Truncation loss |
|---|---:|---:|---:|---:|---:|
| Page control (`20260811T024443Z-165038`) | 100.00% | 100.00% | 94.28% | 86.10% | 5.72% |
| Parent-child dense (`20260811T020453Z-c1b383`) | 96.26% | 91.40% | 91.40% | 83.42% | 0.00% |
| Parent-child + BM25/RRF (`20260811T020846Z-71fc7e`) | 94.12% | 92.21% | 92.21% | 83.42% | 0.00% |
| Hybrid + paragraph selector (`20260811T020917Z-299651`) | 94.12% | 92.03% | 92.03% | 82.89% | 0.00% |
| Page + evidence selector/dedup (`20260811T024115Z-9be906`) | 100.00% | 85.89% | 85.89% | 29.95% | 0.00% |

The page control retrieved all reference-evidence tokens before prompt construction. Its remaining error is prompt truncation, but its prompt-visible evidence recall was still higher than every experimental selector. Parent-child retrieval removed truncation by returning shorter contexts, but lost more evidence during retrieval than it recovered during prompt construction.

## Answer-generation ablation (paired 50 questions)

| Strategy | Primary F1 | Answerable F1 | Page Hit@K | Prompt-visible evidence recall | Mean latency |
|---|---:|---:|---:|---:|---:|
| Page control (`20260811T020946Z-0192f2`) | **54.20%** | **54.37%** | **100.00%** | **93.71%** | 9.133 s |
| Parent-child dense (`20260811T021746Z-f93169`) | 50.91% | 50.95% | 91.67% | 86.18% | **7.706 s** |
| Parent-child + BM25/RRF (`20260811T022443Z-cfd930`) | 51.90% | 51.98% | 87.50% | 90.03% | 7.732 s |
| Hybrid + paragraph selector (`20260811T023140Z-257ac5`) | 51.90% | 51.98% | 87.50% | 89.35% | 7.736 s |

Paired against the page control, parent-child dense won 8 questions, lost 17, and tied 25 (mean delta -3.29 F1 points). Hybrid won 10, lost 10, and tied 30, but its larger losses produced a mean delta of -2.30 points. The paragraph selector produced the same answer scores as hybrid and did not justify its added complexity.

## Decision

Keep page-level dense retrieval as the QASPER default. Keep the evidence and truncation diagnostics because they expose failures hidden by Page Hit@K. Do not enable parent-child retrieval, BM25/RRF, or evidence selectors in the benchmark UI/API for this dataset and current hardware/model configuration.

The rejected reports remain recoverable under `storage/benchmarks/qasper/rejected-experiments/retrieval-ablation-20260811`. They are excluded from the normal run list.

The 50-question result is an ablation comparison, not the final system estimate. The larger existing 200-question generation run (`20260810T152139Z-0142c2`) remains the more reliable current estimate at 47.89% primary F1 (49.62% on answerable questions). The gold-evidence oracle (`20260810T161306Z-785b1c`) scored 64.49%, indicating that the next major opportunity lies in answer generation/context use rather than replacing the current page retriever with these tested variants.
