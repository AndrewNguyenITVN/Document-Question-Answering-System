# B3.1 — B1 top-3 reader token-budget ablation

This milestone compares the frozen B1 ColPali top-3 reader at
`max_new_tokens=32` and `max_new_tokens=64`. It does not rerun ColPali and does
not alter any B1 artifact.

Controlled settings: Qwen2.5-VL-3B-Instruct, NF4 4-bit double quantization,
bfloat16 compute, 512 visual tokens/page, the frozen B1 direct-answer prompt,
three page images, deterministic decoding, and the official MMLongBench-Doc
GPT-4o extraction protocol pinned to `gpt-4o-2024-08-06`.

The population is the same 37 audited answerable samples used in the frozen
B1 top-3 vs Oracle-3B comparison.

Run from the workspace root:

```powershell
b1_m3docrag_test\.venv\Scripts\python.exe -m pip install --no-build-isolation -e b3_1_top3_reader_budget_test
b1_m3docrag_test\.venv\Scripts\python.exe -m b31_budget.cli prepare
```

Run reader64 from `b1_m3docrag_test` so the exact frozen B1 implementation is
used:

```powershell
$env:HF_HUB_OFFLINE='1'
$env:TRANSFORMERS_OFFLINE='1'
.\.venv\Scripts\python.exe -m b1_m3docrag.cli generate --input ..\b3_1_top3_reader_budget_test\outputs\top3_frozen_retrieval_37.jsonl --output ..\b3_1_top3_reader_budget_test\outputs\reader64_predictions.jsonl --top-k 3 --max-new-tokens 64 --max-pixels 401408
.\.venv\Scripts\python.exe -m b1_m3docrag.cli extract-openai-answers --input ..\b3_1_top3_reader_budget_test\outputs\reader64_predictions.jsonl --output ..\b3_1_top3_reader_budget_test\outputs\reader64_openai_extracted.jsonl --model gpt-4o-2024-08-06
```

Then:

```powershell
b1_m3docrag_test\.venv\Scripts\python.exe -m b31_budget.cli metrics
b1_m3docrag_test\.venv\Scripts\python.exe -m b31_budget.cli manifest
b1_m3docrag_test\.venv\Scripts\python.exe -m b31_budget.cli verify
```

See `B31_TOP3_READER_BUDGET_REPORT.md` for the controlled results and
interpretation.

