# F1.3 Oracle64 + retrieval/reader error decomposition

Diagnostic-only milestone built from the immutable `f12-final-reader64-v1` tag.
It does not tune retrieval, reader, evaluator, page budgets, or official scores.

## Commands

```powershell
.\b1_m3docrag_test\.venv\Scripts\python.exe f13_oracle_decomposition_test\src\prepare_f13.py
.\b1_m3docrag_test\.venv\Scripts\python.exe -m unittest discover -s f13_oracle_decomposition_test\tests -v
.\b1_m3docrag_test\.venv\Scripts\python.exe f13_oracle_decomposition_test\src\run_f13.py generate
.\b1_m3docrag_test\.venv\Scripts\python.exe f13_oracle_decomposition_test\src\run_f13.py lock-raw
.\b1_m3docrag_test\.venv\Scripts\python.exe f13_oracle_decomposition_test\src\run_f13.py extract
.\b1_m3docrag_test\.venv\Scripts\python.exe f13_oracle_decomposition_test\src\finalize_f13.py
```

The raw Oracle lock must be committed before `extract` is allowed to call the API.

