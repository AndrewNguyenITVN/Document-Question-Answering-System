"""Probe whether two reader misses are caused by ambiguous wording."""
import json
from pathlib import Path
import time

import requests

api = "http://127.0.0.1:8000"
deployed_path = Path(r"D:\BEAI_C3_QWEN3\validation\two-pdf-performance.json")
path = deployed_path if deployed_path.exists() else Path(__file__).resolve().parents[1] / "validation" / "prompt-sensitivity.json"
report = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
cases = [
    {
        "documentId": 920001,
        "question": "Read the Proposed row in Table 1. Return only the values under Cap. sim and Tbl BBA, in that order.",
        "expected": ["093", "96"],
        "expectedPage": 6,
    },
    {
        "documentId": 920002,
        "question": "The abstract states that QA pairs are differentiated in how many complexity dimensions? Answer with the number only.",
        "expected": ["10"],
        "expectedPage": 1,
    },
]
results = []
for case in cases:
    started = time.perf_counter()
    response = requests.post(api + "/ai/rag/ask", json={
        "userId": "two-pdf-performance-20260909",
        "documentIds": [case["documentId"]],
        "question": case["question"],
    }, timeout=900)
    response.raise_for_status()
    payload = response.json()
    normalized = "".join(c for c in payload["answer"].lower() if c.isalnum())
    pages = [source.get("pageNumber") for source in payload.get("sources", [])]
    item = {
        **case,
        "answer": payload["answer"],
        "answerPass": all(expected in normalized for expected in case["expected"]),
        "sourcePages": pages,
        "pageHitAt3": case["expectedPage"] in pages,
        "endToEndSeconds": round(time.perf_counter() - started, 3),
    }
    results.append(item)
    print(json.dumps(item, ensure_ascii=False), flush=True)
report["promptSensitivity"] = results
path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
