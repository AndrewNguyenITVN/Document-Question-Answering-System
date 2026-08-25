# V1.1/V1.2 validation retrieval

Retrieval-only external validation of the frozen B0 (BGE-M3), B1
(ColPali), and B2 (equal-weight page-level RRF) protocols on the audited,
document-disjoint validation-150 population.

This project reads previous baseline implementations and the frozen population
as immutable inputs. It does not run Qwen, GPT-4o, OCR, reranking, or agents.

## Reproduce

Run from the workspace root in PowerShell. The two model snapshots must already
exist in the Hugging Face cache; execution is deliberately offline.

```powershell
b0_bge_m3_test\.venv\Scripts\python.exe validation_retrieval_v11_test\src\run_b0.py index
b0_bge_m3_test\.venv\Scripts\python.exe validation_retrieval_v11_test\src\run_b0.py retrieve
b1_m3docrag_test\.venv\Scripts\python.exe validation_retrieval_v11_test\src\run_b1.py render
$env:HF_HUB_OFFLINE='1'
$env:TRANSFORMERS_OFFLINE='1'
b1_m3docrag_test\.venv\Scripts\python.exe validation_retrieval_v11_test\src\run_b1.py embed
b1_m3docrag_test\.venv\Scripts\python.exe validation_retrieval_v11_test\src\run_b1.py retrieve
b1_m3docrag_test\.venv\Scripts\python.exe validation_retrieval_v11_test\src\analyze.py
b1_m3docrag_test\.venv\Scripts\python.exe -m unittest discover -s validation_retrieval_v11_test\tests -v
```

The render and embedding caches are ignored by Git. All full rankings, metrics,
paired analyses, telemetry, hashes, acceptance evidence, and the final report
are versioned under `outputs/` and the project root.
