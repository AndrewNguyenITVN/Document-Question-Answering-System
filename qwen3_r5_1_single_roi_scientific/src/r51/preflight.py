from __future__ import annotations

from collections import Counter

from .config import *
from .io_utils import canonical_sha, git, read_json, read_jsonl, sha256_file, write_json


def now():
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).isoformat()


def verify_provenance() -> dict:
    expected_tags = {
        "R1": ("r1-qwen3-vl-8b-reader-upgrade-v1", "5dca621257953594785d9cb70ad8a72a620086bf"),
        "R2": ("r2-qwen3-oracle-decomposition-v1", "f7e28bc0b50b96d94050ac696d5bc03690ae9ea9"),
        "R3B_A": ("r3b-a-locked-auto-roi-evaluation-v1", "b8a9f2b2c767ec145c9cc02e625fbf6b9979a7f2"),
    }
    tags = {}
    for key, (tag, expected) in expected_tags.items():
        actual = git("rev-list", "-n", "1", tag, cwd=WORKSPACE)
        tags[key] = {"tag": tag, "expected": expected, "actual": actual, "status": "PASS" if actual == expected else "FAIL"}
    r50r = read_json(R50R_LOCK)
    checks = {
        "R3C": read_json(R3C / "outputs" / "R3C_FAILURE_EVIDENCE_LOCK.json")["status"] == "FAIL_CLOSED_BEFORE_FINAL150",
        "R4_1A": read_json(WORKSPACE / "qwen3_r4_1a_direct_c5" / "outputs" / "r4_1a_decision.json")["final_decision"] == "DIRECT_C5_WEAK_OR_MIXED",
        "R4_0B": read_json(WORKSPACE / "qwen3_r4_0b_page_selection_only" / "outputs" / "R4_0B_TECHNICAL_RESULTS_LOCK.json")["decision"] == "R4_0B_FAIL_FORMAT",
        "R5_PRE": sha256_file(WORKSPACE / "R5_SINGLE_ROI_BACKUP_REVIEW.md") == "9afab38a2b3fb4e733f7724f97b0cbadab755507fce6f3d59537968c24e6b457",
        "R5_0": sha256_file(WORKSPACE / "qwen3_r5_single_roi" / "outputs" / "R5_0_TECHNICAL_RESULTS_LOCK.json") == "8cdf19bef4d8d18a95488b21f99a509e992c1e0334979b055a206bcc661741e3",
        "R5_0P": sha256_file(WORKSPACE / "qwen3_r5_0p_nonfinal_roi_preparation" / "outputs" / "R5_0P_PREPARATION_RESULTS_LOCK.json") == "1cd1c48116f6dd1519024a87129dad73615bfc456db73e13049c518ac0edeb0f",
        "R5_0R_lock": sha256_file(R50R_LOCK) == "a356b7f9b04ea0e33dddb8eb08654d789330dc4e619568611809009b804fe731",
        "R5_0R_decision": r50r["decision"] == "R5_0R_TECH_PASS_DEPLOYMENT",
        "R5_0R_commit": git("rev-parse", "da0760d1227b969418ef3f8c8e4086a4970385f7", cwd=WORKSPACE) == "da0760d1227b969418ef3f8c8e4086a4970385f7",
    }
    status = "PASS" if all(x["status"] == "PASS" for x in tags.values()) and all(checks.values()) else "FAIL"
    return {"schema_version": 1, "created_utc": now(), "status": status, "tags": tags, "checks": {k: "PASS" if v else "FAIL" for k, v in checks.items()}, "R5_0R_technical_facts": {"complete": r50r["technical_population_n"], "calls": r50r["qwen_calls"], "decision": r50r["decision"]}}


