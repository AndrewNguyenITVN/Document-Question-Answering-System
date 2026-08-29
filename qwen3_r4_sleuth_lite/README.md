# R4.0 SLEUTH-Lite technical feasibility gate

This package runs a non-final150, technical-only feasibility gate for the
two-call SLEUTH-Lite lifecycle and its one-call direct-C5 technical control.
It does not contain an evaluator or quality-scoring code.

Use the frozen Qwen3 environment:

```powershell
.\qwen3_reader_upgrade\.venv\Scripts\python.exe -m pytest qwen3_r4_sleuth_lite\tests
.\qwen3_reader_upgrade\.venv\Scripts\python.exe qwen3_r4_sleuth_lite\scripts\prepare_r4_technical.py
.\qwen3_reader_upgrade\.venv\Scripts\python.exe qwen3_r4_sleuth_lite\scripts\run_r4_technical.py
.\qwen3_reader_upgrade\.venv\Scripts\python.exe qwen3_r4_sleuth_lite\scripts\finalize_r4_technical.py
```

The runner uses local model files only and never reads gold answers during
generation. The finalizer evaluates format, lifecycle, resource, and latency
requirements only.

