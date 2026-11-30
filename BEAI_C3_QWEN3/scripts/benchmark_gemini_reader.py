"""A/B test Gemini as the reader over the exact ColPali top-3 page images."""
from __future__ import annotations

import base64
import json
from pathlib import Path
import statistics
import time

from app.config import get_settings
from app.llm import GeminiClient, OllamaStreamCompletion
from app.schemas import ImageAttachment


DEPLOYMENT = Path(r"D:\BEAI_C3_QWEN3")
VISUAL_ROOT = DEPLOYMENT / "validation" / "two-pdf-rerun-storage" / "visual"
OUTPUT = DEPLOYMENT / "validation" / "gemini-reader-performance.json"

CASES = [
    (920001, "Which three kinds of visual elements are described as critical in the abstract?",
     ["figures", "tables", "forms"], [1, 4, 2]),
    (920001, "Which library does the proposed pipeline use to parse each PDF page?",
     ["pymupdf"], [7, 2, 5]),
    (920001, "What two kinds of cues are combined to associate captions with visual elements?",
     ["layout", "semantic"], [2, 4, 5]),
    (920002, "What are the two types of datasets that make up pdfQA?",
     ["synpdfqa", "realpdfqa"], [2, 1, 4]),
    (920002, "Which four categories of input documents are sampled to create syn-pdfQA?",
     ["financial", "research", "books", "sustainability"], [2, 3, 8]),
    (920002, "How many complexity dimensions are used to differentiate the QA pairs in pdfQA?",
     ["ten"], [2, 1, 8]),
    (920001, "According to Table 1, what caption similarity and table bounding-box accuracy does the proposed PDF parser achieve?",
     ["0.93", "96"], [6, 5, 7]),
]


def compact(value: str) -> str:
    return "".join(character for character in value.lower() if character.isalnum() or character == ".")


def page_image(document_id: int, page: int) -> Path:
    matches = list(VISUAL_ROOT.glob(f"*/{document_id}/*/{page}.png"))
    if len(matches) != 1:
        raise RuntimeError(f"Expected one cached image for document {document_id} page {page}, got {len(matches)}")
    return matches[0]


def main() -> None:
    settings = get_settings().model_copy(update={"llm_provider": "gemini"})
    client = GeminiClient(settings)
    report = {"model": client.model, "cases": []}

    for sequence, (document_id, question, expected, pages) in enumerate(CASES, 1):
        images = []
        for page in pages:
            path = page_image(document_id, page)
            images.append(ImageAttachment(
                name=f"document-{document_id}-page-{page}.png",
                contentType="image/png",
                data=base64.b64encode(path.read_bytes()).decode("ascii"),
            ))
        completion = OllamaStreamCompletion()
        started = time.perf_counter()
        answer = "".join(client.answer_stream(
            question + " Answer briefly and verify every requested term or number against the page images.",
            [], [], thinking=False, images=images, completion=completion,
        )).strip()
        elapsed = round(time.perf_counter() - started, 3)
        normalized = compact(answer)
        item = {
            "sequence": sequence,
            "documentId": document_id,
            "question": question,
            "retrievedPages": pages,
            "expected": expected,
            "answer": answer,
            "answerPass": all(compact(token) in normalized for token in expected),
            "seconds": elapsed,
            "inputTokens": completion.prompt_eval_count,
            "outputTokens": completion.eval_count,
            "finishReason": completion.done_reason,
        }
        report["cases"].append(item)
        OUTPUT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(item, ensure_ascii=False), flush=True)

    latencies = [case["seconds"] for case in report["cases"]]
    report["summary"] = {
        "questions": len(report["cases"]),
        "accuracy": sum(case["answerPass"] for case in report["cases"]) / len(report["cases"]),
        "meanSeconds": round(statistics.mean(latencies), 3),
        "medianSeconds": round(statistics.median(latencies), 3),
        "totalInputTokens": sum(case["inputTokens"] or 0 for case in report["cases"]),
        "totalOutputTokens": sum(case["outputTokens"] or 0 for case in report["cases"]),
    }
    OUTPUT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"summary": report["summary"]}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
