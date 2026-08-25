# OpenAI API answer extraction

This project can evaluate saved reader predictions with the official
MMLongBench-Doc answer-extraction protocol instead of the local Qwen extractor.
It uses the official prompt in `eval/prompt_for_answer_extraction.md`, pinned GPT-4o
snapshot `gpt-4o-2024-08-06`,
Chat Completions, `temperature=0`, and `max_tokens=256`.

## Place the API key

From the project directory:

```powershell
Copy-Item .env.example .env
```

Open `.env` and replace the placeholder:

```dotenv
OPENAI_API_KEY=sk-your-real-project-key
OPENAI_EXTRACTION_MODEL=gpt-4o-2024-08-06
```

The exact file location is:

```text
C:\Users\Admin\Documents\LuanVan\Code\b1_m3docrag_test\.env
```

`.env` is ignored by Git. Do not put the key in Python source, a command-line
argument, JSONL output, screenshots, or commits.

## One-sample connection test

```powershell
.\.venv\Scripts\python.exe -m b1_m3docrag.cli extract-openai-answers --input outputs\oracle_reader_predictions.jsonl --output outputs\oracle_reader_openai_extracted.jsonl --model gpt-4o-2024-08-06 --limit 1
```

If this succeeds, run the complete reader ablation. The first successful sample
will be resumed rather than billed again:

```powershell
.\scripts\run_openai_reader_ablation.ps1
```

Outputs:

```text
outputs/oracle_reader_openai_extracted.jsonl
outputs/oracle_7b_openai_extracted.jsonl
outputs/oracle_reader_openai_metrics.json
outputs/oracle_7b_openai_metrics.json
outputs/oracle_3b_vs_7b_openai.json
```

Each successful extraction stores the actual model returned by the API, request
ID, latency, and token usage. The secret key is never stored. The command writes
after every sample and resumes completed sample IDs after interruption.

## Evaluate the retrieved B1 predictions as well

```powershell
.\.venv\Scripts\python.exe -m b1_m3docrag.cli extract-openai-answers --input outputs\smoke50_predictions.jsonl --output outputs\smoke50_openai_extracted.jsonl --model gpt-4o-2024-08-06

.\.venv\Scripts\python.exe -m b1_m3docrag.cli evaluate-audited --input outputs\smoke50_openai_extracted.jsonl --registry audit\smoke50_page_corrections.json --output outputs\smoke50_audited_openai_metrics.json --prediction-field api_extracted_answer
```

These results use the official GPT-4o extraction stage, but the audited 50-sample
subset is still not a full official-leaderboard submission.

## Recovery and model pinning

- Rerun the same command after a timeout or rate limit; completed rows are kept.
- Do not use `--force` unless you intentionally want to pay to regenerate every row.
- The benchmark repository uses the `gpt-4o` alias. This project pins
  `gpt-4o-2024-08-06` so the API model does not drift during the experiment.
