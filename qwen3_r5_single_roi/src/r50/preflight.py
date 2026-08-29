from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from .io_utils import git, read_json, read_jsonl, sha256_file, write_json


PROJECT = Path(__file__).resolve().parents[2]
WORKSPACE = PROJECT.parent
OUTPUTS = PROJECT / "outputs"

R1_C3 = WORKSPACE / "qwen3_reader_upgrade" / "outputs" / "qwen3_c3_raw_predictions.jsonl"
R3A_SELECTED = WORKSPACE / "qwen3_r3a_bottleneck_intervention" / "outputs" / "r3a_roi_selected_regions.jsonl"
R3C_SELECTED = WORKSPACE / "qwen3_r3c_minimal_quality_upgrade" / "outputs" / "r3c_arm_a_selected_roi.jsonl"
R3C_REGION = WORKSPACE / "qwen3_r3c_minimal_quality_upgrade" / "outputs" / "r3c_arm_a_region_manifest.jsonl"
R3C_CACHE = WORKSPACE / "qwen3_r3c_minimal_quality_upgrade" / "outputs" / "r3c_arm_a_region_cache_manifest.json"
R4_POPULATION = WORKSPACE / "qwen3_r4_sleuth_lite" / "outputs" / "r4_technical_population.json"
R5_PRE = WORKSPACE / "R5_SINGLE_ROI_BACKUP_REVIEW.md"

EXPECTED = {
    "R1": ("r1-qwen3-vl-8b-reader-upgrade-v1", "5dca621257953594785d9cb70ad8a72a620086bf"),
    "R2": ("r2-qwen3-oracle-decomposition-v1", "f7e28bc0b50b96d94050ac696d5bc03690ae9ea9"),
    "R3B_A": ("r3b-a-locked-auto-roi-evaluation-v1", "b8a9f2b2c767ec145c9cc02e625fbf6b9979a7f2"),
}


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def verify_provenance() -> dict:
    tags = {}
    for key, (tag, expected) in EXPECTED.items():
        actual = git("rev-list", "-n", "1", tag, cwd=WORKSPACE)
        tags[key] = {"tag": tag, "expected": expected, "actual": actual, "status": "PASS" if actual == expected else "FAIL"}
    checks = {
        "R5_PRE": "PASS" if R5_PRE.is_file() and sha256_file(R5_PRE) == "9afab38a2b3fb4e733f7724f97b0cbadab755507fce6f3d59537968c24e6b457" else "FAIL",
        "R3C": "PASS" if read_json(WORKSPACE / "qwen3_r3c_minimal_quality_upgrade" / "outputs" / "R3C_FAILURE_EVIDENCE_LOCK.json")["status"] == "FAIL_CLOSED_BEFORE_FINAL150" else "FAIL",
        "R4_1A": "PASS" if read_json(WORKSPACE / "qwen3_r4_1a_direct_c5" / "outputs" / "r4_1a_decision.json")["final_decision"] == "DIRECT_C5_WEAK_OR_MIXED" else "FAIL",
        "R4_0B": "PASS" if read_json(WORKSPACE / "qwen3_r4_0b_page_selection_only" / "outputs" / "R4_0B_TECHNICAL_RESULTS_LOCK.json")["decision"] == "R4_0B_FAIL_FORMAT" else "FAIL",
    }
    status = "PASS" if all(v["status"] == "PASS" for v in tags.values()) and all(v == "PASS" for v in checks.values()) else "FAIL"
    return {"schema_version": 1, "created_utc": now(), "status": status, "tags": tags, "checks": checks}


