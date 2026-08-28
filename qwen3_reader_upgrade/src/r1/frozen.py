from __future__ import annotations

import hashlib
import subprocess

from .config import C3_PAGES, C4_PAGES, C5_PAGES, EXPECTED, POPULATION, WORKSPACE
from .io_utils import read_json, read_jsonl, sha256_file, write_json
from .config import PAGE_VERIFICATION


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=WORKSPACE, text=True).strip()


def verify_frozen() -> dict:
    tag_checks = {}
    for tag, expected in EXPECTED["tags"].items():
        actual = git("rev-parse", f"{tag}^{{}}")
        tag_checks[tag] = {"expected": expected, "actual": actual, "pass": actual == expected}
        if actual != expected:
            raise RuntimeError(f"Frozen tag mismatch {tag}: {actual}")
    file_checks = {}
    for path, expected in EXPECTED["files"].items():
        actual = sha256_file(path)
        rel = str(path.relative_to(WORKSPACE)).replace("\\", "/")
        file_checks[rel] = {"expected": expected, "actual": actual, "pass": actual == expected}
        if actual != expected:
            raise RuntimeError(f"Frozen file mismatch {rel}: {actual}")
    historical = {
        "f11-final-retrieval-v1": "f11_final_retrieval_test",
        "f12-final-reader64-v1": "f12_final_reader64_test",
        "f13-oracle-decomposition-v1": "f13_oracle_decomposition_test",
        "pc4-top4-paper-comparability-v1": "pc4_top4_paper_comparability_test",
        "deployment-c3-freeze-v1": "deployment_freeze",
        "bfull-c3-full-v1": "bfull_c3_full_v1",
    }
    dirty = {tag: git("diff", "--name-only", tag, "--", folder) for tag, folder in historical.items()}
    if any(dirty.values()):
        raise RuntimeError(f"Historical milestone drift: {dirty}")
    pop, c3, c4, c5 = read_json(POPULATION), read_jsonl(C3_PAGES), read_jsonl(C4_PAGES), read_jsonl(C5_PAGES)
    if not (len(pop) == len(c3) == len(c4) == len(c5) == 150):
        raise RuntimeError("Frozen population/page count mismatch")
    if len({row["doc_id"] for row in pop}) != 30:
        raise RuntimeError("Frozen population is not 30 PDFs")
    png_count, png_hash_checks = 0, 0
    records = []
    for meta, three, four, five in zip(pop, c3, c4, c5):
        ids = {meta["sample_id"], three["sample_id"], four["sample_id"], five["sample_id"]}
        if len(ids) != 1:
            raise RuntimeError("Frozen order mismatch")
        if three["ordered_pages"] != four["ordered_pages"][:3] or four["ordered_pages"] != five["selected_pages"][:4]:
            raise RuntimeError(f"Page prefix mismatch: {meta['sample_id']}")
        if len(three["ordered_pages"]) != 3 or len(four["ordered_pages"]) != 4:
            raise RuntimeError("Invalid page budget")
        for path_text, expected_hash in zip(four["ordered_png_paths"], four["page_image_sha256"]):
            from pathlib import Path
            path = Path(path_text)
            png_count += 1
            if not path.is_file() or sha256_file(path) != expected_hash:
                raise RuntimeError(f"Frozen PNG mismatch: {path}")
            png_hash_checks += 1
        records.append({"sample_id": meta["sample_id"], "c3_equals_c4_prefix3": True, "c4_equals_c5_prefix4": True})
    result = {
        "status": "PASS",
        "scientific_status": "SUPPLEMENTARY / POST-CONFIRMATORY",
        "tags": tag_checks,
        "files": file_checks,
        "historical_directories_clean_against_tags": True,
        "population": {"qa": 150, "pdfs": 30, "exact_order": True, "order_sha256": hashlib.sha256("\n".join(x["sample_id"] for x in pop).encode()).hexdigest()},
        "page_inputs": {"c3_rows": 150, "c4_rows": 150, "c3_prefix_pass": 150, "c4_c5_prefix_pass": 150, "png_hashes_verified": png_hash_checks, "no_rerender": True, "no_colpali_rerun": True, "gold_used_for_construction": False},
        "records": records,
    }
    write_json(PAGE_VERIFICATION, result)
    return result

