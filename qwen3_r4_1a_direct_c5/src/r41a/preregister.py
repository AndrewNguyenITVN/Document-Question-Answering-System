from __future__ import annotations

from .config import (
    ANSWER_SCORER,
    C5_INPUTS,
    C5_INPUT_SHA,
    C5_VERIFICATION,
    EVALUATOR_PROMPT_SHA,
    EXTRACTION_PROMPT,
    OUTPUTS,
    POPULATION,
    PREREGISTERED,
    PROJECT,
    PROVENANCE,
    R1_EVALUATED,
    R1_METRICS,
    R1_RAW,
    R1_RESOURCES,
    READER_PROMPT_SHA,
    ROLLBACK,
    ROOT,
    SCORER_SHA,
    STARTING_HEAD,
    CATEGORIES,
    reader_config,
)
from .io_utils import canonical_sha, now_utc, read_json, read_jsonl, sha256_file, tree_sha256, write_json
from .verify import git, verify_c5, verify_provenance


def prepare() -> dict:
    provenance = verify_provenance(require_starting_head=True)
    c5_verification = verify_c5()
    population = read_json(POPULATION)
    c5 = read_jsonl(C5_INPUTS)
    r1_metrics = read_json(R1_METRICS)["new_qwen3_8b"]["C3"]
    reader = reader_config()
    scientific_config_sha = canonical_sha(
        {
            "reader": reader,
            "prompt_sha256": READER_PROMPT_SHA,
            "c5_input_sha256": C5_INPUT_SHA,
            "max_new_tokens": 64,
            "do_sample": False,
        }
    )
    mutable_scope_hashes = {
        name: tree_sha256(ROOT / name)
        for name in (
            "qwen3_reader_upgrade",
            "qwen3_r2_bottleneck_analysis",
            "qwen3_r3a_bottleneck_intervention",
            "qwen3_r3b_auto_roi_evaluation",
            "qwen3_r3c_minimal_quality_upgrade",
            "qwen3_r4_sleuth_lite",
            "deployment_freeze",
            "bfull_c3_full_v1",
            "BEAI",
            "DocumentChatCore",
            "paper",
        )
    }
    rollback = {
        "schema_version": 1,
        "created_utc": now_utc(),
        "starting_head": STARTING_HEAD,
        "historical_provenance": provenance["checks"],
        "c5_artifact_sha256": C5_INPUT_SHA,
        "protected_scope_tree_sha256": mutable_scope_hashes,
    }
    prereg = {
        "schema_version": 1,
        "created_utc": now_utc(),
        "milestone": "R4.1A locked direct Qwen3-C5 scientific evaluation",
        "required_report_language": "R4.1A is an exploratory internal design-selection study on the previously exposed final150 population. It evaluates the missing direct Qwen3-C5 control and is not presented as independent external confirmation.",
        "scientific_status": ["EXPLORATORY", "INTERNAL_DESIGN_SELECTION", "REUSED_FINAL150"],
        "population": {
            "name": "exact final150",
            "n": 150,
            "population_sha256": sha256_file(POPULATION),
            "sample_ids_in_order": [row["sample_id"] for row in population],
            "document_cluster": "doc_id",
        },
        "candidate": {
            "name": "DIRECT_QWEN3_C5",
            "architecture": "exact persisted ColPali C5 -> frozen Qwen3-VL-8B NF4 -> answer",
            "c5_input_path": str(C5_INPUTS.relative_to(ROOT)),
            "c5_input_sha256": C5_INPUT_SHA,
            "five_pages_per_query": True,
            "input_order": "C5 rank 1,2,3,4,5 unchanged",
            "qwen_calls_per_query": 1,
            "retrieval_rerun": False,
        },
        **reader,
        "prompt": {
            "semantic_prompt_sha256": READER_PROMPT_SHA,
            "source": "exact frozen R1 prompt protocol",
            "source_file_sha256": sha256_file(ROOT / "qwen3_reader_upgrade" / "src" / "r1" / "prompt_protocol.py"),
        },
        "scientific_config_sha256": scientific_config_sha,
        "baseline": {
            "name": "frozen real-C3 Qwen3 final150",
            "rerun": False,
            "raw_path": str(R1_RAW.relative_to(ROOT)),
            "raw_sha256": sha256_file(R1_RAW),
            "evaluated_path": str(R1_EVALUATED.relative_to(ROOT)),
            "evaluated_sha256": sha256_file(R1_EVALUATED),
            "acc": r1_metrics["acc"],
            "f1": r1_metrics["f1"],
        },
        "evaluator": {
            "requested_model": "gpt-4o-2024-08-06",
            "prompt_sha256": EVALUATOR_PROMPT_SHA,
            "scorer_sha256": SCORER_SHA,
            "temperature": 0.0,
            "max_tokens": 256,
            "top_p": 1,
            "frequency_penalty": 0,
            "presence_penalty": 0,
            "maximum_attempts": 5,
        },
        "metrics": ["ACC", "F1"],
        "statistics": {
            "paired_bootstrap": {"draws": 10000, "seed": 20260825},
            "document_cluster_bootstrap": {"draws": 10000, "seed": 20260826, "cluster": "doc_id"},
            "mcnemar": "exact two-sided on official_score > 0",
        },
        "subgroups": {"names": list(CATEGORIES), "descriptive_only": True, "no_router": True},
        "transition_analysis": {
            "binary_correct": "official_score > 0",
            "conditioned_retrieval": ["NONE", "PARTIAL", "COMPLETE"],
            "page_addition": ["C5_ADDS_AUDITED_EVIDENCE", "C5_ADDS_NO_NEW_AUDITED_EVIDENCE"],
            "descriptive_only": True,
        },
        "practical_gate": {
            "name": "DIRECT_C5_PRACTICAL_PASS",
            "all": ["delta_ACC_pp >= 0.00", "delta_F1_pp >= 3.00", "rescues > regressions"],
        },
        "engineering_gate": {
            "all": [
                "qwen_calls_per_query == 1",
                "OOM == 0",
                "CPU_offload == 0",
                "complete_outputs == 150",
                "systematic_truncation_or_repetition == 0",
                "peak_cuda_allocated_mib < 10000",
                "mean_generation_latency_ms <= 4000",
                "p95_generation_latency_ms <= 6000",
                "OCR == 0",
                "new_model == 0",
                "agent == 0",
            ]
        },
        "strength_labels": ["DIRECT_C5_STRONG_UPGRADE", "DIRECT_C5_PROMISING_UPGRADE", "DIRECT_C5_ENGINEERING_REJECTED", "DIRECT_C5_NOT_SUPPORTED"],
        "decision_labels": ["SELECT_DIRECT_C5_UPGRADE", "DIRECT_C5_WEAK_OR_MIXED", "DIRECT_C5_NOT_BETTER_THAN_C3", "DIRECT_C5_ENGINEERING_FAIL"],
        "failure_handling": {
            "generation_failure": "record and fail closed; no config retry",
            "raw_lock_before_evaluator": True,
            "no_score_driven_tuning": True,
            "no_automatic_deployment": True,
        },
    }
    write_json(ROLLBACK, rollback)
    write_json(PREREGISTERED, prereg)
    write_json(PROVENANCE, provenance)
    write_json(C5_VERIFICATION, c5_verification)
    write_json(
        OUTPUTS / "r4_1a_deviations.json",
        {"schema_version": 1, "created_utc": now_utc(), "deviations": [], "post_generation_config_changes": False},
    )
    return {"rollback": rollback, "prereg": prereg, "provenance": provenance, "c5": c5_verification}