def verify_final150_inputs() -> dict:
    c3 = read_jsonl(R1_C3)
    selected = read_jsonl(R3C_SELECTED)
    regions = read_jsonl(R3C_REGION)
    selection_by_id = {row["sample_id"]: row for row in selected}
    candidate_ids = {
        candidate["candidate_identity_sha256"]
        for row in regions
        for candidate in row["candidates"]
    }
    errors = []
    rank_counts = Counter()
    region_counts = Counter()
    for position, row in enumerate(c3):
        selection = selection_by_id.get(row["sample_id"])
        if selection is None:
            errors.append(f"missing selection: {row['sample_id']}")
            continue
        if selected[position]["sample_id"] != row["sample_id"]:
            errors.append(f"order mismatch: {row['sample_id']}")
        if selection["question_hash"] != row["question_hash"] or selection["ordered_c3_pages"] != row["ordered_pages"]:
            errors.append(f"identity mismatch: {row['sample_id']}")
        if selection.get("selected_count") != 1:
            errors.append(f"selection count: {row['sample_id']}")
        for path_text, expected_hash in zip(row["ordered_png_paths"], row["page_image_sha256"]):
            path = Path(path_text)
            if not path.is_file() or sha256_file(path) != expected_hash:
                errors.append(f"C3 image mismatch: {row['sample_id']}:{path}")
        roi = selection["selected_roi"]
        rank = roi.get("c3_page_rank")
        region_idx = roi.get("region_idx")
        if rank not in (1, 2, 3) or roi.get("page_idx") != row["ordered_pages"][rank - 1]:
            errors.append(f"ROI source rank: {row['sample_id']}")
        if region_idx not in range(9):
            errors.append(f"ROI region index: {row['sample_id']}")
        crop = Path(roi["crop_path"])
        if not crop.is_file() or sha256_file(crop) != roi["crop_sha256"]:
            errors.append(f"ROI crop mismatch: {row['sample_id']}")
        if roi.get("candidate_identity_sha256") not in candidate_ids:
            errors.append(f"ROI not in region manifest: {row['sample_id']}")
        if not isinstance(roi.get("maxsim_score"), (int, float)):
            errors.append(f"ROI score missing: {row['sample_id']}")
        if selection.get("tie_break") != "MaxSim desc, C3 rank asc, region_idx asc":
            errors.append(f"tie break mismatch: {row['sample_id']}")
        rank_counts[rank] += 1
        region_counts[region_idx] += 1
    return {
        "schema_version": 1,
        "created_utc": now(),
        "status": "PASS" if not errors and len(c3) == len(selected) == 150 else "FAIL",
        "authoritative_scope": "frozen final150 input integrity only; never used as R5.0 technical population",
        "sample_count": len(c3),
        "selection_count": len(selected),
        "unique_sample_ids": len(selection_by_id),
        "source_rank_counts": {f"C{k}": rank_counts[k] for k in (1, 2, 3)},
        "region_index_counts": {str(k): region_counts[k] for k in range(9)},
        "C3_input_sha256": sha256_file(R1_C3),
        "selected_roi_sha256": sha256_file(R3C_SELECTED),
        "region_manifest_sha256": sha256_file(R3C_REGION),
        "cache_manifest_sha256": sha256_file(R3C_CACHE),
        "errors": errors,
        "no_generation": True,
    }


def snapshot_embeddings() -> dict:
    roots = [
        WORKSPACE / "qwen3_r3a_bottleneck_intervention" / "cache" / "roi_embeddings",
        WORKSPACE / "qwen3_r3c_minimal_quality_upgrade" / "cache" / "roi_embeddings",
    ]
    files = []
    root_summary = []
    for root in roots:
        root_files = []
        for path in sorted(root.glob("*.pt")):
            item = {
                "relative_path": path.relative_to(WORKSPACE).as_posix(),
                "byte_size": path.stat().st_size,
                "sha256": sha256_file(path),
            }
            files.append(item)
            root_files.append(item)
        root_summary.append({
            "relative_root": root.relative_to(WORKSPACE).as_posix(),
            "file_count": len(root_files),
            "total_bytes": sum(item["byte_size"] for item in root_files),
        })
    return {
        "schema_version": 1,
        "created_utc": now(),
        "purpose": "read-only provenance snapshot; never used to recompute or reselect ROI",
        "roots": [root.relative_to(WORKSPACE).as_posix() for root in roots],
        "root_summary": root_summary,
        "file_count": len(files),
        "total_bytes": sum(item["byte_size"] for item in files),
        "files": files,
    }


