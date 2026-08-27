from __future__ import annotations

from datetime import datetime, timezone

from .config import OUTPUTS, PAGE_ROOT, POPULATION, SYSTEMS, config, f11_pages, page_inputs
from .frozen import verify_frozen
from .io_utils import canonical_sha, read_json, read_jsonl, sha256_file, text_sha, write_json, write_jsonl


def build_page_inputs() -> dict:
    frozen = verify_frozen()
    cfg = config()
    population = read_json(POPULATION)
    metadata = {row["sample_id"]: row for row in population}
    image_hash_cache: dict[str, str] = {}
    artifacts: dict[str, list[dict]] = {}
    for system in SYSTEMS:
        rows = []
        for source in read_jsonl(f11_pages(system)):
            sample = metadata[source["sample_id"]]
            if source["doc_id"] != sample["doc_id"] or source["question_hash"] != text_sha(sample["question"]):
                raise RuntimeError(f"Question/document identity mismatch: {source['sample_id']}")
            pages = [int(page) for page in source["selected_pages"]]
            expected_budget = 3 if system == "C3" else 5
            if len(pages) != expected_budget or len(set(pages)) != len(pages):
                raise RuntimeError(f"Invalid {system} page set: {source['sample_id']}")
            images = []
            for rank, page_idx in enumerate(pages, start=1):
                if not 0 <= page_idx < int(source["page_count"]):
                    raise RuntimeError(f"Invalid page_idx {page_idx}: {source['sample_id']}")
                path = PAGE_ROOT / source["doc_id"] / f"page_{page_idx:04d}.png"
                if not path.is_file():
                    raise FileNotFoundError(path)
                digest = image_hash_cache.setdefault(str(path), sha256_file(path))
                images.append({"rank": rank, "page_idx": page_idx, "image_path": str(path.resolve()), "image_sha256": digest})
            page_set_sha = canonical_sha({"ordered_pages": pages, "ordered_png_sha256": [x["image_sha256"] for x in images]})
            identity = canonical_sha(
                {
                    "sample_id": source["sample_id"],
                    "question": sample["question"],
                    "ordered_pages": pages,
                    "ordered_png_sha256": [x["image_sha256"] for x in images],
                    "reader_config_sha256": cfg["reader"]["reader_config_sha256"],
                    "reader_prompt_sha256": cfg["reader"]["reader_prompt_sha256"],
                }
            )
            rows.append(
                {
                    "sample_id": source["sample_id"],
                    "doc_id": source["doc_id"],
                    "system": system,
                    "question": sample["question"],
                    "question_hash": text_sha(sample["question"]),
                    "ordered_pages": pages,
                    "ordered_png_paths": [x["image_path"] for x in images],
                    "page_image_sha256": [x["image_sha256"] for x in images],
                    "page_images": images,
                    "page_set_sha256": page_set_sha,
                    "reader_input_identity": identity,
                    "text_available": source.get("text_available"),
                    "f11_source_artifact_sha256": sha256_file(f11_pages(system)),
                }
            )
        if len(rows) != 150:
            raise RuntimeError(f"Expected 150 {system} page inputs")
        write_jsonl(page_inputs(system), rows)
        artifacts[system] = rows

    c5_by_id = {row["sample_id"]: row for row in artifacts["C5"]}
    c3_by_id = {row["sample_id"]: row for row in artifacts["C3"]}
    s3_checks = []
    for row in artifacts["S3"]:
        c5 = c5_by_id[row["sample_id"]]
        c3 = c3_by_id[row["sample_id"]]
        s3_checks.append(
            {
                "sample_id": row["sample_id"],
                "doc_id": row["doc_id"],
                "text_available": row["text_available"],
                "identical_to_c5": row["reader_input_identity"] == c5["reader_input_identity"],
                "identical_to_c3": row["reader_input_identity"] == c3["reader_input_identity"],
            }
        )
    no_text = [row for row in s3_checks if row["text_available"] is False]
    if len(no_text) != 15 or not all(row["identical_to_c5"] for row in no_text):
        raise RuntimeError("Frozen no-text S3/C5 equivalence failed")
    verification = {
        "schema_version": 1,
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "frozen": frozen,
        "systems": {
            system: {
                "rows": len(artifacts[system]),
                "artifact_sha256": sha256_file(page_inputs(system)),
                "ordered_pages_match_f11": True,
                "valid_page_indices": True,
                "duplicates": 0,
                "all_png_exist": True,
                "all_png_hashes_persisted": True,
            }
            for system in SYSTEMS
        },
        "unique_png_files_hashed": len(image_hash_cache),
        "s3_identity": {
            "no_text_count": len(no_text),
            "no_text_identical_to_c5": sum(row["identical_to_c5"] for row in no_text),
            "all_identical_to_c5": sum(row["identical_to_c5"] for row in s3_checks),
            "all_identical_to_c3": sum(row["identical_to_c3"] for row in s3_checks),
            "records": s3_checks,
        },
        "gold_loaded_for_page_selection": False,
        "retrieval_rerun": False,
        "all_checks_passed": True,
    }
    write_json(OUTPUTS / "f12_page_input_verification.json", verification)
    write_json(
        OUTPUTS / "f12_prediction_reuse_audit.json",
        {
            "status": "PRE_GENERATION_IDENTITY_AUDIT",
            "identity_definition": "sample_id + question + ordered pages + ordered PNG hashes + reader config + reader prompt",
            "C3_unique_calls": 150,
            "C5_unique_calls": 150,
            "S3_potential_unique_calls": 150 - verification["s3_identity"]["all_identical_to_c5"],
            "S3_potential_reused_from_C5": verification["s3_identity"]["all_identical_to_c5"],
            "other_exact_identity_reuse_count": verification["s3_identity"]["all_identical_to_c3"],
            "records": s3_checks,
        },
    )
    return verification

