from __future__ import annotations

import statistics
from collections import Counter
from datetime import datetime, timezone

from .config import CORRECTIONS, F12_OUTPUTS, ORACLE_INPUTS, OUTPUTS, PAGE_ROOT, POPULATION, SYSTEMS, config
from .frozen import verify_frozen
from .io_utils import canonical_sha, read_json, read_jsonl, sha256_file, text_sha, write_json, write_jsonl


def prepare() -> dict:
    frozen = verify_frozen()
    cfg = config()
    population = read_json(POPULATION)
    corrections = {row["sample_id"]: row for row in read_json(CORRECTIONS)["records"] if row.get("included_final")}
    f12_inputs = {system: {row["sample_id"]: row for row in read_jsonl(F12_OUTPUTS / f"f12_{system.lower()}_page_inputs.jsonl")} for system in SYSTEMS}
    image_hash_cache: dict[str, str] = {}
    oracle_rows = []
    reuse_records = []
    for sample in population:
        pages = [int(page) for page in sample["audited_evidence_pages"]]
        correction = corrections[sample["sample_id"]]
        if pages != correction["audited_evidence_pages"] or not pages:
            raise RuntimeError(f"Invalid audited pages: {sample['sample_id']}")
        if len(set(pages)) != len(pages):
            raise RuntimeError(f"Duplicate audited page: {sample['sample_id']}")
        page_count = int(correction["pdf_page_count"])
        paths, hashes = [], []
        for page_idx in pages:
            if not 0 <= page_idx < page_count:
                raise RuntimeError(f"Invalid zero-based page_idx {page_idx}: {sample['sample_id']}")
            path = PAGE_ROOT / sample["doc_id"] / f"page_{page_idx:04d}.png"
            if not path.is_file():
                raise FileNotFoundError(path)
            digest = image_hash_cache.setdefault(str(path), sha256_file(path))
            paths.append(str(path.resolve()))
            hashes.append(digest)
        identity = canonical_sha({
            "sample_id": sample["sample_id"], "question": sample["question"], "ordered_pages": pages,
            "ordered_png_sha256": hashes, "reader_config_sha256": cfg["reader"]["reader_config_sha256"],
            "reader_prompt_sha256": cfg["reader"]["reader_prompt_sha256"],
        })
        matches = [system for system in SYSTEMS if f12_inputs[system][sample["sample_id"]]["reader_input_identity"] == identity]
        reuse_source = matches[0] if matches else None
        oracle_rows.append({
            "sample_id": sample["sample_id"], "doc_id": sample["doc_id"], "question": sample["question"],
            "question_hash": text_sha(sample["question"]), "audited_gold_pages": pages, "ordered_pages": pages,
            "ordered_png_paths": paths, "page_image_sha256": hashes, "gold_page_count": len(pages),
            "page_set_sha256": canonical_sha({"ordered_pages": pages, "ordered_png_sha256": hashes}),
            "reader_input_identity": identity, "reuse_source": reuse_source, "reuse_candidates": matches,
            "oracle_page_source": "frozen audited correction registry", "padding": False, "truncation": False,
        })
        reuse_records.append({"sample_id": sample["sample_id"], "reuse_source": reuse_source, "matching_f12_systems": matches, "order_sensitive_identity": identity})
    write_jsonl(ORACLE_INPUTS, oracle_rows)
    counts = [row["gold_page_count"] for row in oracle_rows]
    histogram = Counter(counts)
    distribution = {
        "samples": 150, "min": min(counts), "mean": statistics.fmean(counts), "median": statistics.median(counts), "max": max(counts),
        "counts": {"1": histogram[1], "2": histogram[2], "3": histogram[3], "4": histogram[4], "5": histogram[5], ">5": sum(value for key, value in histogram.items() if key > 5)},
        "exact_histogram": {str(key): histogram[key] for key in sorted(histogram)}, "descriptive_only": True,
    }
    write_json(OUTPUTS / "f13_oracle_page_count_distribution.json", distribution)
    reuse = {
        "identity_rule": "exact order-sensitive reader_input_identity", "logical_oracle_predictions": 150,
        "unique_oracle_reader_calls": sum(row["reuse_source"] is None for row in oracle_rows),
        "reuse_from_C3": sum(row["reuse_source"] == "C3" for row in oracle_rows),
        "reuse_from_C5": sum(row["reuse_source"] == "C5" for row in oracle_rows),
        "reuse_from_S3": sum(row["reuse_source"] == "S3" for row in oracle_rows),
        "no_reuse_count": sum(row["reuse_source"] is None for row in oracle_rows), "records": reuse_records,
    }
    write_json(OUTPUTS / "f13_oracle_reuse_audit.json", reuse)
    verification = {
        "schema_version": 1, "created_utc": datetime.now(timezone.utc).isoformat(), "frozen": frozen,
        "oracle_rows": 150, "exact_population_order": [row["sample_id"] for row in oracle_rows] == [row["sample_id"] for row in population],
        "pages_only_from_audited_registry": True, "global_page_transform": False, "zero_based_valid": True,
        "exact_audited_order": True, "retrieval_pages_added": False, "padding": False, "truncation": False,
        "all_png_exist": True, "all_png_hashes_persisted": True, "unique_png_files_hashed": len(image_hash_cache),
        "oracle_inputs_sha256": sha256_file(ORACLE_INPUTS), "all_checks_passed": True,
    }
    write_json(OUTPUTS / "f13_frozen_input_verification.json", verification)
    return {"verification": verification, "distribution": distribution, "reuse": {key: value for key, value in reuse.items() if key != "records"}}

