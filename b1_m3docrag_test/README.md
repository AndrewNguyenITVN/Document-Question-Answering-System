# B1 — M3DocRAG visual retrieval baseline

Independent, hardware-adapted reproduction for MMLongBench-Doc:

```text
PDF pages -> ColPali multi-vectors -> score_multi_vector/MaxSim
          -> top-3 page images -> Qwen2.5-VL-3B-Instruct 4-bit -> answer
```

This is an architecture reproduction, **not** an exact numerical reproduction
of the M3DocRAG paper. Retrieval follows pinned Bloomberg M3DocRAG code; the
reader is reduced from Qwen2-VL-7B to Qwen2.5-VL-3B NF4 for an RTX 3060 12 GB.

## Reproduce on Windows / PowerShell

```powershell
git clone https://github.com/bloomberg/m3docrag upstream
git -C upstream checkout 29e6ac2294d6b87075a1d45b8a8df175b214248a
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip setuptools wheel
.\.venv\Scripts\python.exe -m pip install torch==2.6.0 torchvision==0.21.0 --index-url https://download.pytorch.org/whl/cu126
.\.venv\Scripts\python.exe -m pip install -e . --no-deps
.\.venv\Scripts\python.exe -m pip install accelerate==1.4.0 bitsandbytes==0.45.3 colpali-engine==0.3.1 loguru==0.7.3 numpy==1.26.4 Pillow==10.4.0 PyMuPDF==1.25.3 qwen-vl-utils==0.0.10 safetensors==0.5.3 tqdm==4.67.1 transformers==4.49.0
```

The B1 wrapper imports directly from pinned `upstream/src`, so installing B1
does not generate or modify files inside the upstream checkout.

Place the official snapshot at `data/MMLongBench-Doc/`, containing
`samples.json` and `documents/*.pdf`, then run:

```powershell
.\.venv\Scripts\python.exe -m b1_m3docrag.cli validate
.\.venv\Scripts\python.exe -m b1_m3docrag.cli select-smoke --count 50 --seed 20260824 --output outputs\smoke50_sample_ids.json
.\.venv\Scripts\python.exe -m b1_m3docrag.cli render --sample-ids outputs\smoke50_sample_ids.json
.\.venv\Scripts\python.exe -m b1_m3docrag.cli embed --sample-ids outputs\smoke50_sample_ids.json --batch-size 1
```

Let the embedding command exit. Start a new process for retrieval, then a new
process for the reader:

```powershell
.\.venv\Scripts\python.exe -m b1_m3docrag.cli retrieve --sample-ids outputs\smoke50_sample_ids.json --top-k 5 --output outputs\smoke50_retrieval.jsonl
.\.venv\Scripts\python.exe -m b1_m3docrag.cli generate --input outputs\smoke50_retrieval.jsonl --output outputs\smoke50_predictions.jsonl --top-k 3 --max-new-tokens 32 --max-pixels 401408
.\.venv\Scripts\python.exe -m b1_m3docrag.cli evaluate --input outputs\smoke50_predictions.jsonl --output outputs\smoke50_metrics.json
```

Retrieval saves five ranks only so Hit/Recall@5 can be measured. The reader
receives exactly the first three page images. `401408 = 512 * 28 * 28` limits
each page to about 512 visual tokens. Generation is deterministic.

## Cache layout

```text
cache/pages/<doc_id>/page_0000.png + metadata.json
cache/colpali/<doc_id>/embeddings.pt + metadata.json
outputs/*.jsonl + metrics/sample-id JSON
```

Rendered pages and retrieved page indices are zero-based. Dataset evidence-page
annotations remain raw until resolved by an explicitly scoped audit registry.

## Audited answer evaluation with the OpenAI API

The primary evaluation path now follows the official benchmark answer extractor:
the official prompt, GPT-4o via Chat Completions, and the benchmark rule-based
scorer. Configure the key using `.env.example`, then see
`OPENAI_API_EVALUATION.md`. This does not rerun retrieval or VQA generation:

```powershell
.\.venv\Scripts\python.exe scripts\build_smoke50_audit.py
.\.venv\Scripts\python.exe -m b1_m3docrag.cli extract-openai-answers --input outputs\smoke50_predictions.jsonl --output outputs\smoke50_openai_extracted.jsonl --model gpt-4o
.\.venv\Scripts\python.exe -m b1_m3docrag.cli evaluate-audited --input outputs\smoke50_openai_extracted.jsonl --registry audit\smoke50_page_corrections.json --output outputs\smoke50_audited_openai_metrics.json --prediction-field api_extracted_answer
```

The older local-Qwen artifacts remain only as historical diagnostics. The
audited 50-sample result is not a full leaderboard submission even when its
extraction stage matches the official protocol.

## B1.2 Oracle reader diagnostic

The saved gold-page predictions can now be rescored with GPT-4o without rerunning
ColPali or either VLM reader. See `OPENAI_API_EVALUATION.md`. Reports and metrics
whose names do not contain `openai` are retained historical local-extractor
diagnostics and should not be used as the final API-based conclusion.
