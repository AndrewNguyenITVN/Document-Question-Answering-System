# B3.1 — Frozen B1 top-3 reader32 vs reader64

## Result

The controlled run completed successfully on the RTX 3060 12 GB. Increasing
only `max_new_tokens` from 32 to 64 improved the 37-sample audited answerable
population:

| Population | Reader32 ACC | Reader64 ACC | Delta | Reader32 F1 | Reader64 F1 | Delta |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Overall (37) | 15.95% | 18.70% | +2.75 pp | 19.35% | 22.32% | +2.97 pp |
| Single-page (26) | 18.86% | 22.77% | +3.91 pp | 22.28% | 26.31% | +4.02 pp |
| Cross-page (11) | 9.09% | 9.09% | 0.00 pp | 11.76% | 11.76% | 0.00 pp |
| Text/layout (12) | 40.85% | 49.33% | +8.47 pp | 44.57% | 53.81% | +9.24 pp |
| Table (19) | 0.00% | 0.00% | 0.00 pp | 0.00% | 0.00% | 0.00 pp |
| Chart/figure (5) | 0.00% | 0.00% | 0.00 pp | 0.00% | 0.00% | 0.00 pp |

Decision under the preregistered rule: `READER64_IMPROVES_B1_TOP3`.

## Controlled protocol

- Retrieval was not rerun. Both sides use the exact frozen ColPali ranking from
  `b1_m3docrag_test/outputs/smoke50_retrieval.jsonl`, top-3 only.
- Both sides use the same 37 audited answerable sample IDs and ordering.
- Reader: `Qwen/Qwen2.5-VL-3B-Instruct`, 4-bit NF4, double quantization,
  bfloat16 compute, 512 visual tokens per page, deterministic decoding.
- Prompt and three input page images are identical. The sole reader variable is
  `max_new_tokens=32` versus `64`.
- Evaluation uses the official MMLongBench-Doc extraction prompt, pinned
  `gpt-4o-2024-08-06`, temperature 0, and prompt SHA-256
  `ceff04362f04f4d79fd34df36951da22f46eff07c1caf60e3708161e3f2197b3`.

The historical reader32 artifact is reused rather than regenerated. Its frozen
README records the exact command with `--max-new-tokens 32`. The reader64 run
was forced offline after model loading so the cached Hugging Face snapshot was
used without a remote lookup.

## What changed

Raw generation was exactly identical for 32/37 samples. For the remaining five,
the reader32 answer is an exact prefix of reader64; there were no other raw-text
changes. This is consistent with deterministic generation and shows that the
effect comes from removing truncation, not sampling variation.

Two samples were rescued:

- `mmlb-0386-5af4bc90fc`: reader64 completed the objective with "to 45 days";
  score rose from 0 to 0.9694.
- `mmlb-0364-618dad6e71`: reader64 completed the eight-bank list; score rose
  from 0 to 0.95.

One official-score regression occurred:

- `mmlb-1077-bee6115c0a`: both raw answers contain "lower of cost or net
  realizable value", but GPT-4o extracted that phrase from reader32 and returned
  `Not answerable` for the longer, unfinished reader64 response. The official
  score therefore fell from 0.9024 to 0. This is reported unchanged, but it is
  an extraction-sensitivity case rather than evidence loss in the raw reader.

Transition totals: 2 rescues, 1 regression, 34 unchanged.

## Resources and acceptance

- Reader64 average generation latency: 6,780.55 ms/sample.
- Reader64 peak logged VRAM: 11,690 MB.
- GPU: NVIDIA GeForce RTX 3060, 12,288 MiB; driver 560.94.
- Reader failures/OOM: 0/0.
- GPT-4o extraction failures: 0.
- Acceptance: PASS for all checks in
  `outputs/b31_acceptance_verification.json`.

## Conclusion

Reader64 is the better default for this hardware-adapted B1 pipeline. The gain
is real but narrow: it repairs truncated text/list answers and costs roughly
twice the maximum output budget. It does not improve cross-page, table, or
chart/figure results. Therefore token budget should be treated as a corrected
baseline setting, not the thesis contribution and not a solution to the main
retrieval/reasoning limitations.

The primary comparison remains small (`n=37`) and one changed score is sensitive
to GPT extraction. Confirm reader64 on a larger fixed population before treating
the +2.97 F1-point delta as a stable benchmark gain.

