# Smoke-50 page audit and B1 conclusion — 2026-08-24

## Status

The original retrieval metrics in `outputs/smoke50_metrics.json` are
**invalid/superseded** because raw evidence-page annotations were incorrectly
treated as zero-based PDF indices.

The immutable official snapshot was not edited. The audited overlay is
`audit/smoke50_page_corrections.json`.

## Manual audit

The fixed 50-QA set spans three PDFs. Every sample was reviewed against its
question, answer, rendered page PNGs, and PDF content.

- 35 samples resolve using the intended one-based-PDF to zero-based conversion.
- 12 samples are dataset-declared unanswerable and have no evidence pages.
- 2 samples need explicit page corrections:
  - `mmlb-0373-f607af1fe1`: raw `[20]` -> internal `[18]`; the dividend values
    are on printed page 31/PDF index 18, while PDF index 19 is cash flow.
  - `mmlb-1086-22f6928079`: raw `[40]` -> internal `[38]`; invested capital
    `13929 = 15803 - 1874`, and both source values are on printed page 39/PDF
    index 38.
- 1 sample is excluded from clean analysis:
  - `mmlb-1084-0894a70fc8` asks about AMCOR FY2020 but is assigned the Best Buy
    2023 10-K, so the PDF contains no valid evidence for the supplied answer.

This registry applies only to these 50 sample IDs. It must not be used as a
blanket `page - 1` correction for all 1,091 QA.

## Audited retrieval metrics

The denominator is 37 valid answerable QA. Twelve unanswerable QA are excluded
from evidence retrieval metrics and one confirmed invalid QA is excluded.

| Metric | @1 | @3 | @5 |
|---|---:|---:|---:|
| Hit | 51.35% | 64.86% | 70.27% |
| Recall | 43.92% | 57.16% | 62.30% |
| AllEvidenceRecall | 37.84% | 51.35% | 54.05% |

MRR is **59.32%**. Average retrieval latency remains **46.53 ms/QA** because
the corrected metrics reuse the old ColPali results and do not rerun GPU work.

## Local generation evaluation

No OpenAI API is required. The already cached
`Qwen/Qwen2.5-VL-3B-Instruct` checkpoint runs in NF4 4-bit, text-only mode to
extract concise answers from the saved free-form predictions. Generation is
deterministic. MMLongBench-Doc answer scoring rules are then applied.

| Scope | QA | ACC | F1 |
|---|---:|---:|---:|
| Published smoke set | 50 | 21.10% | 15.42% |
| Clean set, excluding confirmed invalid QA | 49 | 21.53% | 15.64% |

The local extraction phase averages **682.70 ms/QA** and peaks at **2,938 MB
PyTorch VRAM**. These are `local-extracted` metrics, not official leaderboard
metrics, because the benchmark's reference protocol uses GPT-4o for extraction.
The 3B extractor is not error-free and can occasionally alter a value while
shortening it. Its checkpoint, prompt, decoding settings, and raw extraction
responses are therefore persisted and must remain fixed across comparisons.

Clean-set diagnostics:

| Subset | QA | ACC |
|---|---:|---:|
| Answerable | 37 | 15.01% |
| Unanswerable | 12 | 41.67% |
| Single-page | 26 | 17.51% |
| Cross-page | 11 | 9.09% |
| Answerable with Hit@3 | 24 | 23.13% |
| Answerable with miss@3 | 13 | 0.00% |

## Final conclusion

B1 is a valid and useful thesis baseline, but not a competitive final system.
The earlier conclusion that ColPali retrieval was catastrophically weak was
caused mainly by invalid page scoring. After audit, top-3 retrieves at least one
gold page for 64.86% of valid answerable questions, which is a reasonable
baseline on this small smoke set.

Retrieval is still a material bottleneck: 35.14% of answerable questions miss
all evidence at top-3, and only 51.35% retrieve all required evidence at top-3.
The reader is also a separate bottleneck: even when retrieval hits at top-3,
local-extracted answer accuracy is only 23.13%; cross-page accuracy is 9.09%.

Therefore the defensible thesis position is:

1. Keep ColPali + Qwen2.5-VL-3B 4-bit as B1.
2. Do not discard visual retrieval based on the superseded 13.16% Hit@3.
3. Do not claim that retrieval alone explains low QA performance.
4. Treat page-annotation resolution as an evaluation-quality contribution and
   freeze the correction registry with every reported subset.
5. Use a later milestone to improve evidence coverage and reader grounding;
   the present B1 milestone remains stopped without hybrid retrieval or agents.

The 50-QA subset is a fixed smoke test over only three PDFs, so these values are
engineering evidence, not a full-dataset or paper-comparable result.
