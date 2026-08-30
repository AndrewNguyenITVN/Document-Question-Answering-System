import json
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
WORKSPACE = PROJECT.parent
sys.path.insert(0, str(PROJECT / "src"))
from r50r.io_utils import read_jsonl, sha256_file, write_json

source = WORKSPACE / "qwen3_r5_0p_nonfinal_roi_preparation" / "outputs"
c3_path = source / "r5_0p_c3_input_manifest.jsonl"
roi_path = source / "r5_0p_selected_roi.jsonl"
raw_lock_path = source / "R5_0P_SELECTION_RAW_LOCK.json"
c3 = read_jsonl(c3_path)
roi = read_jsonl(roi_path)
roi_by_id = {row["sample_id"]: row for row in roi}
identities = []
for position, row in enumerate(c3):
    selected = roi_by_id[row["sample_id"]]
    identities.append({
        "cohort_position": position,
        "sample_id": row["sample_id"],
        "doc_id": row["doc_id"],
        "question_sha256": row["question_sha256"],
        "c1_sha256": row["pages"][0]["image_sha256"],
        "c2_sha256": row["pages"][1]["image_sha256"],
        "c3_sha256": row["pages"][2]["image_sha256"],
        "roi_source_rank": selected["selected_c3_rank"],
        "roi_region_idx": selected["selected_region_idx"],
        "roi_sha256": selected["selected_crop_sha256"],
    })
config = {
    "schema_version": 1,
    "milestone": "R5.0R_LOCKED_SINGLE_ROI_TECHNICAL_LIFECYCLE_GATE",
    "technical_only": True,
    "starting_head": "3ff85830d11be296f1600480df7d2be3a45cfa8e",
    "population": {
        "required_n": 20, "required_unique_documents": 15,
        "final150_sample_overlap_required": 0, "final150_document_overlap_required": 0,
        "preserve_R5_0P_order": True,
        "c3_manifest_sha256": sha256_file(c3_path),
        "selected_roi_sha256": sha256_file(roi_path),
        "raw_selection_lock_sha256": sha256_file(raw_lock_path),
        "input_identities": identities,
    },
    "reader": {
        "repository": "Qwen/Qwen3-VL-8B-Instruct",
        "revision": "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b",
        "snapshot_path": "C:/Users/Admin/.cache/huggingface/hub/models--Qwen--Qwen3-VL-8B-Instruct/snapshots/0c351dd01ed87e9c1b53cbc748cba10e6187ff3b",
        "quantization": {"load_in_4bit": True, "bnb_4bit_quant_type": "nf4", "bnb_4bit_use_double_quant": True, "bnb_4bit_compute_dtype": "bfloat16"},
        "device_map": "auto", "attention_backend": "sdpa", "batch_size": 1,
        "processor": {"min_pixels": 200704, "max_pixels": 401408},
        "generation": {"max_new_tokens": 64, "do_sample": False},
    },
    "prompt": {
        "semantic_instruction": "Answer the question briefly using only the retrieved pages. If the answer is absent, say Not answerable.\nQuestion: {question}",
        "r1_protocol": {
            "role": "user",
            "content_pattern": [
                {"repeat_for_each_page": [{"type": "text", "text": "Retrieved page rank {rank_1_based}:"}, {"type": "image"}]},
                {"type": "text", "text": "Answer the question briefly using only the retrieved pages. If the answer is absent, say Not answerable.\nQuestion: {question}"}
            ]
        },
        "sha256": "93b16c935f386af4b17f91fa27fcc3eb5dee31057b55baaa35371f5d353176ac",
        "roi_label_template": "Supplementary high-resolution crop from retrieved page rank C{rank}:",
        "roi_label_sha256": "860c6e96df8bd119d7acb2a5ed587306a0b49549c1f3d303857e0c0ee02871c9",
        "image_order": ["C1_FULL_PAGE", "C2_FULL_PAGE", "C3_FULL_PAGE", "FROZEN_SELECTED_SINGLE_ROI"],
    },
    "telemetry": {"cuda_synchronize_before_after_generation": True, "reset_peak_per_call": True, "latency_scope": "model.generate only", "cpu_rss_sampler_interval_ms": 20},
    "anomalies": {
        "blank": "raw_output.strip() is empty",
        "incomplete": "blank, unbalanced delimiters, dangling terminal connector/punctuation, or ceiling-hit long output without terminal closure",
        "pathological_repetition": "same contiguous 3-8 word sequence repeated at least three times",
        "token_ceiling": "generation_tokens equals 64",
    },
    "scientific_feasibility": {"complete_n": 20, "qwen_calls": 20, "calls_per_query": 1, "oom": 0, "cpu_offload": 0, "blank": 0, "incomplete": 0, "repetition": 0, "token_ceiling_max": 1, "ceiling_hits_complete": True, "peak_cuda_allocated_mib_lt": 10000, "mean_latency_ms_lte": 3500, "p95_latency_ms_lte": 5500},
    "deployment": {"peak_cuda_allocated_mib_lt": 9000, "mean_latency_ms_lte": 3000, "p95_latency_ms_lte": 5000},
    "failure_handling": {"fail_closed": True, "retry_generation": False, "change_token_budget": False, "resume_partial_lifecycle": False},
    "forbidden": ["final150_generation", "evaluator", "ACC", "F1", "gold", "correctness_inspection", "retrieval_rerun", "ColPali_load", "ROI_embedding_recomputation", "MaxSim_recomputation", "ROI_reselection", "C5", "screening", "clues", "OCR", "new_model", "agent", "router", "second_ROI"],
}
write_json(PROJECT / "R5_0R_TECHNICAL_CONFIG.json", config)
