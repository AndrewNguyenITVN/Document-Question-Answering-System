# F1.1 final held-out retrieval evaluation

Confirmatory, retrieval-only evaluation on the immutable F1.0 population.

The project must not run Reader64, Qwen, GPT/API extraction, Oracle, OCR,
agents, or BEAI integration. Blind rankings are persisted and committed before
the audited gold overlay is loaded for scoring.

## Frozen two-phase commands

Run from the workspace root. BGE and ColPali intentionally use their existing
pinned, separate environments.

```powershell
python f11_final_retrieval_test/src/prepare_preflight.py
python f11_final_retrieval_test/src/finalize_preflight.py
python f11_final_retrieval_test/src/prepare_blind_input.py

b0_bge_m3_test/.venv/Scripts/python.exe f11_final_retrieval_test/src/run_bge.py index
b0_bge_m3_test/.venv/Scripts/python.exe f11_final_retrieval_test/src/run_bge.py retrieve

b1_m3docrag_test/.venv/Scripts/python.exe f11_final_retrieval_test/src/run_colpali.py render
b1_m3docrag_test/.venv/Scripts/python.exe f11_final_retrieval_test/src/run_colpali.py embed
b1_m3docrag_test/.venv/Scripts/python.exe f11_final_retrieval_test/src/run_colpali.py retrieve

python f11_final_retrieval_test/src/build_blind_fusions.py
python f11_final_retrieval_test/src/lock_raw_rankings.py
```

Commit `outputs/F11_RAW_RANKINGS_LOCK.json` and all raw ranking artifacts before
running Phase B:

```powershell
b1_m3docrag_test/.venv/Scripts/python.exe f11_final_retrieval_test/src/evaluate_f11.py
b1_m3docrag_test/.venv/Scripts/python.exe -m unittest discover -s f11_final_retrieval_test/tests -v
b1_m3docrag_test/.venv/Scripts/python.exe -m pip check
```

Stop after F1.1 results are committed. Do not start Reader64 automatically.