def audit_population() -> dict:
    cohort = read_json(R4_POPULATION)
    r3c = read_jsonl(R3C_SELECTED)
    r3a = read_jsonl(R3A_SELECTED)
    cohort_ids = {row["sample_id"] for row in cohort["samples"]}
    cohort_docs = {row["doc_id"] for row in cohort["samples"]}
    r3c_ids = {row["sample_id"] for row in r3c}
    r3c_docs = {row["doc_id"] for row in r3c}
    r3a_ids = {row["sample_id"] for row in r3a}
    r3a_docs = {row["doc_id"] for row in r3a}
    available = cohort_ids <= r3c_ids
    return {
        "schema_version": 1,
        "created_utc": now(),
        "status": "AVAILABLE" if available else "R5_0_TECH_POPULATION_UNAVAILABLE",
        "required_n": 20,
        "n": 20 if available else 0,
        "candidate_source": "frozen R4.0/R4.0B validation cohort",
        "candidate_source_n": len(cohort["samples"]),
        "candidate_source_sha256": sha256_file(R4_POPULATION),
        "candidate_final150_sample_overlap": cohort["final150_sample_overlap"],
        "candidate_final150_document_overlap": cohort["final150_document_overlap"],
        "already_selected_real_C3_single_ROI_count": len(cohort_ids & r3c_ids),
        "R3C_document_overlap_count": len(cohort_docs & r3c_docs),
        "R3A_selected_sample_overlap_count": len(cohort_ids & r3a_ids),
        "R3A_document_overlap_count": len(cohort_docs & r3a_docs),
        "missing_frozen_single_roi_sample_ids": sorted(cohort_ids - r3c_ids),
        "samples": [] if not available else cohort["samples"],
        "reason": None if available else "No existing non-final, document-disjoint cohort has already-selected real-C3 single-ROI inputs. Creating selections is forbidden.",
        "final150_used_as_technical_population": False,
        "ROI_recomputed": False,
        "ROI_reselected": False,
    }


def run() -> str:
    OUTPUTS.mkdir(parents=True, exist_ok=True)
    provenance = verify_provenance()
    integrity = verify_final150_inputs()
    inventory = snapshot_embeddings()
    population = audit_population()
    write_json(OUTPUTS / "r5_0_provenance_verification.json", provenance)
    write_json(OUTPUTS / "r5_0_input_integrity.json", integrity)
    write_json(OUTPUTS / "r5_0_embedding_inventory_snapshot.json", inventory)
    write_json(OUTPUTS / "r5_0_technical_population.json", population)
    (OUTPUTS / "r5_0_technical_predictions.jsonl").write_text("", encoding="utf-8")
    if provenance["status"] != "PASS" or integrity["status"] != "PASS":
        decision = "R5_0_TECH_FAIL_INPUT_INTEGRITY"
    elif population["status"] != "AVAILABLE":
        decision = "R5_0_TECH_POPULATION_UNAVAILABLE"
    else:
        raise RuntimeError("A valid cohort exists; generation requires a separately reviewed runner and is not implemented by preflight")
    write_json(OUTPUTS / "r5_0_technical_telemetry.json", {
        "schema_version": 1, "created_utc": now(), "status": "NOT_RUN_POPULATION_UNAVAILABLE",
        "n": 0, "qwen_model_loaded": False, "qwen_calls_total": 0,
        "latency": None, "cuda": None, "cpu_rss": None, "oom": 0, "cpu_offload": False,
        "token_ceiling_hits": 0, "blank": 0, "incomplete": 0, "repetition": 0,
    })
    write_json(OUTPUTS / "r5_0_scientific_feasibility_gate.json", {
        "schema_version": 1, "created_utc": now(), "pass": False,
        "status": "NOT_EVALUATED_POPULATION_UNAVAILABLE", "final150_authorized": False,
    })
    write_json(OUTPUTS / "r5_0_deployment_gate.json", {
        "schema_version": 1, "created_utc": now(), "pass": False,
        "status": "NOT_EVALUATED_SCIENTIFIC_GATE_NOT_RUN",
    })
    write_json(OUTPUTS / "r5_0_decision.json", {
        "schema_version": 1, "created_utc": now(), "decision": decision,
        "recommended_next_milestone": "STOP_QUALITY_OPTIMIZATION", "run_automatically": False,
        "R5_1_authorized": False,
    })
    write_json(OUTPUTS / "r5_0_deviations.json", {
        "schema_version": 1, "created_utc": now(), "deviations": [],
        "protocol_stop_condition": "R5_0_TECH_POPULATION_UNAVAILABLE",
        "interpretation": "The fail-closed stop is required by the preregistered protocol and is not a deviation.",
    })
    return decision
