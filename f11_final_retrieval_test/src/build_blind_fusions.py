from __future__ import annotations

import json
import statistics
import sys
import time
import tracemalloc
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from f11.config import CACHE, OUTPUTS, P1, RRF, S3
from f11.io_utils import canonical_sha, ranking_hash, read_json, read_jsonl, write_json, write_jsonl
from f11.rankings import equal_rrf, protected_p1, s3, validate_full_row


def full_row(source: dict, pages: list[int], scores: list[float | None], config: dict) -> dict:
    return {"sample_id": source["sample_id"], "doc_id": source["doc_id"],
            "question_hash": source["question_hash"], "page_count": source["page_count"],
            "ordered_pages": pages, "scores": scores, "model_config_sha256": canonical_sha(config),
            "ranking_sha256": ranking_hash(source["sample_id"], source["doc_id"], pages, scores)}


def main() -> None:
    bge = read_jsonl(OUTPUTS / "f11_bge_full_rankings.jsonl")
    colpali = read_jsonl(OUTPUTS / "f11_colpali_full_rankings.jsonl")
    if len(bge) != 150 or len(colpali) != 150:
        raise RuntimeError("Blind base rankings incomplete")
    availability = read_json(OUTPUTS / "f11_text_availability.json")
    text_by_doc = {row["doc_id"]: bool(row["text_available"]) for row in availability["documents"]}
    c3_rows, c5_rows, rrf_rows, p1_rows, p1_pages, s3_rows, s3_pages = [], [], [], [], [], [], []
    rrf_ms, p1_ms, s3_ms = [], [], []
    tracemalloc.start()
    for left, right in zip(bge, colpali):
        validate_full_row(left); validate_full_row(right)
        identity = (left["sample_id"], left["doc_id"], left["question_hash"], left["page_count"])
        if identity != (right["sample_id"], right["doc_id"], right["question_hash"], right["page_count"]):
            raise RuntimeError("Blind BGE/ColPali alignment mismatch")
        bpages, cpages = left["ordered_pages"], right["ordered_pages"]
        common = {"sample_id": right["sample_id"], "doc_id": right["doc_id"],
                  "question_hash": right["question_hash"], "page_count": right["page_count"]}
        c3_rows.append({**common, "selected_budget": min(3, right["page_count"]), "selected_pages": cpages[:3],
                        "source_ranking_sha256": right["ranking_sha256"]})
        c5_rows.append({**common, "selected_budget": min(5, right["page_count"]), "selected_pages": cpages[:5],
                        "source_ranking_sha256": right["ranking_sha256"]})

        started = time.perf_counter()
        fused_pages, fused_scores = equal_rrf(bpages, cpages)
        rrf_ms.append((time.perf_counter() - started) * 1000)
        rrf_rows.append(full_row(right, fused_pages, fused_scores, RRF))

        started = time.perf_counter()
        protected = protected_p1(cpages, bpages)
        p1_ms.append((time.perf_counter() - started) * 1000)
        p1_rows.append(full_row(right, protected["full_pages"], [None] * len(protected["full_pages"]), P1))
        p1_pages.append({**common, "selected_budget": min(5, right["page_count"]),
                         "selected_pages": protected["selected_pages"],
                         "protected_colpali_pages": protected["protected_pages"],
                         "bge_added_pages": protected["bge_added_pages"],
                         "fallback_pages": protected["fallback_pages"]})

        started = time.perf_counter()
        available = text_by_doc[right["doc_id"]]
        selected_full = s3(available, cpages, protected["full_pages"])
        s3_ms.append((time.perf_counter() - started) * 1000)
        s3_rows.append(full_row(right, selected_full, [None] * len(selected_full), S3))
        s3_pages.append({**common, "text_available": available, "branch": "P1" if available else "C5",
                         "selected_budget": min(5, right["page_count"]), "selected_pages": selected_full[:5]})
    _, peak = tracemalloc.get_traced_memory(); tracemalloc.stop()
    write_jsonl(OUTPUTS / "f11_c3_pages.jsonl", c3_rows)
    write_jsonl(OUTPUTS / "f11_c5_pages.jsonl", c5_rows)
    write_jsonl(OUTPUTS / "f11_equal_rrf_full_rankings.jsonl", rrf_rows)
    write_jsonl(OUTPUTS / "f11_p1_full_rankings.jsonl", p1_rows)
    write_jsonl(OUTPUTS / "f11_p1_pages.jsonl", p1_pages)
    write_jsonl(OUTPUTS / "f11_s3_full_rankings.jsonl", s3_rows)
    write_jsonl(OUTPUTS / "f11_s3_pages.jsonl", s3_pages)
    telemetry = {"gpu_used": False, "model_loaded": False, "queries": 150,
                 "rrf_average_ms": statistics.fmean(rrf_ms), "rrf_max_ms": max(rrf_ms),
                 "p1_average_ms": statistics.fmean(p1_ms), "p1_max_ms": max(p1_ms),
                 "s3_average_ms": statistics.fmean(s3_ms), "s3_max_ms": max(s3_ms),
                 "python_tracemalloc_peak_mb": peak / 1024**2}
    write_json(OUTPUTS / "f11_fusion_telemetry.json", telemetry)
    example = s3_pages[0]
    page_idx = example["selected_pages"][0]
    write_json(OUTPUTS / "f11_evidence_schema_example.json", {
        "document_id": example["doc_id"], "page_idx": page_idx, "page_number": page_idx + 1,
        "retriever": "s3", "rank": 1, "score": None,
        "page_image_path": str((CACHE / "pages_144dpi" / example["doc_id"] / f"page_{page_idx:04d}.png").resolve()),
        "text_available": example["text_available"],
        "convention": "page_idx is canonical zero-based; page_number is display-only one-based",
    })
    print(json.dumps(telemetry, indent=2))


if __name__ == "__main__":
    main()
