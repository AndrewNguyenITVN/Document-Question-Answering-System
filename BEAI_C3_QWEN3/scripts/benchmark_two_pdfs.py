"""Run a small, reproducible real-PDF performance check against the live API."""
from __future__ import annotations

import json
from pathlib import Path
import statistics
import time

import requests

API = "http://127.0.0.1:8000"
USER = "two-pdf-performance-20260909"
ROOT = Path(r"C:\Users\Admin\Documents\LuanVan\Code")
DEPLOYMENT = Path(r"D:\BEAI_C3_QWEN3")
OUTPUT = DEPLOYMENT / "validation" / "two-pdf-performance.json"

DOCUMENTS = [
    {
        "id": 920001,
        "name": "Lightweight PDF Visual Element Parsing",
        "path": ROOT / "paper" / "22-lightweight-pdf-visual-parsing" / "original.pdf",
        "questions": [
            {
                "question": "According to Table 1, what caption similarity and table bounding-box accuracy does the proposed PDF parser achieve?",
                "expected": ["0.93", "96"],
                "expectedPage": 6,
            },
            {
                "question": "By what factor does the proposed system reduce latency?",
                "expected": ["2"],
                "expectedPage": 1,
            },
        ],
    },
    {
        "id": 920002,
        "name": "pdfQA",
        "path": ROOT / "paper" / "04-pdfqa" / "original.pdf",
        "questions": [
            {
                "question": "After filtering, how many QA pairs remain in syn-pdfQA and real-pdfQA, respectively?",
                "expected": ["1982", "2041"],
                "expectedPage": 3,
            },
            {
                "question": "How many complexity dimensions are used to differentiate the QA pairs in pdfQA?",
                "expected": ["10"],
                "expectedPage": 1,
            },
        ],
    },
]


def compact(value: str) -> str:
    return "".join(character for character in value.lower() if character.isalnum())


def post(path: str, payload: dict, timeout: int = 900):
    response = requests.post(API + path, json=payload, timeout=timeout)
    response.raise_for_status()
    return response.json()


def main():
    report = {
        "configuration": {
            "retriever": "vidore/colpali-v1.2",
            "retrieval": "MaxSim top 3 pages",
            "reader": "Qwen/Qwen3-VL-8B-Instruct",
            "quantization": "NF4 double quantization, BF16 compute",
            "gpu": "NVIDIA GeForce RTX 3060 12 GiB",
        },
        "documents": [],
        "questions": [],
    }
    health = requests.get(API + "/ai/health", timeout=30).json()
    report["health"] = health
    print(json.dumps({"stage": "health", "result": health}, ensure_ascii=False), flush=True)

    for document in DOCUMENTS:
        started = time.perf_counter()
        result = post("/ai/documents/process", {
            "documentId": document["id"],
            "userId": USER,
            "filePath": str(document["path"]),
            "filename": document["path"].name,
            "contentType": "application/pdf",
        })
        elapsed = time.perf_counter() - started
        item = {
            "documentId": document["id"],
            "name": document["name"],
            "path": str(document["path"]),
            "pages": result.get("totalPages"),
            "chunks": len(result.get("chunks", [])),
            "status": result.get("status"),
            "indexSeconds": round(elapsed, 3),
        }
        report["documents"].append(item)
        OUTPUT.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        print(json.dumps({"stage": "index", **item}, ensure_ascii=False), flush=True)
        if result.get("status") != "READY":
            raise RuntimeError(result)

    sequence = 0
    for document in DOCUMENTS:
        for question in document["questions"]:
            sequence += 1
            started = time.perf_counter()
            result = post("/ai/rag/ask", {
                "userId": USER,
                "documentIds": [document["id"]],
                "question": question["question"],
            })
            elapsed = time.perf_counter() - started
            normalized = compact(result["answer"])
            answer_pass = all(compact(expected) in normalized for expected in question["expected"])
            source_pages = [source.get("pageNumber") for source in result.get("sources", [])]
            item = {
                "sequence": sequence,
                "documentId": document["id"],
                "question": question["question"],
                "answer": result["answer"],
                "expectedTokens": question["expected"],
                "answerPass": answer_pass,
                "expectedPage": question["expectedPage"],
                "sourcePages": source_pages,
                "pageHitAt3": question["expectedPage"] in source_pages,
                "scores": [source.get("score") for source in result.get("sources", [])],
                "endToEndSeconds": round(elapsed, 3),
            }
            report["questions"].append(item)
            OUTPUT.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
            print(json.dumps({"stage": "question", **item}, ensure_ascii=False), flush=True)

    latencies = [item["endToEndSeconds"] for item in report["questions"]]
    report["summary"] = {
        "documents": len(DOCUMENTS),
        "pages": sum(item["pages"] for item in report["documents"]),
        "questions": len(report["questions"]),
        "answerAccuracy": sum(item["answerPass"] for item in report["questions"]) / len(report["questions"]),
        "pageHitAt3": sum(item["pageHitAt3"] for item in report["questions"]) / len(report["questions"]),
        "meanEndToEndSeconds": round(statistics.mean(latencies), 3),
        "medianEndToEndSeconds": round(statistics.median(latencies), 3),
        "coldFirstQuerySeconds": latencies[0],
        "warmMeanSeconds": round(statistics.mean(latencies[1:]), 3),
    }
    report["passed"] = all(item["answerPass"] and item["pageHitAt3"] for item in report["questions"])
    OUTPUT.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"stage": "summary", **report["summary"], "passed": report["passed"]}, ensure_ascii=False), flush=True)
    if not report["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
