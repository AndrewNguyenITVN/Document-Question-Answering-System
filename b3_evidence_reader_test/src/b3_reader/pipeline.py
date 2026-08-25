from __future__ import annotations

import json
import statistics
import time
from pathlib import Path

import torch

from .config import (
    DIRECT_CONTROL_MAX_NEW_TOKENS, EVIDENCE_EXTRACTION_MAX_NEW_TOKENS,
    EXTRACTION_PROMPT, MAX_PIXELS, READER_BITS, READER_MODEL,
    SYNTHESIS_MAX_NEW_TOKENS, SYNTHESIS_PROMPT, VISUAL_TOKENS_PER_PAGE,
)
from .evidence import (
    load_prompts, parse_evidence_json, prompt_metadata, render_extraction_prompt,
    render_synthesis_prompt, serialize_evidence_pool,
)
from .io_utils import read_jsonl, write_json, write_jsonl
from .reader import FrozenQwenReader


def validate_population(rows: list[dict]) -> None:
    if len(rows) != 37 or len({row["sample_id"] for row in rows}) != 37:
        raise ValueError("B3 requires the exact 37-sample frozen Oracle population")
    for row in rows:
        pages, paths = row["audited_gold_pages"], row["gold_image_paths"]
        if pages != sorted(pages) or len(pages) != len(paths):
            raise ValueError(f"Gold page order/path mismatch for {row['sample_id']}")
        for page_idx, image_path in zip(pages, paths):
            if Path(image_path).name != f"page_{page_idx:04d}.png" or not Path(image_path).is_file():
                raise FileNotFoundError(f"Gold page mapping failure for {row['sample_id']}: {image_path}")


def base_row(source: dict) -> dict:
    return {
        key: source[key] for key in (
            "sample_id", "doc_id", "question", "raw_gold_pages", "audited_gold_pages",
            "correction_applied", "correction_status", "gold_answer", "evidence_sources",
            "answer_format", "number_of_gold_pages", "gold_image_paths",
        )
    }


def run_direct_control(frozen_path: Path, output_path: Path) -> None:
    sources = read_jsonl(frozen_path)
    validate_population(sources)
    reader = FrozenQwenReader(READER_MODEL, MAX_PIXELS)
    rows = []
    for source in sources:
        row = {**base_row(source), "prediction": "", "reader_model": READER_MODEL, "reader_bits": READER_BITS,
               "visual_tokens_per_page": VISUAL_TOKENS_PER_PAGE, "max_pixels": MAX_PIXELS,
               "max_new_tokens": DIRECT_CONTROL_MAX_NEW_TOKENS, "do_sample": False,
               "model_parameter_devices": reader.parameter_devices, "error": None}
        try:
            prediction, telemetry = reader.direct_answer(source["question"], source["gold_image_paths"], DIRECT_CONTROL_MAX_NEW_TOKENS)
            row.update({"prediction": prediction, **telemetry})
        except RuntimeError as exc:
            row.update({"error": f"{type(exc).__name__}: {exc}", "oom": "out of memory" in str(exc).lower()})
        rows.append(row)
        write_jsonl(output_path, rows)
        print(json.dumps({"phase": "direct_control", "sample_id": row["sample_id"], "prediction": row["prediction"], "error": row["error"]}, ensure_ascii=False))
    if any(row["error"] for row in rows):
        raise RuntimeError("Direct-Control contains failures; preserved output is not silently filtered")


