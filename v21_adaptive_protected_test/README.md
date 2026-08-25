# V2.1 Adaptive Protected Retrieval

CPU-only policy development using frozen validation-150 ColPali and BGE full rankings.

```powershell
python v21_adaptive_protected_test/src/prepare_v21.py
python -m unittest discover -s v21_adaptive_protected_test/tests -v
# Commit the preparation artifacts before continuing.
python v21_adaptive_protected_test/src/run_v21.py
```

No retriever, reader, GPU, or API is invoked.
