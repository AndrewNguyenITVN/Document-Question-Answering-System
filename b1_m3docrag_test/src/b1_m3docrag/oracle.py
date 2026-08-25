from __future__ import annotations

import json
from pathlib import Path

import torch

from .config import DATASET_ROOT, PAGES_ROOT, READER_MODEL
from .dataset import MMLongBenchDoc
from .gpu import peak_cuda_allocated_mb, peak_cuda_reserved_mb, peak_vram_mb, reset_peak_vram
from .io_utils import read_jsonl, write_jsonl
from .pages import page_image_path
from .reader import QwenReader


def load_registry(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def oracle_population(dataset_root: Path, registry_path: Path) -> tuple[list, dict]:
    ds = MMLongBenchDoc(dataset_root)
    registry = load_registry(registry_path)
    valid, unanswerable, invalid = [], [], []
    for sample_id, audit in registry["samples"].items():
        sample = ds.by_id[sample_id]
        if audit["status"] == "unanswerable_no_evidence":
            unanswerable.append(sample_id)
        elif not audit.get("include_in_retrieval_metrics", False) or not audit["resolved_pages"]:
            invalid.append({"sample_id": sample_id, "reason": audit["status"], "note": audit["audit_note"]})
        else:
            valid.append(sample)
    report = {
        "total_samples": len(registry["samples"]),
        "answerable_oracle_samples": len(valid),
        "unanswerable_samples_excluded_from_oracle": len(unanswerable),
        "unanswerable_sample_ids": unanswerable,
        "samples_with_invalid_or_missing_evidence": len(invalid),
        "invalid_or_missing_samples": invalid,
        "registry": str(registry_path.resolve()),
    }
    return valid, report


def generate_oracle(
    dataset_root: Path,
    registry_path: Path,
    pages_root: Path,
    output_path: Path,
    population_output: Path,
    model_name: str = READER_MODEL,
    visual_tokens_per_page: int = 512,
    max_new_tokens: int = 32,
    selected_ids: set[str] | None = None,
    require_all_cuda: bool = False,
) -> None:
    samples, population = oracle_population(dataset_root, registry_path)
    if selected_ids is not None:
        samples = [sample for sample in samples if sample.sample_id in selected_ids]
        missing = sorted(selected_ids - {sample.sample_id for sample in samples})
        if missing:
            raise ValueError(f"Selected IDs are not valid answerable Oracle samples: {missing}")
        population["resolution_subset_samples"] = len(samples)
        population["resolution_subset_sample_ids"] = [sample.sample_id for sample in samples]
    population_output.parent.mkdir(parents=True, exist_ok=True)
    population_output.write_text(json.dumps(population, indent=2, ensure_ascii=False), encoding="utf-8")

    registry = load_registry(registry_path)
    existing = read_jsonl(output_path) if output_path.exists() else []
    completed_ids = {row["sample_id"] for row in existing}
    rows = list(existing)
    if len(completed_ids) == len(samples):
        print(json.dumps({"status": "already_complete", "samples": len(rows), "output": str(output_path)}))
        return

    reader = QwenReader(model_name, max_pixels=visual_tokens_per_page * 28 * 28)
    parameter_devices = sorted({str(parameter.device) for parameter in reader.model.parameters()})
    if require_all_cuda and any(not device.startswith("cuda") for device in parameter_devices):
        raise RuntimeError(
            "Primary reader ablation forbids CPU offload; model parameter devices are "
            + ", ".join(parameter_devices)
        )
    for sample in samples:
        if sample.sample_id in completed_ids:
            continue
        audit = registry["samples"][sample.sample_id]
        audited_pages = sorted(int(page) for page in audit["resolved_pages"])
        image_paths = [str(page_image_path(sample.doc_id, page, pages_root)) for page in audited_pages]
        for page, image_path in zip(audited_pages, image_paths):
            expected = pages_root / sample.doc_id / f"page_{page:04d}.png"
            if Path(image_path).resolve() != expected.resolve() or not expected.is_file():
                raise FileNotFoundError(f"Oracle page mapping failed for {sample.sample_id}: {expected}")
        row = {
            "sample_id": sample.sample_id,
            "doc_id": sample.doc_id,
            "question": sample.question,
            "raw_gold_pages": list(sample.evidence_pages),
            "audited_gold_pages": audited_pages,
            "correction_applied": list(sample.evidence_pages) != audited_pages,
            "correction_status": audit["status"],
            "gold_answer": sample.answer,
            "evidence_sources": sample.evidence_sources,
            "answer_format": sample.answer_format,
            "number_of_gold_pages": len(audited_pages),
            "gold_image_paths": image_paths,
            "prediction": "",
            "generation_ms": 0.0,
            "peak_vram_mb": peak_vram_mb(),
            "reader_model": model_name,
            "reader_bits": 4,
            "visual_tokens_per_page": visual_tokens_per_page,
            "max_new_tokens": max_new_tokens,
            "do_sample": False,
            "model_parameter_devices": parameter_devices,
        }
        try:
            reset_peak_vram()
            prediction, elapsed, peak = reader.answer(sample.question, image_paths, max_new_tokens)
            row.update({
                "prediction": prediction,
                "generation_ms": elapsed,
                "peak_vram_mb": peak,
                "max_cuda_memory_allocated_mb": peak_cuda_allocated_mb(),
                "max_cuda_memory_reserved_mb": peak_cuda_reserved_mb(),
            })
        except RuntimeError as exc:
            message = str(exc)
            row["error"] = message
            row["oom"] = "out of memory" in message.lower()
            row["max_cuda_memory_allocated_mb"] = peak_cuda_allocated_mb()
            row["max_cuda_memory_reserved_mb"] = peak_cuda_reserved_mb()
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
        rows.append(row)
        write_jsonl(output_path, rows)
        print(json.dumps({"sample_id": sample.sample_id, "gold_pages": audited_pages, "prediction": row["prediction"], "error": row.get("error")}, ensure_ascii=False))
