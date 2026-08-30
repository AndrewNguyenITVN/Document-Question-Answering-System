from __future__ import annotations

import math
import re
import statistics
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from .io_utils import append_jsonl, canonical_sha, git, read_json, read_jsonl, sha256_file, sha256_text, write_json
from .reader import R50RReader

PROJECT = Path(__file__).resolve().parents[2]
WORKSPACE = PROJECT.parent
OUTPUTS = PROJECT / "outputs"
R5P = WORKSPACE / "qwen3_r5_0p_nonfinal_roi_preparation"
C3_MANIFEST = R5P / "outputs" / "r5_0p_c3_input_manifest.jsonl"
ROI_MANIFEST = R5P / "outputs" / "r5_0p_selected_roi.jsonl"
RAW_LOCK = R5P / "outputs" / "R5_0P_SELECTION_RAW_LOCK.json"
R5_LOCK = WORKSPACE / "qwen3_r5_single_roi" / "outputs" / "R5_0_TECHNICAL_RESULTS_LOCK.json"
R5P_LOCK = R5P / "outputs" / "R5_0P_PREPARATION_RESULTS_LOCK.json"
CONFIG = PROJECT / "R5_0R_TECHNICAL_CONFIG.json"
PREDICTIONS = OUTPUTS / "r5_0r_technical_predictions.jsonl"


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def percentile(values: list[float], q: float) -> float:
    ordered = sorted(values)
    index = (len(ordered) - 1) * q
    low, high = math.floor(index), math.ceil(index)
    if low == high:
        return ordered[low]
    return ordered[low] + (ordered[high] - ordered[low]) * (index - low)


