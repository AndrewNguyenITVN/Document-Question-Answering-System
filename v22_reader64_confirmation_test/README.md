# V2.2 Reader64 confirmation

Restartable stages:

```powershell
python v22_reader64_confirmation_test/src/prepare_v22.py
# Commit before first prediction.
b1_m3docrag_test\.venv\Scripts\python.exe v22_reader64_confirmation_test\src\run_v22.py generate --system c3
b1_m3docrag_test\.venv\Scripts\python.exe v22_reader64_confirmation_test\src\run_v22.py generate --system c5
b1_m3docrag_test\.venv\Scripts\python.exe v22_reader64_confirmation_test\src\run_v22.py generate --system p1
python v22_reader64_confirmation_test\src\run_v22.py build-s3
b1_m3docrag_test\.venv\Scripts\python.exe v22_reader64_confirmation_test\src\run_v22.py extract --system c3
```

Run extraction for c5 and p1, build S3 extraction by validated reuse, then run `analyze` and `verify`.
