# V2.0 Protected Fixed Multimodal Expansion

CPU-only retrieval analysis over frozen validation-150 rankings. P1 preserves
ColPali ranks 1-3 and fills slots 4-5 with the first unique pages from the
frozen BGE-M3 full ranking. It does not load or rerun either retriever.

The fair primary comparison is ColPali top-5 versus P1 C3+B2 at the same
five-page budget. Validation-150 is an exposed development population, not a
final held-out test set.

Run from the workspace root:

```powershell
b1_m3docrag_test\.venv\Scripts\python.exe -m unittest discover -s v20_protected_fixed_test\tests -v
b1_m3docrag_test\.venv\Scripts\python.exe v20_protected_fixed_test\src\run_v20.py
b1_m3docrag_test\.venv\Scripts\python.exe -m unittest discover -s v20_protected_fixed_test\tests -v
```