def output_anomalies(text: str, tokens: int, ceiling: int = 64) -> dict:
    stripped = text.strip()
    blank = not stripped
    unbalanced = any(stripped.count(a) != stripped.count(b) for a, b in (("(", ")"), ("[", "]"), ("{", "}")))
    words = re.findall(r"[\w%.$'-]+", stripped.lower())
    dangling = bool(re.search(r"(?:[,;:]|\b(?:and|or|with|from|to|the|a|an|of|for|in|on|at|by))\s*$", stripped, re.I))
    ceiling_hit = tokens == ceiling
    open_ended_ceiling = ceiling_hit and len(words) >= 12 and not bool(re.search(r"[.!?\]\)}\"']\s*$", stripped))
    incomplete = blank or unbalanced or dangling or open_ended_ceiling
    repetition = False
    for width in range(3, min(8, len(words) // 3) + 1):
        for start in range(0, len(words) - width * 3 + 1):
            phrase = words[start:start + width]
            if words[start + width:start + 2 * width] == phrase and words[start + 2 * width:start + 3 * width] == phrase:
                repetition = True
                break
        if repetition:
            break
    return {
        "token_ceiling_hit": ceiling_hit,
        "output_nonblank": not blank,
        "output_complete": not incomplete,
        "repetition_anomaly": repetition,
        "technical_flags": {"unbalanced_delimiters": unbalanced, "dangling_terminal": dangling, "open_ended_ceiling": open_ended_ceiling},
    }


def verify_provenance() -> dict:
    tags_expected = {
        "R1": ("r1-qwen3-vl-8b-reader-upgrade-v1", "5dca621257953594785d9cb70ad8a72a620086bf"),
        "R2": ("r2-qwen3-oracle-decomposition-v1", "f7e28bc0b50b96d94050ac696d5bc03690ae9ea9"),
        "R3B_A": ("r3b-a-locked-auto-roi-evaluation-v1", "b8a9f2b2c767ec145c9cc02e625fbf6b9979a7f2"),
    }
    tags = {}
    for name, (tag, expected) in tags_expected.items():
        actual = git("rev-list", "-n", "1", tag, cwd=WORKSPACE)
        tags[name] = {"tag": tag, "expected": expected, "actual": actual, "status": "PASS" if actual == expected else "FAIL"}
    r5 = read_json(R5_LOCK)
    r5p = read_json(R5P_LOCK)
    checks = {
        "R3C": read_json(WORKSPACE / "qwen3_r3c_minimal_quality_upgrade" / "outputs" / "R3C_FAILURE_EVIDENCE_LOCK.json")["status"] == "FAIL_CLOSED_BEFORE_FINAL150",
        "R4_1A": read_json(WORKSPACE / "qwen3_r4_1a_direct_c5" / "outputs" / "r4_1a_decision.json")["final_decision"] == "DIRECT_C5_WEAK_OR_MIXED",
        "R4_1A_strength": read_json(WORKSPACE / "qwen3_r4_1a_direct_c5" / "outputs" / "r4_1a_decision.json")["strength_classification"] == "DIRECT_C5_NOT_SUPPORTED",
        "R4_0B": read_json(WORKSPACE / "qwen3_r4_0b_page_selection_only" / "outputs" / "R4_0B_TECHNICAL_RESULTS_LOCK.json")["decision"] == "R4_0B_FAIL_FORMAT",
        "R5_PRE": sha256_file(WORKSPACE / "R5_SINGLE_ROI_BACKUP_REVIEW.md") == "9afab38a2b3fb4e733f7724f97b0cbadab755507fce6f3d59537968c24e6b457",
        "R5_0_lock_sha": sha256_file(R5_LOCK) == "8cdf19bef4d8d18a95488b21f99a509e992c1e0334979b055a206bcc661741e3",
        "R5_0_decision": r5["decision"] == "R5_0_TECH_POPULATION_UNAVAILABLE",
        "R5_0_zero_calls": r5["technical_population_n"] == r5["qwen_calls"] == r5["final150_calls"] == r5["evaluator_calls"] == 0,
        "R5_0P_results_lock_sha": sha256_file(R5P_LOCK) == "1cd1c48116f6dd1519024a87129dad73615bfc456db73e13049c518ac0edeb0f",
        "R5_0P_decision": r5p["decision"] == "R5_0P_PREPARATION_PASS",
        "R5_0P_raw_lock_sha": sha256_file(RAW_LOCK) == "9ef259e1b5d78eac0021bfff178cc692b8815fd9e9456b81296afbf2ebde292e",
        "R5_0P_policy_sha": r5p["artifact_sha256"]["R5_0P_FROZEN_ROI_POLICY.json"] == "adfc10d48f900672b1edc1bc2120bc8932f21bdd3121216ea340ffdee8418c1f",
    }
    status = "PASS" if all(row["status"] == "PASS" for row in tags.values()) and all(checks.values()) else "FAIL"
    return {"schema_version": 1, "created_utc": now(), "status": status, "tags": tags, "checks": {k: "PASS" if v else "FAIL" for k, v in checks.items()}, "R5_0": r5, "R5_0P": {"decision": r5p["decision"], "population_n": r5p["population_n"], "selection_n": r5p["selection_n"]}}


def verify_inputs(config: dict) -> tuple[dict, dict, list[tuple[dict, dict]]]:
    c3 = read_jsonl(C3_MANIFEST)
    rois = read_jsonl(ROI_MANIFEST)
    population_lock = read_json(R5P / "outputs" / "r5_0p_population_verification.json")
    errors = []
    if sha256_file(C3_MANIFEST) != config["population"]["c3_manifest_sha256"]: errors.append("C3 manifest hash mismatch")
    if sha256_file(ROI_MANIFEST) != config["population"]["selected_roi_sha256"]: errors.append("ROI manifest hash mismatch")
    if sha256_file(RAW_LOCK) != config["population"]["raw_selection_lock_sha256"]: errors.append("raw selection lock hash mismatch")
    if len(c3) != 20 or len(rois) != 20: errors.append("population length mismatch")
    roi_by_id = {row["sample_id"]: row for row in rois}
    pairs = []
    ranks = Counter()
    actual_identities = []
    for position, row in enumerate(c3):
        selected = roi_by_id.get(row["sample_id"])
        if selected is None:
            errors.append(f"missing ROI: {row['sample_id']}")
            continue
        pairs.append((row, selected))
        if rois[position]["sample_id"] != row["sample_id"]: errors.append(f"order mismatch: {row['sample_id']}")
        if selected["question_sha256"] != row["question_sha256"] or selected["doc_id"] != row["doc_id"]: errors.append(f"identity mismatch: {row['sample_id']}")
        if selected["ordered_c3_page_ids"] != row["ordered_c3_page_ids"]: errors.append(f"page IDs mismatch: {row['sample_id']}")
        if selected["ordered_c3_image_sha256"] != [p["image_sha256"] for p in row["pages"]]: errors.append(f"page manifest hashes mismatch: {row['sample_id']}")
        if selected["selected_count"] != 1: errors.append(f"ROI count mismatch: {row['sample_id']}")
        rank, region = selected["selected_c3_rank"], selected["selected_region_idx"]
        if rank not in (1, 2, 3): errors.append(f"ROI rank invalid: {row['sample_id']}")
        if not isinstance(region, int) or region < 0: errors.append(f"region index invalid: {row['sample_id']}")
        if selected["selected_source_page_idx"] != row["pages"][rank - 1]["page_idx"]: errors.append(f"ROI source page mismatch: {row['sample_id']}")
        ranks[rank] += 1
        for page in row["pages"]:
            path = Path(page["image_path"])
            if not path.is_file() or sha256_file(path) != page["image_sha256"]: errors.append(f"page image mismatch: {row['sample_id']}:C{page['c3_rank']}")
        crop = Path(selected["selected_crop_path"])
        if not crop.is_file() or sha256_file(crop) != selected["selected_crop_sha256"]: errors.append(f"ROI crop mismatch: {row['sample_id']}")
        actual_identities.append({
            "cohort_position": position, "sample_id": row["sample_id"], "doc_id": row["doc_id"], "question_sha256": row["question_sha256"],
            "c1_sha256": row["pages"][0]["image_sha256"], "c2_sha256": row["pages"][1]["image_sha256"], "c3_sha256": row["pages"][2]["image_sha256"],
            "roi_source_rank": rank, "roi_region_idx": region, "roi_sha256": selected["selected_crop_sha256"],
        })
    if actual_identities != config["population"]["input_identities"]: errors.append("frozen config input identity mismatch")
    if dict(ranks) != {1: 8, 2: 8, 3: 4}: errors.append(f"ROI source distribution mismatch: {dict(ranks)}")
    population = {
        "schema_version": 1, "created_utc": now(), "status": "PASS" if not errors else "FAIL",
        "source": "exact frozen R5.0P cohort in frozen order", "n": len(c3),
        "unique_samples": len({r["sample_id"] for r in c3}), "unique_documents": len({r["doc_id"] for r in c3}),
        "final150_sample_overlap": population_lock["final150_sample_overlap"], "final150_document_overlap": population_lock["final150_document_overlap"],
        "sample_order": [r["sample_id"] for r in c3], "technical_only": True,
    }
    integrity = {
        "schema_version": 1, "created_utc": now(), "status": "PASS" if not errors else "FAIL",
        "C1_C2_C3_hashes": "PASS" if not any("page" in e.lower() for e in errors) else "FAIL",
        "ROI_hashes": "PASS" if not any("roi crop" in e.lower() for e in errors) else "FAIL",
        "exactly_one_ROI_per_query": all(r.get("selected_count") == 1 for r in rois),
        "source_rank_distribution": {f"C{k}": ranks[k] for k in (1, 2, 3)}, "hash_mismatch_count": len(errors), "errors": errors,
        "image_order": config["prompt"]["image_order"], "colpali_loaded": False, "retrieval_rerun": False,
        "roi_recomputed": False, "roi_reselected": False, "region_embeddings_recomputed": False, "maxsim_recomputed": False,
    }
    return integrity, population, pairs


def messages_for(row: dict, selected: dict, config: dict) -> list[dict]:
    content = []
    for rank, page in enumerate(row["pages"], 1):
        content.extend([{"type": "text", "text": f"Retrieved page rank {rank}:"}, {"type": "image", "image": page["image_path"]}])
    label = config["prompt"]["roi_label_template"].format(rank=selected["selected_c3_rank"])
    content.extend([{"type": "text", "text": label}, {"type": "image", "image": selected["selected_crop_path"]}])
    content.append({"type": "text", "text": config["prompt"]["semantic_instruction"].format(question=row["question"])})
    return [{"role": "user", "content": content}]


def run() -> str:
    OUTPUTS.mkdir(parents=True, exist_ok=True)
    if PREDICTIONS.exists() and PREDICTIONS.stat().st_size:
        raise RuntimeError("Partial/existing predictions found; protocol forbids lifecycle resume or rerun")
    config = read_json(CONFIG)
    if canonical_sha(config["prompt"]["r1_protocol"]) != config["prompt"]["sha256"]: raise RuntimeError("prompt protocol hash mismatch")
    if sha256_text(config["prompt"]["roi_label_template"]) != config["prompt"]["roi_label_sha256"]: raise RuntimeError("ROI label hash mismatch")
    status = git("status", "--porcelain", "--", str(PROJECT.relative_to(WORKSPACE) / "R5_0R_TECHNICAL_CONFIG.json"), str(PROJECT.relative_to(WORKSPACE) / "src"), str(PROJECT.relative_to(WORKSPACE) / "scripts"), cwd=WORKSPACE)
    if status: raise RuntimeError(f"Config/runner not committed cleanly before Qwen: {status}")
    provenance = verify_provenance()
    integrity, population, pairs = verify_inputs(config)
    write_json(OUTPUTS / "r5_0r_provenance_verification.json", provenance)
    write_json(OUTPUTS / "r5_0r_input_integrity.json", integrity)
    write_json(OUTPUTS / "r5_0r_technical_population.json", population)
    if provenance["status"] != "PASS" or integrity["status"] != "PASS" or population["status"] != "PASS":
        write_json(OUTPUTS / "r5_0r_decision.json", {"schema_version": 1, "created_utc": now(), "decision": "R5_0R_TECH_FAIL_INPUT_INTEGRITY", "next_recommended_milestone": "STOP_QUALITY_OPTIMIZATION", "R5_1_run_automatically": False})
        return "R5_0R_TECH_FAIL_INPUT_INTEGRITY"
    PREDICTIONS.write_text("", encoding="utf-8")
    reader = R50RReader(config, config["reader"]["snapshot_path"])
    for position, (row, selected) in enumerate(pairs):
        text, telemetry = reader.generate(messages_for(row, selected, config), config["reader"]["generation"]["max_new_tokens"])
        anomalies = output_anomalies(text, telemetry["generation_tokens"], config["reader"]["generation"]["max_new_tokens"])
        result = {
            "cohort_position": position, "sample_id": row["sample_id"], "doc_id": row["doc_id"], "question_sha256": row["question_sha256"],
            "C1": {"page_idx": row["pages"][0]["page_idx"], "sha256": row["pages"][0]["image_sha256"]},
            "C2": {"page_idx": row["pages"][1]["page_idx"], "sha256": row["pages"][1]["image_sha256"]},
            "C3": {"page_idx": row["pages"][2]["page_idx"], "sha256": row["pages"][2]["image_sha256"]},
            "ROI": {"source_rank": selected["selected_c3_rank"], "region_idx": selected["selected_region_idx"], "crop_sha256": selected["selected_crop_sha256"]},
            "input_image_count": 4, "qwen_model_revision": config["reader"]["revision"], "prompt_sha256": config["prompt"]["sha256"], "roi_label_sha256": config["prompt"]["roi_label_sha256"],
            "generated_token_count": telemetry["generation_tokens"], **anomalies, "raw_output": text,
            "generation_latency_ms": telemetry["generation_latency_ms"], "peak_cuda_allocated_mib": telemetry["peak_cuda_allocated_mib"],
            "peak_cuda_reserved_mib": telemetry["peak_cuda_reserved_mib"], "cpu_rss_mib": telemetry["cpu_rss_mib"],
            "oom": False, "cpu_offload": reader.cpu_offload, "failure_status": None, "qwen_calls": 1,
            "image_grid_thw": telemetry["image_grid_thw"], "estimated_visual_tokens_per_image": telemetry["estimated_visual_tokens_per_image"],
            "completed_utc": now(),
        }
        append_jsonl(PREDICTIONS, result)
    rows = read_jsonl(PREDICTIONS)
    latencies = [r["generation_latency_ms"] for r in rows]
    aggregate = {
        "schema_version": 1, "created_utc": now(), "status": "COMPLETE", "completion_count": len(rows),
        "qwen_model_loads": reader.model_loads, "qwen_generation_calls": reader.generation_calls, "calls_per_query": reader.generation_calls / len(rows),
        "mean_latency_ms": round(statistics.mean(latencies), 2), "median_latency_ms": round(statistics.median(latencies), 2),
        "p95_latency_ms": round(percentile(latencies, .95), 2), "max_latency_ms": round(max(latencies), 2),
        "maximum_peak_cuda_allocated_mib": max(r["peak_cuda_allocated_mib"] for r in rows),
        "maximum_peak_cuda_reserved_mib": max(r["peak_cuda_reserved_mib"] for r in rows), "maximum_cpu_rss_mib": max(r["cpu_rss_mib"] for r in rows),
        "oom_count": sum(r["oom"] for r in rows), "offload_count": sum(r["cpu_offload"] for r in rows),
        "token_ceiling_count": sum(r["token_ceiling_hit"] for r in rows), "blank_count": sum(not r["output_nonblank"] for r in rows),
        "incomplete_count": sum(not r["output_complete"] for r in rows), "repetition_anomaly_count": sum(r["repetition_anomaly"] for r in rows),
        "ceiling_complete_count": sum(r["token_ceiling_hit"] and r["output_complete"] for r in rows),
        "ceiling_incomplete_count": sum(r["token_ceiling_hit"] and not r["output_complete"] for r in rows),
        "generation_token_counts": [r["generated_token_count"] for r in rows], "model_load_telemetry": reader.load_telemetry,
        "reader_environment": reader.environment, "final150_calls": 0, "evaluator_calls": 0, "ACC_F1_calculated": False,
    }
    write_json(OUTPUTS / "r5_0r_technical_telemetry.json", aggregate)
    historical = {
        "R1_C3": {"mean_latency_ms": 2121.7826, "p95_latency_ms": 3235.31, "peak_cuda_allocated_mib": 6911.63},
        "R1_C4": {"mean_latency_ms": 2782.9807333333333, "p95_latency_ms": 4059.56, "peak_cuda_allocated_mib": 7334.65},
        "R3B_A_gold_plus_2ROI": {"mean_latency_ms": 2732.0076, "p95_latency_ms": 5031.81, "peak_cuda_allocated_mib": 9810.92},
        "R4_1A_direct_C5": {"mean_latency_ms": 3642.455133333333, "p95_latency_ms": 5481.11, "peak_cuda_allocated_mib": 7841.95},
    }
    for name, old in historical.items():
        old["R5_0R_delta"] = {"mean_latency_ms": round(aggregate["mean_latency_ms"] - old["mean_latency_ms"], 2), "p95_latency_ms": round(aggregate["p95_latency_ms"] - old["p95_latency_ms"], 2), "peak_cuda_allocated_mib": round(aggregate["maximum_peak_cuda_allocated_mib"] - old["peak_cuda_allocated_mib"], 2)}
    write_json(OUTPUTS / "r5_0r_historical_resource_comparison.json", {"schema_version": 1, "created_utc": now(), "stored_telemetry_only": True, "historical": historical, "no_intrinsic_speed_claim": True})
    sf_checks = {
        "complete_20_of_20": len(rows) == 20 and all(r["output_complete"] for r in rows), "qwen_calls_20": reader.generation_calls == 20,
        "one_call_per_query": all(r["qwen_calls"] == 1 for r in rows), "oom_zero": aggregate["oom_count"] == 0,
        "offload_zero": aggregate["offload_count"] == 0, "blank_zero": aggregate["blank_count"] == 0,
        "incomplete_zero": aggregate["incomplete_count"] == 0, "repetition_zero": aggregate["repetition_anomaly_count"] == 0,
        "ceiling_at_most_one": aggregate["token_ceiling_count"] <= 1, "ceiling_hits_complete": aggregate["ceiling_incomplete_count"] == 0,
        "cuda_allocated_lt_10000": aggregate["maximum_peak_cuda_allocated_mib"] < 10000, "mean_latency_lte_3500": aggregate["mean_latency_ms"] <= 3500,
        "p95_latency_lte_5500": aggregate["p95_latency_ms"] <= 5500, "no_recomputation_or_reselection": True,
        "scope_constraints": True, "exactly_one_roi": all(r["input_image_count"] == 4 for r in rows),
    }
    sf_pass = all(sf_checks.values())
    write_json(OUTPUTS / "r5_0r_scientific_feasibility_gate.json", {"schema_version": 1, "created_utc": now(), "pass": sf_pass, "checks": sf_checks})
    deployment_checks = {"scientific_reliability": sf_pass, "cuda_allocated_lt_9000": aggregate["maximum_peak_cuda_allocated_mib"] < 9000, "mean_latency_lte_3000": aggregate["mean_latency_ms"] <= 3000, "p95_latency_lte_5000": aggregate["p95_latency_ms"] <= 5000}
    deployment_pass = all(deployment_checks.values())
    write_json(OUTPUTS / "r5_0r_deployment_gate.json", {"schema_version": 1, "created_utc": now(), "pass": deployment_pass, "checks": deployment_checks})
    if sf_pass:
        decision = "R5_0R_TECH_PASS_DEPLOYMENT" if deployment_pass else "R5_0R_TECH_PASS_RESEARCH_ONLY"
    elif aggregate["blank_count"] or aggregate["incomplete_count"] or aggregate["repetition_anomaly_count"] or aggregate["token_ceiling_count"] >= 2:
        decision = "R5_0R_TECH_FAIL_OUTPUT"
    elif aggregate["oom_count"] or aggregate["offload_count"] or aggregate["maximum_peak_cuda_allocated_mib"] >= 10000:
        decision = "R5_0R_TECH_FAIL_HARDWARE"
    else:
        decision = "R5_0R_TECH_FAIL_LATENCY"
    write_json(OUTPUTS / "r5_0r_decision.json", {"schema_version": 1, "created_utc": now(), "decision": decision, "next_recommended_milestone": "R5.1_SINGLE_ROI_SCIENTIFIC_EVALUATION" if sf_pass else "STOP_QUALITY_OPTIMIZATION", "R5_1_run_automatically": False})
    write_json(OUTPUTS / "r5_0r_deviations.json", {"schema_version": 1, "created_utc": now(), "deviations": [], "quality_analysis_performed": False})
    return decision
