import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "src"))

from r51.config import *
from r51.io_utils import canonical_sha, read_json, read_jsonl, sha256_file, write_json

c3 = read_jsonl(R1_RAW)
selected = read_jsonl(ROI_SELECTED)
population = read_json(POPULATION)
roi_by_id = {r["sample_id"]: r for r in selected}
identities = []
for position, row in enumerate(c3):
    roi = roi_by_id[row["sample_id"]]
    identities.append({
        "position": position, "sample_id": row["sample_id"], "doc_id": row["doc_id"], "question_hash": row["question_hash"],
        "C3_page_ids": row["ordered_pages"], "C3_image_paths": row["ordered_png_paths"], "C3_image_sha256": row["page_image_sha256"],
        "ROI_source_rank": roi["selected_roi"]["c3_page_rank"], "ROI_region_idx": roi["selected_roi"]["region_idx"],
        "ROI_crop_path": roi["selected_roi"]["crop_path"], "ROI_crop_sha256": roi["selected_roi"]["crop_sha256"],
        "ROI_selection_score": roi["selected_roi"]["maxsim_score"], "ROI_candidate_identity": roi["selected_roi"]["candidate_identity_sha256"],
    })

r1_protocol = {
    "role": "user",
    "content_pattern": [
        {"repeat_for_each_page": [{"type": "text", "text": "Retrieved page rank {rank_1_based}:"}, {"type": "image"}]},
        {"type": "text", "text": "Answer the question briefly using only the retrieved pages. If the answer is absent, say Not answerable.\nQuestion: {question}"},
    ],
}
config = {
    "schema_version": 1,
    "milestone": "R5.1_LOCKED_REAL_C3_SINGLE_ROI_SCIENTIFIC_EVALUATION",
    "scientific_status": ["EXPLORATORY", "REUSED_FINAL150", "INTERNAL_DESIGN_SELECTION", "NOT_INDEPENDENT_CONFIRMATION"],
    "starting_head": "da0760d1227b969418ef3f8c8e4086a4970385f7",
    "population": {
        "n": 150, "exact_order": True, "benchmark": "MMLongBench-Doc V1 frozen final150",
        "artifact_sha256": sha256_file(POPULATION), "order_sha256": canonical_sha([r["sample_id"] for r in population]),
        "input_identities": identities,
    },
    "baseline": {
        "arm": "B0_FROZEN_R1_C3", "rerun": False, "raw_artifact_sha256": sha256_file(R1_RAW),
        "evaluated_artifact_sha256": sha256_file(R1_EVALUATED),
        "evaluated_C3_identity_sha256": canonical_sha([{k: r[k] for k in ("sample_id", "doc_id", "question_hash", "api_extracted_answer", "official_score")} for r in read_jsonl(R1_EVALUATED) if r["system"] == "C3"]),
    },
    "ROI_policy": {
        "selected_artifact_sha256": sha256_file(ROI_SELECTED), "region_manifest_sha256": sha256_file(ROI_REGIONS),
        "cache_lock_sha256": sha256_file(ROI_CACHE_LOCK), "policy_code_sha256": sha256_file(ROI_POLICY_CODE),
        "dpi": 288, "geometry": "3x3 overlapping half-page crops", "regions_per_page": 9, "candidates_per_query": 27,
        "backbone_revision": "30ab955d073de4a91dc5a288e8c97226647e3e5a", "adapter_revision": "6e6cf48566f6fbb8eb429a4bf90f39006d703317",
        "scoring": "query-conditioned multi-vector MaxSim", "sort": ["score descending", "C3 rank ascending", "region_idx ascending"],
        "selected_count": 1, "execute_policy": False,
    },
    "treatment": {"arm": "A_C3_PLUS_ONE_FROZEN_ROI_WITH_FROZEN_PROVENANCE_LABEL", "images_per_query": 4, "image_order": ["C1_FULL_PAGE", "C2_FULL_PAGE", "C3_FULL_PAGE", "FROZEN_SELECTED_SINGLE_ROI"], "qwen_calls_per_query": 1},
    "reader": {
        "repository": "Qwen/Qwen3-VL-8B-Instruct", "revision": "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b",
        "snapshot_path": "C:/Users/Admin/.cache/huggingface/hub/models--Qwen--Qwen3-VL-8B-Instruct/snapshots/0c351dd01ed87e9c1b53cbc748cba10e6187ff3b",
        "quantization": {"load_in_4bit": True, "bnb_4bit_quant_type": "nf4", "bnb_4bit_use_double_quant": True, "bnb_4bit_compute_dtype": "bfloat16"},
        "device_map": "auto", "attention_backend": "sdpa", "batch_size": 1,
        "processor": {"min_pixels": 200704, "max_pixels": 401408}, "generation": {"max_new_tokens": 64, "do_sample": False},
    },
    "prompt": {
        "r1_protocol": r1_protocol, "semantic_instruction": r1_protocol["content_pattern"][1]["text"],
        "sha256": "93b16c935f386af4b17f91fa27fcc3eb5dee31057b55baaa35371f5d353176ac",
        "roi_label_template": "Supplementary high-resolution crop from retrieved page rank C{rank}:",
        "roi_label_sha256": "860c6e96df8bd119d7acb2a5ed587306a0b49549c1f3d303857e0c0ee02871c9",
    },
    "raw_lock": {"required_before_evaluator": True, "commit_required": True, "minimum_hashes": ["population", "C3 identities", "ROI identities", "reader config", "prompt", "raw predictions", "telemetry", "failure states"]},
    "evaluator": {
        "model": "gpt-4o-2024-08-06", "prompt_sha256": "ceff04362f04f4d79fd34df36951da22f46eff07c1caf60e3708161e3f2197b3",
        "temperature": 0.0, "max_tokens": 256, "top_p": 1, "frequency_penalty": 0, "presence_penalty": 0, "maximum_attempts": 5,
        "scorer_sha256": "a6bcf5d6f2a8e8ecfb6b30a0cfb15fb08d670ac0797eab304281202e9845ae5e",
    },
    "metrics": ["ACC", "F1"],
    "statistics": {"paired_bootstrap": {"draws": 10000, "seed": 20260825}, "document_cluster_bootstrap": {"draws": 10000, "seed": 20260826, "cluster": "doc_id"}, "mcnemar": "exact two-sided on official_score > 0"},
    "subgroups": {"descriptive_only": True, "predeclared": list(CATEGORIES), "pass_fail_gate": False},
    "diagnostics": {"ROI_source_rank": "descriptive_only", "region_index": "distribution_preferred", "audited_mechanism": "NOT_AVAILABLE_if_ambiguous"},
    "practical_gate": {"delta_ACC_pp_gte": 0.0, "delta_F1_pp_gte": 3.0, "rescues_gt_regressions": True},
    "engineering_gate": {"rows": 150, "calls": 150, "calls_per_query": 1, "oom": 0, "cpu_offload": 0, "blank": 0, "incomplete": 0, "repetition": 0, "token_ceiling_max": 1, "ceiling_hits_complete": True, "peak_cuda_allocated_mib_lt": 10000, "mean_latency_ms_lte": 3500, "p95_latency_ms_lte": 5500},
    "deployment_target": {"peak_cuda_allocated_mib_lt": 9000, "mean_latency_ms_lte": 3000, "p95_latency_ms_lte": 5000, "same_reliability": True},
    "strength_labels": ["SINGLE_ROI_STRONG_UPGRADE", "SINGLE_ROI_PROMISING_UPGRADE", "SINGLE_ROI_ENGINEERING_REJECTED", "SINGLE_ROI_NOT_SUPPORTED"],
    "decision_labels": ["SELECT_SINGLE_ROI_UPGRADE", "SINGLE_ROI_WEAK_OR_MIXED", "SINGLE_ROI_NOT_BETTER_THAN_C3", "SINGLE_ROI_ENGINEERING_FAIL"],
    "failure_handling": {"generation_retry": False, "fail_closed": True, "no_treatment_change": True, "no_resume_partial_same_process_lifecycle": True},
    "stop_rule": "If practical gate fails, stop quality optimization in current thesis/RTX3060/V1-final150 scope; never start another quality experiment automatically.",
    "forbidden": ["C3_generation_rerun", "retrieval_rerun", "C5", "ROI_recomputation", "ROI_embedding_recomputation", "MaxSim_recomputation", "ROI_reselection", "screening", "clues", "OCR", "new_model", "agent", "reviewer", "router", "second_ROI", "deployment_mutation", "paper_mutation"],
}
write_json(PREREG, config)
