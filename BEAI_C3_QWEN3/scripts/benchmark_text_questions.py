"""Evaluate paragraph-only questions against the live two-PDF validation corpus."""
from __future__ import annotations

import json
from pathlib import Path
import statistics
import time

import requests


API = "http://127.0.0.1:8000"
USER = "two-pdf-performance-20260909"
OUTPUT = Path(r"D:\BEAI_C3_QWEN3\validation\text-question-performance.json")

QUESTIONS = [
    {
        "documentId": 920001,
        "question": "Which three kinds of visual elements are described as critical in the abstract?",
        "expected": ["figures", "tables", "forms"],
        "expectedPage": 1,
    },
    {
        "documentId": 920001,
        "question": "Which library does the proposed pipeline use to parse each PDF page?",
        "expected": ["pymupdf"],
        "expectedPage": 2,
    },
    {
        "documentId": 920001,
        "question": "What two kinds of cues are combined to associate captions with visual elements?",
        "expected": ["layout", "semantic"],
        "expectedPage": 2,
    },
    {
        "documentId": 920002,
        "question": "What are the two types of datasets that make up pdfQA?",
        "expected": ["synpdfqa", "realpdfqa"],
        "expectedPage": 2,
    },
    {
        "documentId": 920002,
        "question": "Which four categories of input documents are sampled to create syn-pdfQA?",
        "expected": ["financial", "research", "books", "sustainability"],
        "expectedPage": 2,
    },
    {
        "documentId": 920002,
        "question": "How many complexity dimensions are used to differentiate the QA pairs in pdfQA?",
        "expected": ["ten"],
        "expectedPage": 1,
    },
]


def compact(value: str) -> str:
    return "".join(character for character in value.lower() if character.isalnum())


def main() -> None:
    health = requests.get(API + "/ai/health", timeout=30)
    health.raise_for_status()
    report = {"health": health.json(), "questions": []}

    for sequence, case in enumerate(QUESTIONS, 1):
        started = time.perf_counter()
        response = requests.post(
            API + "/ai/rag/ask",
            json={
                "userId": USER,
                "documentIds": [case["documentId"]],
                "question": case["question"],
            },
            timeout=900,
        )
        response.raise_for_status()
        result = response.json()
        elapsed = round(time.perf_counter() - started, 3)
        normalized = compact(result["answer"])
        pages = [source.get("pageNumber") for source in result.get("sources", [])]
        item = {
            "sequence": sequence,
            **case,
            "answer": result["answer"],
            "answerPass": all(compact(token) in normalized for token in case["expected"]),
            "sourcePages": pages,
            "pageHitAt3": case["expectedPage"] in pages,
            "scores": [source.get("score") for source in result.get("sources", [])],
            "endToEndSeconds": elapsed,
        }
        report["questions"].append(item)
        OUTPUT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(item, ensure_ascii=False), flush=True)

    latencies = [case["endToEndSeconds"] for case in report["questions"]]
    report["summary"] = {
        "questions": len(report["questions"]),
        "answerAccuracy": sum(case["answerPass"] for case in report["questions"]) / len(report["questions"]),
        "pageHitAt3": sum(case["pageHitAt3"] for case in report["questions"]) / len(report["questions"]),
        "meanEndToEndSeconds": round(statistics.mean(latencies), 3),
        "medianEndToEndSeconds": round(statistics.median(latencies), 3),
    }
    OUTPUT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"summary": report["summary"]}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
