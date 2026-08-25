# B1 milestone report — 2026-08-24

> **Post-audit notice:** The original retrieval table was computed with an
> invalid identity page convention. It is superseded by
> `AUDIT_AND_BASELINE_CONCLUSION.md` and
> `outputs/smoke50_audited_metrics.json`. Technical pipeline acceptance remains
> valid; the original evidence metrics and related conclusions do not.

## Outcome

PASS. The independent baseline completed 10 QA and a fixed-seed 50 QA smoke
test on one RTX 3060 12 GB, with no crash or OOM. This milestone stops at B1.

## Project structure and upstream changes

- `upstream/`: pristine Bloomberg M3DocRAG at commit `29e6ac2`.
- `src/b1_m3docrag/`: MMLongBench adapter, renderer, cache, ColPali wrapper,
  Qwen reader, metrics, and CLI.
- `data/MMLongBench-Doc/`: independent official snapshot copy.
- `cache/pages/`: rendered PNG pages plus page mappings.
- `cache/colpali/`: CPU/disk multi-vector tensors and metadata.
- `outputs/`: fixed sample IDs, retrieval/prediction JSONL, and metrics.
- `tests/`: non-GPU checks for dataset/page/metric invariants.

No M3DocRAG upstream source file was changed. No BE, BEAI, or FE file was
changed or imported.

## Acceptance checklist

```text
[PASS] load MMLongBench metadata: 1,091 QA / 135 PDF
[PASS] render one PDF: 17 PNG pages at 144 DPI
[PASS] embed one PDF using ColPali, batch_size=1
[PASS] embedding saved to disk: CPU bfloat16 [17, 1030, 128]
[PASS] embedding process terminated
[PASS] new process loaded saved embedding
[PASS] retrieve top-3 from natural-language questions
[PASS] actual processor.score_multi_vector / MaxSim
[PASS] every page_idx asserted against page_NNNN.png mapping
[PASS] Hit@1/3/5
[PASS] Recall@1/3/5
[PASS] Qwen/Qwen2.5-VL-3B-Instruct NF4 4-bit
[PASS] question plus top-3 page images fed to Qwen
[PASS] final answers obtained
[PASS] phase peak GPU VRAM logged
[PASS] 10 QA sequentially, 0 crash/OOM
[PASS] 50 QA fixed-seed smoke, 0 crash/OOM
```

## Metrics

Retrieval metrics exclude unanswerable questions with empty gold pages; they
remain in generation output. Values are proportions.

| Run | QA | Answerable | Hit@1 | Hit@3 | Hit@5 | Recall@1 | Recall@3 | Recall@5 | MRR |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Acceptance | 10 | 9 | 0.0000 | 0.3333 | 0.5556 | 0.0000 | 0.2444 | 0.4667 | 0.1852 |
| Smoke | 50 | 38 | 0.0526 | 0.1316 | 0.3421 | 0.0197 | 0.0908 | 0.2750 | 0.1320 |

Smoke set composition: 27 single-page, 11 cross-page, 12 unanswerable, 20
table, 12 text, and 5 chart/figure questions. Categories can overlap.

| Run | Avg retrieval | Avg generation | Peak PyTorch VRAM | Failures | OOM |
|---|---:|---:|---:|---:|---:|
| Acceptance 10 | 75.56 ms | 4,799.70 ms | 7,398 MB | 0 | 0 |
| Smoke 50 | 46.53 ms | 6,782.00 ms | 11,690 MB | 0 | 0 |

ColPali page embedding peaked at 6,546 MB. `nvidia-smi` includes desktop GPU
allocation and is therefore slightly higher than the logged PyTorch reserved
memory.

## Example evidence

Sample `mmlb-0389-1d895469ee`:

```text
question: How many people are there in the images on the cover?
raw annotation: [1]
audited internal page_idx: [0]
retrieved top-3: [0, 9, 1]
scores: [15.125, 10.1875, 10.0625]
prediction: Not answerable.
```

This example deliberately shows the pipeline working while the reader answer is
wrong. Audited page 0 was retrieved at rank 1, so retrieval Hit@1 is positive; the bad
answer demonstrates that retrieval is not the only error source.

## Problems and deviations

- Windows cannot install upstream's pinned `flash-attn==2.5.8`; B1 uses PyTorch
  SDPA. Retrieval itself does not require FlashAttention.
- The full upstream dependency set includes FAISS/OCR/evaluation packages not
  needed by closed-document B1; the environment installs upstream editable with
  `--no-deps` is not applied to upstream at all; B1 imports its pinned source
  checkout directly and explicitly installs only the exercised dependency path.
- Upstream pins older Accelerate/bitsandbytes. B1 uses Accelerate 1.4.0 and
  bitsandbytes 0.45.3 for working Windows CUDA 12.6 4-bit support.
- An initial reader trial at ~1,024 visual tokens/page and 128 output tokens was
  technically active but impractically slow and approached total VRAM capacity.
  The accepted hardware profile uses ~512 visual tokens/page and 32 output
  tokens. This can truncate long list answers, but MMLongBench mostly expects
  short answers and the setting completed 50 sequential QA without OOM.
- The original smoke Hit@3 13.16% is invalid because raw evidence annotations
  were treated as zero-based. The audited Hit@3 is 64.86% on 37 valid
  answerable QA. See the post-audit report and correction registry.
- Official annotations are retained raw. The intended default is one-based PDF
  numbering, with mixed/incorrect cases resolved only through a scoped registry.
- ColPali/PaliGemma emits a Transformers warning about inferred image tokens;
  this comes from the pinned upstream processing path and did not affect shape,
  cache reload, or scoring execution.
- A later audit added local-extracted ACC/F1 using Qwen2.5-VL-3B in text-only
  4-bit mode. It is deliberately not labeled official/leaderboard-comparable.

## Environment and artifacts

Exact command captures are under `outputs/environment/`; frozen packages are in
`requirements-lock.txt`. Main result files are:

- `outputs/acceptance10_predictions.jsonl`
- `outputs/acceptance10_metrics.json`
- `outputs/smoke50_sample_ids.json`
- `outputs/smoke50_predictions.jsonl`
- `outputs/smoke50_metrics.json`
- `audit/smoke50_page_corrections.json`
- `outputs/smoke50_local_extracted.jsonl`
- `outputs/smoke50_audited_metrics.json`
- `AUDIT_AND_BASELINE_CONCLUSION.md`