def run_structured(frozen_path: Path, output_path: Path) -> None:
    sources = read_jsonl(frozen_path)
    validate_population(sources)
    extraction_template, synthesis_template = load_prompts()
    meta = prompt_metadata()
    reader = FrozenQwenReader(READER_MODEL, MAX_PIXELS)
    rows = []
    for source in sources:
        pages = []
        for page_idx, image_path in zip(source["audited_gold_pages"], source["gold_image_paths"]):
            rendered = render_extraction_prompt(extraction_template, source["question"], page_idx)
            page_record = {"page_idx": page_idx, "image_path": image_path, "raw_output": "", "parsed": None,
                           "parse_success": False, "parse_error": None, "attempts": 1}
            try:
                raw, telemetry = reader.extract_page(rendered, image_path, EVIDENCE_EXTRACTION_MAX_NEW_TOKENS)
                page_record.update({"raw_output": raw, **telemetry})
                try:
                    page_record["parsed"] = parse_evidence_json(raw, page_idx)
                    page_record["parse_success"] = True
                except ValueError as exc:
                    page_record["parse_error"] = str(exc)
            except RuntimeError as exc:
                page_record.update({"generation_error": f"{type(exc).__name__}: {exc}", "oom": "out of memory" in str(exc).lower()})
            pages.append(page_record)
        evidence_pool = serialize_evidence_pool(pages)
        synthesis_input = render_synthesis_prompt(synthesis_template, source["question"], source["answer_format"], evidence_pool)
        row = {
            **base_row(source), "reader_model": READER_MODEL, "reader_bits": READER_BITS,
            "model_parameter_devices": reader.parameter_devices,
            "evidence_extraction_config": {"one_image_per_call": True, "max_new_tokens": EVIDENCE_EXTRACTION_MAX_NEW_TOKENS,
                                           "visual_tokens_per_page": VISUAL_TOKENS_PER_PAGE, "max_pixels": MAX_PIXELS,
                                           "do_sample": False, "prompt_sha256": meta["extraction_prompt_sha256"]},
            "page_evidence": pages, "evidence_pool_text": evidence_pool,
            "synthesis_config": {"text_only": True, "image_count": 0, "max_new_tokens": SYNTHESIS_MAX_NEW_TOKENS,
                                 "do_sample": False, "prompt_sha256": meta["synthesis_prompt_sha256"]},
            "final_raw_prediction": "", "prediction": "", "synthesis_input_text": synthesis_input,
            "synthesis_ms": 0.0, "error": None,
        }
        try:
            prediction, telemetry = reader.synthesize_text(synthesis_input, SYNTHESIS_MAX_NEW_TOKENS)
            row.update({"final_raw_prediction": prediction, "prediction": prediction,
                        "synthesis_ms": telemetry.pop("generation_ms"),
                        "synthesis_max_cuda_memory_allocated_mb": telemetry["max_cuda_memory_allocated_mb"],
                        "synthesis_max_cuda_memory_reserved_mb": telemetry["max_cuda_memory_reserved_mb"]})
        except RuntimeError as exc:
            row.update({"error": f"{type(exc).__name__}: {exc}", "oom": "out of memory" in str(exc).lower()})
        rows.append(row)
        write_jsonl(output_path, rows)
        print(json.dumps({"phase": "structured", "sample_id": row["sample_id"], "parse_failures": sum(not p["parse_success"] for p in pages), "prediction": row["prediction"], "error": row["error"]}, ensure_ascii=False))
    if any(row["error"] for row in rows):
        raise RuntimeError("Structured run contains generation failures; preserved output is not silently filtered")


def resource_summary(direct_path: Path, structured_path: Path, output_path: Path) -> dict:
    direct, structured = read_jsonl(direct_path), read_jsonl(structured_path)
    extraction_calls = [page for row in structured for page in row["page_evidence"]]
    total_ms = [sum(float(p.get("generation_ms", 0)) for p in row["page_evidence"]) + float(row["synthesis_ms"]) for row in structured]
    quantiles = statistics.quantiles(total_ms, n=20) if len(total_ms) >= 20 else []
    result = {
        "direct_control": {
            "average_generation_ms": statistics.fmean(float(r["generation_ms"]) for r in direct),
            "max_generation_ms": max(float(r["generation_ms"]) for r in direct),
            "max_cuda_memory_allocated_mb": max(float(r["max_cuda_memory_allocated_mb"]) for r in direct),
            "max_cuda_memory_reserved_mb": max(float(r["max_cuda_memory_reserved_mb"]) for r in direct),
            "failures": sum(bool(r.get("error")) for r in direct), "oom": sum(bool(r.get("oom")) for r in direct),
        },
        "extraction": {
            "calls": len(extraction_calls), "average_calls_per_question": len(extraction_calls) / len(structured),
            "average_gold_pages_per_question": len(extraction_calls) / len(structured),
            "average_generation_ms_per_page": statistics.fmean(float(p.get("generation_ms", 0)) for p in extraction_calls),
            "average_generation_ms_per_question": statistics.fmean(sum(float(p.get("generation_ms", 0)) for p in r["page_evidence"]) for r in structured),
            "max_generation_ms": max(float(p.get("generation_ms", 0)) for p in extraction_calls),
            "max_cuda_memory_allocated_mb": max(float(p.get("max_cuda_memory_allocated_mb", 0)) for p in extraction_calls),
            "max_cuda_memory_reserved_mb": max(float(p.get("max_cuda_memory_reserved_mb", 0)) for p in extraction_calls),
            "parse_failures": sum(not p.get("parse_success") for p in extraction_calls),
            "generation_failures": sum(bool(p.get("generation_error")) for p in extraction_calls),
            "oom": sum(bool(p.get("oom")) for p in extraction_calls),
        },
        "synthesis": {
            "average_ms": statistics.fmean(float(r["synthesis_ms"]) for r in structured),
            "max_ms": max(float(r["synthesis_ms"]) for r in structured),
            "max_cuda_memory_allocated_mb": max(float(r["synthesis_max_cuda_memory_allocated_mb"]) for r in structured),
            "max_cuda_memory_reserved_mb": max(float(r["synthesis_max_cuda_memory_reserved_mb"]) for r in structured),
            "failures": sum(bool(r.get("error")) for r in structured), "oom": sum(bool(r.get("oom")) for r in structured),
        },
        "total_structured_per_question": {
            "average_ms": statistics.fmean(total_ms), "p50_ms": statistics.median(total_ms),
            "p95_ms": quantiles[18] if quantiles else max(total_ms), "max_ms": max(total_ms),
        },
        "gpu": torch.cuda.get_device_name(0) if torch.cuda.is_available() else "cpu",
        "cuda_metrics_note": "CUDA allocator allocated/reserved metrics; not a claim of physical dedicated VRAM usage under Windows WDDM.",
    }
    write_json(output_path, result)
    return result