def verify_all(config: dict) -> tuple[dict, dict, dict, dict, list[tuple[dict, dict]]]:
    c3 = read_jsonl(R1_RAW)
    population = read_json(POPULATION)
    selected = read_jsonl(ROI_SELECTED)
    baseline = [r for r in read_jsonl(R1_EVALUATED) if r["system"] == "C3"]
    errors = []
    expected_ids = config["population"]["input_identities"]
    if sha256_file(POPULATION) != config["population"]["artifact_sha256"]: errors.append("population artifact hash")
    if sha256_file(R1_RAW) != config["baseline"]["raw_artifact_sha256"]: errors.append("R1 raw artifact hash")
    if sha256_file(R1_EVALUATED) != config["baseline"]["evaluated_artifact_sha256"]: errors.append("R1 evaluated artifact hash")
    if sha256_file(ROI_SELECTED) != config["ROI_policy"]["selected_artifact_sha256"]: errors.append("ROI selected artifact hash")
    if sha256_file(ROI_REGIONS) != config["ROI_policy"]["region_manifest_sha256"]: errors.append("ROI region artifact hash")
    if sha256_file(ROI_CACHE_LOCK) != config["ROI_policy"]["cache_lock_sha256"]: errors.append("ROI cache lock hash")
    if sha256_file(ROI_POLICY_CODE) != config["ROI_policy"]["policy_code_sha256"]: errors.append("ROI policy code hash")
    if not (len(c3) == len(population) == len(selected) == len(baseline) == 150): errors.append("row count")
    roi_by_id = {r["sample_id"]: r for r in selected}
    region_candidates = {c["candidate_identity_sha256"] for r in read_jsonl(ROI_REGIONS) for c in r["candidates"]}
    pairs, identities, ranks, regions = [], [], Counter(), Counter()
    for position, row in enumerate(c3):
        pop = population[position]
        roi = roi_by_id.get(row["sample_id"])
        if pop["sample_id"] != row["sample_id"] or pop["doc_id"] != row["doc_id"] or pop["question"] != row["question"]: errors.append(f"population alignment:{row['sample_id']}")
        if baseline[position]["sample_id"] != row["sample_id"] or baseline[position]["doc_id"] != row["doc_id"]: errors.append(f"baseline alignment:{row['sample_id']}")
        if roi is None: errors.append(f"missing ROI:{row['sample_id']}"); continue
        if selected[position]["sample_id"] != row["sample_id"] or roi["question_hash"] != row["question_hash"] or roi["ordered_c3_pages"] != row["ordered_pages"]: errors.append(f"ROI alignment:{row['sample_id']}")
        if roi["selected_count"] != 1 or roi["tie_break"] != "MaxSim desc, C3 rank asc, region_idx asc": errors.append(f"ROI contract:{row['sample_id']}")
        item = roi["selected_roi"]; rank, region = item["c3_page_rank"], item["region_idx"]
        if rank not in (1, 2, 3) or region not in range(9) or item["page_idx"] != row["ordered_pages"][rank-1]: errors.append(f"ROI source:{row['sample_id']}")
        if item["candidate_identity_sha256"] not in region_candidates or not isinstance(item["maxsim_score"], (int, float)): errors.append(f"ROI provenance:{row['sample_id']}")
        for path_text, digest in zip(row["ordered_png_paths"], row["page_image_sha256"]):
            from pathlib import Path
            path = Path(path_text)
            if not path.is_file() or sha256_file(path) != digest: errors.append(f"C3 image:{row['sample_id']}")
        from pathlib import Path
        crop = Path(item["crop_path"])
        if not crop.is_file() or sha256_file(crop) != item["crop_sha256"]: errors.append(f"ROI crop:{row['sample_id']}")
        ranks[rank] += 1; regions[region] += 1; pairs.append((row, roi))
        identities.append({"position": position, "sample_id": row["sample_id"], "doc_id": row["doc_id"], "question_hash": row["question_hash"], "C3_page_ids": row["ordered_pages"], "C3_image_paths": row["ordered_png_paths"], "C3_image_sha256": row["page_image_sha256"], "ROI_source_rank": rank, "ROI_region_idx": region, "ROI_crop_path": item["crop_path"], "ROI_crop_sha256": item["crop_sha256"], "ROI_selection_score": item["maxsim_score"], "ROI_candidate_identity": item["candidate_identity_sha256"]})
    if identities != expected_ids: errors.append("preregistered identity mismatch")
    if dict(ranks) != {1: 51, 2: 56, 3: 43}: errors.append(f"source rank counts:{dict(ranks)}")
    population_doc = {"schema_version": 1, "created_utc": now(), "status": "PASS" if not errors else "FAIL", "rows": len(population), "unique_samples": len({r['sample_id'] for r in population}), "documents": len({r['doc_id'] for r in population}), "exact_R1_order": [r['sample_id'] for r in population] == [r['sample_id'] for r in c3], "benchmark_sha256": sha256_file(POPULATION), "errors": errors}
    c3_doc = {"schema_version": 1, "created_utc": now(), "status": "PASS" if not errors else "FAIL", "rows": len(c3), "exact_C1_C2_C3": not any(e.startswith("C3") for e in errors), "input_artifact_sha256": sha256_file(R1_RAW), "retrieval_rerun": False, "errors": errors}
    roi_doc = {"schema_version": 1, "created_utc": now(), "status": "PASS" if not errors else "FAIL", "rows": len(selected), "exactly_one_per_sample": all(r["selected_count"] == 1 for r in selected), "source_rank_counts": {f"C{k}": ranks[k] for k in (1,2,3)}, "region_index_counts": {str(k): regions[k] for k in range(9)}, "hash_mismatches": len(errors), "roi_recomputed": False, "embedding_recomputed": False, "maxsim_recomputed": False, "roi_reselected": False, "colpali_loaded": False, "errors": errors}
    base_metrics = read_json(R1 / "outputs" / "qwen3_metrics.json")["new_qwen3_8b"]["C3"]
    baseline_doc = {"schema_version": 1, "created_utc": now(), "status": "PASS" if not errors else "FAIL", "rows": len(baseline), "rerun": False, "evaluated_artifact_sha256": sha256_file(R1_EVALUATED), "C3": base_metrics, "exact_score_definitions": True}
    return population_doc, c3_doc, roi_doc, baseline_doc, pairs


def run_preflight() -> list[tuple[dict, dict]]:
    config = read_json(PREREG)
    provenance = verify_provenance()
    population, c3, roi, baseline, pairs = verify_all(config)
    OUTPUTS.mkdir(parents=True, exist_ok=True)
    write_json(OUTPUTS / "r5_1_provenance_verification.json", provenance)
    write_json(OUTPUTS / "r5_1_population_verification.json", population)
    write_json(OUTPUTS / "r5_1_c3_input_verification.json", c3)
    write_json(OUTPUTS / "r5_1_final150_roi_verification.json", roi)
    write_json(OUTPUTS / "r5_1_baseline_verification.json", baseline)
    if any(x["status"] != "PASS" for x in (provenance, population, c3, roi, baseline)):
        raise RuntimeError("R5.1 input integrity failed closed")
    return pairs
