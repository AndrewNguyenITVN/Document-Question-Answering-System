from __future__ import annotations

import subprocess
from pathlib import Path

from .config import (
    BRANCH, FINAL150, FINAL_C3, FINAL_C5, FINAL_C5_SHA, PROJECT, PROVENANCE, QWEN_REVISION,
    R1, R2, R3A, R3B, R3C, R4, R41A, R41A_LOCK_SHA, R4_COHORT, ROLLBACK, ROOT,
    SCREEN_CONFIG, STARTING_HEAD, TECH_POP, VALIDATION_IMAGES, VALIDATION_INPUTS,
    VALIDATION_MANIFEST, VALIDATION_POP, VALIDATION_RANKINGS, frozen_reader_config, prompt_sha, SCREEN_PROMPT,
    IDENTITY,
)
from .io_utils import canonical_sha, now_utc, read_json, read_jsonl, sha256_file, tree_sha256, write_json, write_jsonl


TAGS = {
    "R1": ("r1-qwen3-vl-8b-reader-upgrade-v1", "5dca621257953594785d9cb70ad8a72a620086bf"),
    "R2": ("r2-qwen3-oracle-decomposition-v1", "f7e28bc0b50b96d94050ac696d5bc03690ae9ea9"),
    "R3B-A": ("r3b-a-locked-auto-roi-evaluation-v1", "b8a9f2b2c767ec145c9cc02e625fbf6b9979a7f2"),
    "R4.1A": ("r4-1a-direct-qwen3-c5-evaluation-v1", STARTING_HEAD),
}


PROTECTED = {
    "qwen3_reader_upgrade": R1,
    "qwen3_r2_bottleneck_analysis": R2,
    "qwen3_r3a_bottleneck_intervention": R3A,
    "qwen3_r3b_auto_roi_evaluation": R3B,
    "qwen3_r3c_minimal_quality_upgrade": R3C,
    "qwen3_r4_sleuth_lite": R4,
    "qwen3_r4_1a_direct_c5": R41A,
    "deployment_freeze": ROOT / "deployment_freeze",
    "bfull_c3_full_v1": ROOT / "bfull_c3_full_v1",
    "BEAI": ROOT / "BEAI",
    "DocumentChatCore": ROOT / "DocumentChatCore",
    "paper": ROOT / "paper",
}


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def _provenance() -> dict:
    if git("branch", "--show-current") != BRANCH or git("rev-parse", "HEAD") != STARTING_HEAD:
        raise RuntimeError("R4.0B must start on the isolated branch at the locked R4.1A final commit")
    checks = {}
    for name, (tag, expected) in TAGS.items():
        actual = git("rev-list", "-n", "1", tag)
        checks[name] = {"tag": tag, "expected": expected, "actual": actual, "pass": actual == expected}
    r3c = read_json(R3C / "outputs" / "R3C_FAILURE_EVIDENCE_LOCK.json")
    checks["R3C"] = {
        "failure_commit": "204b2f4dc11b45acc2dff3097eb799c89028cbfc",
        "status": r3c["status"],
        "final150_generation_calls": r3c["final150_generation_calls"],
        "evaluator_calls": r3c["evaluator_calls"],
        "pass": r3c["status"] == "FAIL_CLOSED_BEFORE_FINAL150" and r3c["final150_generation_calls"] == 0 and r3c["evaluator_calls"] == 0,
    }
    r4_accept = read_json(R4 / "outputs" / "r4_technical_acceptance.json")
    r4_direct = read_json(R4 / "outputs" / "r4_direct_c5_technical_gate.json")
    checks["R4.0"] = {
        "commit": "57e48b18f79233099b79625ee0a7f2007cd3d684",
        "decision": r4_accept["decision"],
        "direct_c5_pass": r4_direct["pass"],
        "pass": r4_accept["decision"] == "R4_TECH_GATE_FAIL_FORMAT" and r4_direct["pass"],
    }
    lock_sha = sha256_file(R41A / "outputs" / "R4_1A_MAIN_RESULTS_LOCK.json")
    metrics = read_json(R41A / "outputs" / "r4_1a_metrics.json")
    decision = read_json(R41A / "outputs" / "r4_1a_decision.json")
    added = read_json(R41A / "outputs" / "r4_1a_page_addition_analysis.json")["page_addition"]
    checks["R4.1A_lock_and_result"] = {
        "main_lock_expected": R41A_LOCK_SHA,
        "main_lock_actual": lock_sha,
        "C3": metrics["C3"],
        "DIRECT_C5": metrics["DIRECT_C5"],
        "delta": metrics["delta"],
        "decision": decision["final_decision"],
        "strength": decision["strength_classification"],
        "motivation": {
            "C5_ADDS_AUDITED_EVIDENCE": added["C5_ADDS_AUDITED_EVIDENCE"]["delta"],
            "C5_ADDS_NO_NEW_AUDITED_EVIDENCE": added["C5_ADDS_NO_NEW_AUDITED_EVIDENCE"]["delta"],
        },
        "pass": (
            lock_sha == R41A_LOCK_SHA
            and decision["final_decision"] == "DIRECT_C5_WEAK_OR_MIXED"
            and decision["strength_classification"] == "DIRECT_C5_NOT_SUPPORTED"
            and abs(metrics["C3"]["acc"] - 0.3032918747228023) < 1e-15
            and abs(metrics["C3"]["f1"] - 0.37289984597065856) < 1e-15
            and abs(metrics["DIRECT_C5"]["acc"] - 0.30983083958572183) < 1e-15
            and abs(metrics["DIRECT_C5"]["f1"] - 0.36450687010084926) < 1e-15
        ),
    }
    if not all(item["pass"] for item in checks.values()):
        raise RuntimeError(f"provenance failure: {checks}")
    return {"schema_version": 1, "created_utc": now_utc(), "branch": BRANCH, "starting_head": STARTING_HEAD, "checks": checks, "pass": True}


