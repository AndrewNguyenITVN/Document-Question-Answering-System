# R1 — Qwen3-VL-8B Reader Upgrade

Supplementary, post-confirmatory reader-only study on the frozen final150
population. Retrieval, page order, page images, historical scores, deployment
policy, and all historical projects remain read-only.

The scientific comparisons are:

- Qwen3-VL-8B NF4 C3 versus frozen Qwen2.5-VL-3B NF4 C3.
- Qwen3-VL-8B NF4 C4 versus Qwen3-VL-8B NF4 C3.

The technical gate must pass before `R1_PREREGISTERED_CONFIG.json` is created.
If C3 is infeasible, the experiment stops. If only C4 is infeasible, C3 may be
completed and C4 is reported as hardware-infeasible without changing inputs.

## Commands

Run all commands from the workspace root with the isolated interpreter:

```powershell
qwen3_reader_upgrade\.venv\Scripts\python.exe qwen3_reader_upgrade\scripts\verify_frozen.py
qwen3_reader_upgrade\.venv\Scripts\python.exe qwen3_reader_upgrade\scripts\verify_model.py
qwen3_reader_upgrade\.venv\Scripts\python.exe qwen3_reader_upgrade\scripts\run_feasibility.py
qwen3_reader_upgrade\.venv\Scripts\python.exe qwen3_reader_upgrade\scripts\preregister.py
qwen3_reader_upgrade\.venv\Scripts\python.exe qwen3_reader_upgrade\scripts\run_reader.py C3
qwen3_reader_upgrade\.venv\Scripts\python.exe qwen3_reader_upgrade\scripts\lock_raw.py C3
qwen3_reader_upgrade\.venv\Scripts\python.exe qwen3_reader_upgrade\scripts\run_reader.py C4
qwen3_reader_upgrade\.venv\Scripts\python.exe qwen3_reader_upgrade\scripts\lock_raw.py C4
qwen3_reader_upgrade\.venv\Scripts\python.exe qwen3_reader_upgrade\scripts\run_evaluator.py
qwen3_reader_upgrade\.venv\Scripts\python.exe qwen3_reader_upgrade\scripts\finalize_r1.py
```

