# B1.3 — Reader Capacity Ablation, GPT-4o Extraction

Date: 2026-08-25  
Decision: **KEEP_3B_HARDWARE_BASELINE**

## Scope

This report rescored the already saved raw predictions only. It did not rerun
ColPali retrieval, render pages, or run either Qwen reader again.

```text
Oracle-3B raw predictions (37)
Oracle-7B raw predictions (37)
        ↓ identical GPT-4o extraction protocol
MMLongBench-Doc rule-based scoring
        ↓
controlled 3B vs 7B comparison
```

## Extraction integrity

| Check | Result |
|---|---|
| Oracle-3B raw samples | 37 |
| Oracle-7B raw samples | 37 |
| Same sample IDs and order | PASS |
| Duplicate IDs | 0 in both populations |
| Extraction failures | 0 in both populations |
| Requested and returned model | `gpt-4o-2024-08-06` for every row |
| Prompt SHA-256 | `ceff04362f04f4d79fd34df36951da22f46eff07c1caf60e3708161e3f2197b3` |
| Temperature / max tokens / top-p | `0.0` / `256` / `1` |
| Frequency / presence penalty | `0` / `0` |
| Per-sample extracted score | PASS, saved for all 74 rows |

The prompt is the checked-in official MMLongBench-Doc extraction prompt at
`eval/prompt_for_answer_extraction.md`. Each JSONL row stores the original raw
reader prediction, GPT-4o extracted answer, answer format, request ID, requested
and returned model version, usage, prompt hash, configuration, and score.

## GPT-4o-extracted quality

| Metric/group | Samples | Oracle-3B | Oracle-7B | 7B − 3B |
|---|---:|---:|---:|---:|
| ACC | 37 | 18.66% | 15.48% | -3.17 pp |
| F1 | 37 | 21.57% | 18.48% | -3.09 pp |
| Single-page ACC | 26 | 22.70% | 18.19% | -4.51 pp |
| Single-page F1 | 26 | 25.66% | 20.56% | -5.10 pp |
| Cross-page ACC | 11 | 9.09% | 9.09% | 0.00 pp |
| Cross-page F1 | 11 | 11.11% | 12.50% | +1.39 pp |
| Text/layout ACC | 12 | 40.85% | 31.08% | -9.78 pp |
| Text/layout F1 | 12 | 44.57% | 32.43% | -12.14 pp |
| Table ACC | 19 | 5.26% | 5.26% | 0.00 pp |
| Table F1 | 19 | 6.45% | 7.14% | +0.69 pp |
| Chart/figure ACC | 5 | 0.00% | 0.00% | 0.00 pp |
| Chart/figure F1 | 5 | 0.00% | 0.00% | 0.00 pp |

## Interpretation

The reader decision now relies on GPT-4o extraction, not the local extractor.
Qwen2.5-VL-7B has small F1 increases on cross-page and table subsets, but it is
lower overall by 3.17 ACC points and 3.09 F1 points, lower on both single-page
and text/layout questions, and does not improve chart/figure questions.

Therefore increasing the Qwen reader from 3B to 7B alone is not supported as the
next baseline change for this hardware-adapted B1 setup. Keep 3B as the common
reader; the next research change should target evidence/retrieval or multimodal
reasoning rather than simply reader parameter count.

These are GPT-4o-extracted metrics on the audited 37-sample Oracle subset, not a
full MMLongBench-Doc leaderboard submission.

## Extraction usage

| Population | Prompt tokens | Completion tokens | Average extraction latency |
|---|---:|---:|---:|
| Oracle-3B | 28,812 | 551 | 982.93 ms |
| Oracle-7B | 29,097 | 557 | 786.13 ms |

## Outputs

- `outputs/oracle_reader_openai_extracted.jsonl`
- `outputs/oracle_7b_openai_extracted.jsonl`
- `outputs/oracle_reader_openai_metrics.json`
- `outputs/oracle_7b_openai_metrics.json`
- `outputs/oracle_3b_vs_7b_openai.json`