def _identity() -> tuple[dict, list[dict]]:
    if sha256_file(FINAL_C5) != FINAL_C5_SHA:
        raise RuntimeError("final C5 SHA mismatch")
    c3, c5 = read_jsonl(FINAL_C3), read_jsonl(FINAL_C5)
    mismatches = []
    for left, right in zip(c3, c5):
        if left["sample_id"] != right["sample_id"] or left["ordered_pages"] != right["ordered_pages"][:3]:
            mismatches.append({"sample_id_c3": left["sample_id"], "sample_id_c5": right["sample_id"], "c3": left["ordered_pages"], "c5_first3": right["ordered_pages"][:3]})
    rankings = read_jsonl(VALIDATION_RANKINGS)
    safe_rows = []
    for row in rankings:
        top5 = sorted(row["ranking"], key=lambda item: item["rank"])[:5]
        if [item["rank"] for item in top5] != [1, 2, 3, 4, 5]:
            raise RuntimeError(f"invalid validation top5: {row['sample_id']}")
        pages = []
        for item in top5:
            image = VALIDATION_IMAGES / row["doc_id"] / f"page_{item['page_idx']:04d}.png"
            if not image.is_file():
                raise FileNotFoundError(image)
            pages.append({
                "c5_rank": f"P{item['rank']}",
                "page_idx_zero_based": item["page_idx"],
                "image_path": str(image.resolve()),
                "image_sha256": sha256_file(image),
            })
        safe_rows.append({
            "sample_id": row["sample_id"],
            "doc_id": row["doc_id"],
            "question": row["question"],
            "question_sha256": canonical_sha(row["question"]),
            "five_pages": pages,
            "fixed_c3_pages": [item["page_idx_zero_based"] for item in pages[:3]],
            "persisted_c5_pages": [item["page_idx_zero_based"] for item in pages],
        })
    population = read_json(VALIDATION_POP)
    if len(safe_rows) != 150 or [r["sample_id"] for r in safe_rows] != [r["sample_id"] for r in population]:
        raise RuntimeError("validation ranking/population mismatch")
    result = {
        "schema_version": 1,
        "created_utc": now_utc(),
        "final150": {
            "c3_artifact": str(FINAL_C3.relative_to(ROOT)),
            "c3_sha256": sha256_file(FINAL_C3),
            "c5_artifact": str(FINAL_C5.relative_to(ROOT)),
            "c5_sha256": sha256_file(FINAL_C5),
            "rows": len(c5),
            "c3_equals_c5_P1_P2_P3": not mismatches,
            "mismatches": mismatches,
        },
        "validation": {
            "population_artifact": str(VALIDATION_POP.relative_to(ROOT)),
            "population_sha256": sha256_file(VALIDATION_POP),
            "full_ranking_artifact": str(VALIDATION_RANKINGS.relative_to(ROOT)),
            "full_ranking_sha256": sha256_file(VALIDATION_RANKINGS),
            "fixed_C3_definition": "persisted ColPali ranks P1,P2,P3 from the same frozen full ranking",
            "persisted_C5_definition": "persisted ColPali ranks P1..P5 from the same frozen full ranking",
            "c3_equals_c5_P1_P2_P3": True,
            "rows": len(safe_rows),
        },
        "retrieval_rerun": False,
        "embedding_rerun": False,
        "pass": not mismatches and len(c3) == len(c5) == 150,
    }
    if not result["pass"]:
        raise RuntimeError("C3/C5 rank identity mismatch")
    return result, safe_rows


