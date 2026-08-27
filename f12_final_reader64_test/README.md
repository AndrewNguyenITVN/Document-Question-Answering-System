# F1.2 Final Reader64

Confirmatory Reader64 evaluation of the exact frozen F1.1 C3, C5, and S3 page lists. This project does not rerun retrieval or modify BE/BEAI/FE.

```powershell
.\b1_m3docrag_test\.venv\Scripts\python.exe f12_final_reader64_test\src\prepare_f12.py
python -m unittest discover -s f12_final_reader64_test\tests -v

.\b1_m3docrag_test\.venv\Scripts\python.exe f12_final_reader64_test\src\run_f12.py generate C3
.\b1_m3docrag_test\.venv\Scripts\python.exe f12_final_reader64_test\src\run_f12.py generate C5
.\b1_m3docrag_test\.venv\Scripts\python.exe f12_final_reader64_test\src\run_f12.py generate S3
.\b1_m3docrag_test\.venv\Scripts\python.exe f12_final_reader64_test\src\run_f12.py lock-raw

# Commit the raw lock before the following commands.
.\b1_m3docrag_test\.venv\Scripts\python.exe f12_final_reader64_test\src\run_f12.py extract C3
.\b1_m3docrag_test\.venv\Scripts\python.exe f12_final_reader64_test\src\run_f12.py extract C5
.\b1_m3docrag_test\.venv\Scripts\python.exe f12_final_reader64_test\src\run_f12.py extract S3
.\b1_m3docrag_test\.venv\Scripts\python.exe f12_final_reader64_test\src\finalize_f12.py
python -m unittest discover -s f12_final_reader64_test\tests -v
```

Generation and extraction append one JSONL record after every completed sample and safely resume from the exact prefix.