def prepare() -> dict:
    for path in (SCREEN_CONFIG,):
        if path.exists():
            raise RuntimeError(f"pre-screen config already exists: {path}")
    provenance = _provenance()
    identity, safe_rows = _identity()
    r4_cohort = read_json(R4_COHORT)
    safe_by_id = {row["sample_id"]: row for row in safe_rows}
    final = read_json(FINAL150)
    final_ids = {row["sample_id"] for row in final}
    final_docs = {row["doc_id"] for row in final}
    cohort_ids = [row["sample_id"] for row in r4_cohort["samples"]]
    cohort_docs = [row["doc_id"] for row in r4_cohort["samples"]]
    if len(cohort_ids) != len(set(cohort_ids)) or len(cohort_ids) != 20:
        raise RuntimeError("R4 cohort identity failure")
    if set(cohort_ids) & final_ids or set(cohort_docs) & final_docs:
        raise RuntimeError("R4 cohort overlaps final150")
    for case in r4_cohort["samples"]:
        safe = safe_by_id[case["sample_id"]]
        if case["five_test_pages"] != safe["five_pages"]:
            raise RuntimeError(f"technical input drift: {case['sample_id']}")
    config = {
        "schema_version": 1,
        "created_utc": now_utc(),
        "status": "TECHNICAL_PLUS_NON_FINAL_EVIDENCE_RETENTION_DIAGNOSTIC",
        **frozen_reader_config(),
        "screen": {
            "prompt": SCREEN_PROMPT,
            "prompt_sha256": prompt_sha(),
            "max_new_tokens": 16,
            "do_sample": False,
            "contract": "exactly one SELECT line; 1..3 distinct P1..P5 ranks",
            "semantic_repairs": 0,
        },
        "final_technical": {"prompt_sha256": "93b16c935f386af4b17f91fa27fcc3eb5dee31057b55baaa35371f5d353176ac", "max_new_tokens": 64, "do_sample": False},
        "stage_a": {
            "cohort_sha256": sha256_file(R4_COHORT),
            "n": 20,
            "scientific_feasibility": {
                "format": "20/20 parser valid; zero blank/ceiling/repetition/invalid/duplicate/repairs",
                "final": "20/20 complete; zero blank/ceiling/repetition",
                "calls_per_valid_query": 2,
                "oom": 0,
                "cpu_offload": 0,
                "max_cuda_allocated_mib": 10.5 * 1024,
                "mean_screen_ms": 5000,
                "mean_final_ms": 4000,
                "mean_total_ms": 9000,
                "p95_total_ms": 15000,
            },
            "deployment_target": {"max_cuda_allocated_mib": 10 * 1024, "mean_screen_ms": 4000, "mean_final_ms": 3000, "mean_total_ms": 7000, "p95_total_ms": 11000},
        },
        "stage_b": {
            "authorized_only_if_stage_a_scientific_pass": True,
            "population": "frozen non-final validation150",
            "screen_only": True,
            "raw_lock_before_gold_join": True,
            "retention_gate": {
                "hit_selected_gte_fixed_c3_hit3": True,
                "recall_selected_gte_fixed_c3_recall3": True,
                "evidence_rescues_gt_regressions": True,
                "added_evidence_any_retained_gt_not_retained": True,
            },
        },
        "forbidden": {"final150": True, "evaluator": True, "acc_f1": True, "retrieval_rerun": True, "ROI": True, "clues": True, "MORE_THAN_3": True, "OCR": True, "new_model": True, "agent": True},
    }
    rollback = {
        "schema_version": 1,
        "created_utc": now_utc(),
        "starting_head": STARTING_HEAD,
        "starting_branch": BRANCH,
        "history": {
            "R1": provenance["checks"]["R1"],
            "R2": provenance["checks"]["R2"],
            "R3B-A": provenance["checks"]["R3B-A"],
            "R3C": provenance["checks"]["R3C"],
            "R4.0": provenance["checks"]["R4.0"],
            "R4.1A": provenance["checks"]["R4.1A"],
            "R4.1A_main_lock_sha256": R41A_LOCK_SHA,
        },
        "protected_scope_tree_sha256": {name: tree_sha256(path) for name, path in PROTECTED.items()},
    }
    technical = {
        "schema_version": 1,
        "created_utc": now_utc(),
        "source": str(R4_COHORT.relative_to(ROOT)),
        "source_sha256": sha256_file(R4_COHORT),
        "n": 20,
        "unique_samples": 20,
        "same_order_and_inputs": True,
        "sample_ids": cohort_ids,
        "final150_sample_overlap": 0,
        "final150_document_overlap": 0,
        "contains_gold_or_answers": False,
        "pass": True,
    }
    write_json(ROLLBACK, rollback)
    write_json(SCREEN_CONFIG, config)
    write_json(PROVENANCE, provenance)
    write_json(IDENTITY, identity)
    write_json(TECH_POP, technical)
    write_jsonl(VALIDATION_INPUTS, safe_rows)
    write_json(PROJECT / "outputs" / "r4_0b_deviations.json", {"schema_version": 1, "created_utc": now_utc(), "deviations": []})
    return {"prompt_sha256": prompt_sha(), "technical_n": 20, "validation_n": len(safe_rows), "config_sha256": sha256_file(SCREEN_CONFIG)}
