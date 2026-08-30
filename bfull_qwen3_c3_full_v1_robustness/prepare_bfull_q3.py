from __future__ import annotations

import ast
import hashlib
import json
import os
import subprocess
from collections import Counter
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
OUTPUTS = HERE / "outputs"
SAMPLES = ROOT / "b1_m3docrag_test" / "data" / "MMLongBench-Doc" / "samples.json"
PDFS = SAMPLES.parent / "documents"
BFULL = ROOT / "bfull_c3_full_v1"
R1 = ROOT / "qwen3_reader_upgrade"
C3_INPUTS = BFULL / "outputs" / "bfull_c3_page_inputs.jsonl"
OLD_RAW = BFULL / "outputs" / "bfull_c3_raw_predictions.jsonl"
OLD_EVALUATED = BFULL / "outputs" / "bfull_c3_openai_extracted.jsonl"
OLD_METRICS = BFULL / "outputs" / "bfull_answerability_metrics.json"
OLD_RAW_LOCK = BFULL / "outputs" / "BFULL_RAW_PREDICTIONS_LOCK.json"
OLD_RESULTS_LOCK = BFULL / "outputs" / "BFULL_MAIN_RESULTS_LOCK.json"
OLD_PREREG = BFULL / "BFULL_PREREGISTERED_CONFIG.json"
R1_PREREG = R1 / "R1_PREREGISTERED_CONFIG.json"
R1_MODEL = R1 / "outputs" / "qwen3_model_verification.json"
ANSWER_EVAL = ROOT / "b1_m3docrag_test" / "src" / "b1_m3docrag" / "answer_eval.py"
EXTRACTION_PROMPT = ROOT / "b1_m3docrag_test" / "eval" / "prompt_for_answer_extraction.md"

STARTING_COMMIT = "f5e1ebf87e5739deef38bc6d2240a2c5e85271c0"
R5_TAG = "r5-1-single-roi-scientific-evaluation-v1"
DATASET_REVISION = "2ff6aa9237fc777b6627dc57a486e9225ac5fb86"
QA_SHA256 = "764560ad7757d20e5d6cc1662cccc23cf6e1f83b4585d027bb335b3a007b4876"
PDF_AGGREGATE_SHA256 = "46452b3f7930ec18456a097d9efa1b8e30104cccbaa8dd6fc13f7aef58dc8a34"
C3_SHA256 = "d8c8688f878d842568e6102a2fe4cd115c54406434195e1b28a03461bb468389"
OLD_RAW_SHA256 = "9a17f11131714b3da53ffb5ab713941de6ff05ba48018025876a2df0791dd99e"
OLD_EVALUATED_SHA256 = "a91f04728215c097ce66e131eee894ff9625b73a58eaf0b08f5767f5bbf3d4b8"
PROMPT_SHA256 = "93b16c935f386af4b17f91fa27fcc3eb5dee31057b55baaa35371f5d353176ac"
EVALUATOR_PROMPT_SHA256 = "ceff04362f04f4d79fd34df36951da22f46eff07c1caf60e3708161e3f2197b3"
SCORER_SHA256 = "a6bcf5d6f2a8e8ecfb6b30a0cfb15fb08d670ac0797eab304281202e9845ae5e"


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(temp, path)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def canonical_sha(value: Any) -> str:
    return hashlib.sha256(
        json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def sample_id(index: int, row: dict[str, Any]) -> str:
    stable = hashlib.sha1(f"{index}|{row['doc_id']}|{row['question']}".encode()).hexdigest()[:10]
    return f"mmlb-{index:04d}-{stable}"


def list_value(value: Any) -> list[Any]:
    parsed = value if isinstance(value, list) else ast.literal_eval(value)
    if not isinstance(parsed, list):
        raise ValueError("Expected list annotation")
    return parsed


def subgroup_tags(row: dict[str, Any]) -> list[str]:
    tags: set[str] = set()
    pages = list_value(row["evidence_pages"])
    if len(pages) > 1:
        tags.add("cross_page")
    elif len(pages) == 1:
        tags.add("single_page")
    sources = " ".join(str(value) for value in list_value(row["evidence_sources"])).lower()
    if "table" in sources:
        tags.add("table")
    if "chart" in sources or "figure" in sources:
        tags.add("chart_figure")
    if "text" in sources or "layout" in sources:
        tags.add("text_layout")
    return sorted(tags)


def pdf_verification() -> tuple[dict[str, str], str]:
    hashes = {path.name: sha256_file(path) for path in sorted(PDFS.glob("*.pdf"))}
    aggregate = hashlib.sha256(
        "".join(f"{name}:{digest}\n" for name, digest in hashes.items()).encode()
    ).hexdigest()
    return hashes, aggregate


def main() -> None:
    OUTPUTS.mkdir(parents=True, exist_ok=True)
    if git("rev-parse", "HEAD") != STARTING_COMMIT:
        raise RuntimeError("Scientific starting HEAD is not locked R5.1")
    if git("rev-list", "-n", "1", R5_TAG) != STARTING_COMMIT:
        raise RuntimeError("R5.1 tag mismatch")

    raw_dataset = read_json(SAMPLES)
    page_inputs = read_jsonl(C3_INPUTS)
    old_raw = read_jsonl(OLD_RAW)
    old_evaluated = read_jsonl(OLD_EVALUATED)
    old_prereg = read_json(OLD_PREREG)
    r1_prereg = read_json(R1_PREREG)
    r1_model = read_json(R1_MODEL)
    old_metrics = read_json(OLD_METRICS)

    pdf_hashes, pdf_aggregate = pdf_verification()
    if sha256_file(SAMPLES) != QA_SHA256 or pdf_aggregate != PDF_AGGREGATE_SHA256:
        raise RuntimeError("Dataset snapshot mismatch")
    if (len(raw_dataset), len(pdf_hashes)) != (1091, 135):
        raise RuntimeError("Dataset count mismatch")
    if sha256_file(C3_INPUTS) != C3_SHA256:
        raise RuntimeError("Historical C3 manifest drift")
    if sha256_file(OLD_RAW) != OLD_RAW_SHA256 or sha256_file(OLD_EVALUATED) != OLD_EVALUATED_SHA256:
        raise RuntimeError("Historical baseline prediction drift")
    if sha256_file(ANSWER_EVAL) != SCORER_SHA256 or sha256_file(EXTRACTION_PROMPT) != EVALUATOR_PROMPT_SHA256:
        raise RuntimeError("Frozen evaluator/scorer drift")
    if not (len(page_inputs) == len(old_raw) == len(old_evaluated) == 1091):
        raise RuntimeError("Historical row count mismatch")

    expected_eval_config = {
        "temperature": 0.0,
        "max_tokens": 256,
        "top_p": 1,
        "frequency_penalty": 0,
        "presence_penalty": 0,
    }
    evaluator_exact = (
        old_prereg["evaluator"]["requested_model"] == "gpt-4o-2024-08-06"
        and old_prereg["evaluator"]["prompt_sha256"] == EVALUATOR_PROMPT_SHA256
        and old_prereg["evaluator"]["score_answer_sha256"] == SCORER_SHA256
        and all(old_prereg["evaluator"][key] == value for key, value in expected_eval_config.items())
        and all(row["api_extraction_requested_model"] == "gpt-4o-2024-08-06" for row in old_evaluated)
        and all(row["api_extraction_model"] == "gpt-4o-2024-08-06" for row in old_evaluated)
        and all(row["api_extraction_prompt_sha256"] == EVALUATOR_PROMPT_SHA256 for row in old_evaluated)
        and all(row["api_extraction_config"] == expected_eval_config for row in old_evaluated)
        and all(row.get("api_extraction_error") is None for row in old_evaluated)
        and all("manual_score" not in row for row in old_evaluated)
    )
    if not evaluator_exact:
        raise RuntimeError("Baseline evaluator integrity is not exact")

    population_rows: list[dict[str, Any]] = []
    image_refs = 0
    unique_images: set[str] = set()
    for index, (source, pages, baseline, evaluated) in enumerate(zip(raw_dataset, page_inputs, old_raw, old_evaluated)):
        sid = sample_id(index, source)
        question_hash = hashlib.sha256(str(source["question"]).encode()).hexdigest()
        if not (
            sid == pages["sample_id"] == baseline["sample_id"] == evaluated["sample_id"]
            and index == pages["source_index"]
            and source["doc_id"] == pages["doc_id"] == baseline["doc_id"] == evaluated["doc_id"]
            and question_hash == pages["question_hash"] == baseline["question_hash"]
            and pages["ordered_pages"] == baseline["ordered_pages"]
            and pages["page_image_sha256"] == baseline["page_image_sha256"]
            and len(pages["ordered_pages"]) == len(pages["ordered_png_paths"]) == len(pages["page_image_sha256"]) == 3
        ):
            raise RuntimeError(f"C3 identity mismatch at source index {index}")
        for path_text, expected_hash in zip(pages["ordered_png_paths"], pages["page_image_sha256"]):
            image_path = Path(path_text)
            if not image_path.is_file() or sha256_file(image_path) != expected_hash:
                raise RuntimeError(f"Reader image identity mismatch: {image_path}")
            image_refs += 1
            unique_images.add(str(image_path))
        answerable = str(source["answer"]).strip().lower() != "not answerable"
        population_rows.append({
            "sample_id": sid,
            "source_index": index,
            "doc_id": source["doc_id"],
            "question_hash": question_hash,
            "answerable": answerable,
            "ordered_pages": pages["ordered_pages"],
            "ordered_png_paths": pages["ordered_png_paths"],
            "page_image_sha256": pages["page_image_sha256"],
            "page_set_sha256": pages["page_set_sha256"],
            "historical_reader_input_identity": pages["reader_input_identity"],
            "subgroup_tags": subgroup_tags(source) if answerable else [],
        })

    answerable_rows = [row for row in population_rows if row["answerable"]]
    unanswerable_rows = [row for row in population_rows if not row["answerable"]]
    if (len(population_rows), len(answerable_rows), len(unanswerable_rows), len({row["doc_id"] for row in population_rows})) != (1091, 847, 244, 135):
        raise RuntimeError("Frozen population composition mismatch")

    population_manifest = {
        "schema_version": 1,
        "status": "FROZEN_FULL_V1_ORDER_BEFORE_QWEN_GENERATION",
        "dataset_revision": DATASET_REVISION,
        "samples": 1091,
        "documents": 135,
        "answerable": 847,
        "unanswerable": 244,
        "sample_order_sha256": hashlib.sha256("\n".join(row["sample_id"] for row in population_rows).encode()).hexdigest(),
        "rows": population_rows,
    }
    answerable_manifest = {
        "schema_version": 1,
        "status": "PRIMARY_ANSWERABLE_POPULATION_FROZEN",
        "samples": 847,
        "documents": len({row["doc_id"] for row in answerable_rows}),
        "sample_ids": [row["sample_id"] for row in answerable_rows],
        "subgroup_identity": {name: [row["sample_id"] for row in answerable_rows if name in row["subgroup_tags"]] for name in ("single_page", "cross_page", "text_layout", "table", "chart_figure")},
    }
    unanswerable_manifest = {
        "schema_version": 1,
        "status": "SECONDARY_UNANSWERABLE_DIAGNOSTIC_FROZEN",
        "samples": 244,
        "documents": len({row["doc_id"] for row in unanswerable_rows}),
        "sample_ids": [row["sample_id"] for row in unanswerable_rows],
    }
    write_json(OUTPUTS / "bfull_q3_population_manifest.json", population_manifest)
    write_json(OUTPUTS / "bfull_q3_answerable_manifest.json", answerable_manifest)
    write_json(OUTPUTS / "bfull_q3_unanswerable_manifest.json", unanswerable_manifest)

    dataset_verification = {
        "schema_version": 1,
        "repository": "mayubo2333/MMLongBench-Doc",
        "version": "V1",
        "revision": DATASET_REVISION,
        "qa_sha256": sha256_file(SAMPLES),
        "pdf_aggregate_sha256": pdf_aggregate,
        "samples": 1091,
        "documents": 135,
        "answerable": 847,
        "unanswerable": 244,
        "sample_order_sha256": population_manifest["sample_order_sha256"],
        "pdf_sha256": pdf_hashes,
        "pass": True,
    }
    write_json(OUTPUTS / "bfull_q3_dataset_verification.json", dataset_verification)

    baseline_verification = {
        "schema_version": 1,
        "status": "HISTORICAL_OLD_BFULL_EXACTLY_VERIFIED",
        "old_reader_rerun": False,
        "reader": old_prereg["reader"],
        "raw_predictions": {"status": "AVAILABLE", "rows": 1091, "sha256": sha256_file(OLD_RAW)},
        "evaluated_predictions": {"status": "AVAILABLE", "rows": 1091, "sha256": sha256_file(OLD_EVALUATED)},
        "raw_lock_sha256": sha256_file(OLD_RAW_LOCK),
        "results_lock_sha256": sha256_file(OLD_RESULTS_LOCK),
        "metrics": {
            "overall": old_metrics["overall"],
            "answerable": old_metrics["answerable"],
            "unanswerable": old_metrics["unanswerable"],
        },
        "sample_order_exact": True,
        "raw_evaluated_order_exact": True,
    }
    write_json(OUTPUTS / "bfull_q3_historical_baseline_verification.json", baseline_verification)

    evaluator_compatibility = {
        "schema_version": 1,
        "decision": "BASELINE_EVALUATOR_EXACT_MATCH",
        "old_raw_predictions": "AVAILABLE",
        "old_evaluated_predictions": "AVAILABLE",
        "requested_and_returned_model": "gpt-4o-2024-08-06",
        "prompt_sha256": EVALUATOR_PROMPT_SHA256,
        "request_config": expected_eval_config,
        "score_answer_sha256": SCORER_SHA256,
        "manual_scores": 0,
        "future_new_payloads_requiring_authorization": 1091,
        "baseline_reevaluation_required": False,
    }
    write_json(OUTPUTS / "bfull_q3_baseline_evaluator_compatibility.json", evaluator_compatibility)

    c3_verification = {
        "schema_version": 1,
        "status": "EXACT_HISTORICAL_C3_INPUTS_REUSED",
        "historical_manifest": str(C3_INPUTS.relative_to(ROOT)),
        "historical_manifest_sha256": sha256_file(C3_INPUTS),
        "matched_samples": 1091,
        "total_samples": 1091,
        "mismatches": 0,
        "C1_matches": 1091,
        "C2_matches": 1091,
        "C3_matches": 1091,
        "rank_order_matches": 1091,
        "image_references_checked": image_refs,
        "unique_images_checked": len(unique_images),
        "missing_images": 0,
        "image_hash_mismatches": 0,
        "byte_identical_historical_reader_images": True,
        "retrieval_rerun": False,
        "rendering_rerun": False,
    }
    write_json(OUTPUTS / "bfull_q3_c3_identity_verification.json", c3_verification)

    model_snapshot = Path(r1_model["snapshot_path"])
    if not model_snapshot.is_dir():
        raise RuntimeError("Frozen Qwen3 snapshot is unavailable")
    for shard in r1_model["weight_shards"]:
        path = model_snapshot / shard["name"]
        if not path.is_file() or sha256_file(path) != shard["sha256"]:
            raise RuntimeError(f"Frozen Qwen3 weight mismatch: {path}")
    if r1_prereg["prompt"]["semantic_prompt_sha256"] != PROMPT_SHA256:
        raise RuntimeError("R1 prompt hash mismatch")

    frozen_reader = {
        "model": {
            "repository": "Qwen/Qwen3-VL-8B-Instruct",
            "revision": "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b",
            "snapshot_path": str(model_snapshot),
            "model_verification_sha256": sha256_file(R1_MODEL),
        },
        "quantization": r1_prereg["quantization"],
        "reader": r1_prereg["reader"],
        "prompt": r1_prereg["prompt"],
        "exact_images": 3,
        "image_provenance": "C1_C2_C3_FULL_PAGE_NO_ROI",
        "calls_per_query": 1,
    }
    scientific_config_sha256 = canonical_sha(frozen_reader)
    prereg = {
        "schema_version": 1,
        "milestone": "BFULL-Q3",
        "scientific_status": [
            "POST_SELECTION_FULL_POPULATION_ROBUSTNESS_VALIDATION",
            "FULL_V1_REUSED_POPULATION",
            "NOT_INDEPENDENT_CONFIRMATION",
            "NO_TUNING",
            "FROZEN_READER_TREATMENT"
        ],
        "starting_commit": STARTING_COMMIT,
        "preregistration_commit_resolution": "git commit containing this exact file, persisted into every raw row and raw lock before generation",
        "dataset": {
            "repository": "mayubo2333/MMLongBench-Doc",
            "version": "V1",
            "revision": DATASET_REVISION,
            "qa_sha256": QA_SHA256,
            "pdf_aggregate_sha256": PDF_AGGREGATE_SHA256,
            "samples": 1091,
            "documents": 135,
            "exact_order": True,
        },
        "population": {
            "primary": "answerable_847",
            "secondary": ["full_1091", "unanswerable_244"],
            "population_manifest_sha256": sha256_file(OUTPUTS / "bfull_q3_population_manifest.json"),
            "answerable_manifest_sha256": sha256_file(OUTPUTS / "bfull_q3_answerable_manifest.json"),
            "unanswerable_manifest_sha256": sha256_file(OUTPUTS / "bfull_q3_unanswerable_manifest.json"),
        },
        "historical_baseline": {
            "reader": "Qwen/Qwen2.5-VL-3B-Instruct",
            "reader_revision": "66285546d2b821cf421d4f5eb2576359d3770cd3",
            "raw_predictions_sha256": OLD_RAW_SHA256,
            "evaluated_predictions_sha256": OLD_EVALUATED_SHA256,
            "metrics": baseline_verification["metrics"],
            "old_model_rerun": False,
        },
        "C3_inputs": {
            "manifest": str(C3_INPUTS.relative_to(ROOT)),
            "manifest_sha256": C3_SHA256,
            "matched": 1091,
            "mismatches": 0,
            "retrieval_rerun": False,
            "exact_historical_image_hashes": True,
        },
        "treatment": frozen_reader,
        "scientific_config_sha256": scientific_config_sha256,
        "evaluator_compatibility": "BASELINE_EVALUATOR_EXACT_MATCH",
        "future_evaluator": {
            "authorization_required": True,
            "authorized_now": False,
            "payloads": 1091,
            "model": "gpt-4o-2024-08-06",
            "prompt_sha256": EVALUATOR_PROMPT_SHA256,
            **expected_eval_config,
            "score_answer_sha256": SCORER_SHA256,
        },
        "metrics_after_authorization_only": {
            "primary_answerable_847": ["ACC", "F1", "delta_ACC_pp", "delta_F1_pp"],
            "secondary_full_1091": ["ACC", "F1"],
            "secondary_unanswerable_244": ["ACC", "F1", "precision", "recall"],
        },
        "statistics_after_authorization_only": {
            "paired_bootstrap_draws": 10000,
            "paired_seed": 20260904,
            "document_cluster_bootstrap_draws": 10000,
            "document_cluster_seed": 20260905,
            "cluster": "doc_id",
            "mcnemar": "exact_two_sided",
        },
        "frozen_answerable_subgroups": {
            "categories": ["single_page", "cross_page", "text_layout", "table", "chart_figure"],
            "identity_source": "outputs/bfull_q3_answerable_manifest.json",
            "descriptive_only": True,
            "router_construction": False,
        },
        "interpretation_classification": {
            "FULL_READER_GAIN_STRONG": "delta ACC > 0 and delta F1 > 0 and rescues > regressions and both paired and document-cluster F1 lower CI > 0",
            "FULL_READER_GAIN_SUPPORTED": "delta ACC > 0 and delta F1 > 0 and rescues > regressions but one or both F1 lower CI <= 0",
            "FULL_READER_GAIN_MIXED": "ACC/F1 directions disagree or rescues <= regressions despite positive movement",
            "FULL_READER_GAIN_NOT_SUPPORTED": "delta ACC <= 0 and delta F1 <= 0",
        },
        "anomaly_definitions": {
            "token_ceiling_hit": "generation_tokens >= 64",
            "blank_output": "raw_prediction.strip() is empty",
            "incomplete_output": "token_ceiling_hit; conservative potential truncation diagnostic",
            "pathological_repetition": "at least 12 whitespace tokens and one normalized contiguous four-token window occurs at least three times",
            "quality_retry": False,
        },
        "infrastructure_policy": {
            "checkpoint_each_completed_row": True,
            "preserve_exact_order": True,
            "never_regenerate_valid_completed_rows": True,
            "failure": "record infrastructure event and stop; configuration changes forbidden",
        },
        "resource_metrics": [
            "model loads", "Qwen calls", "calls/query", "cold model-load latency",
            "generation mean/median/P95/max", "end-to-end reader latency",
            "peak CUDA allocated/reserved", "peak CPU RSS", "OOM", "CPU offload",
            "token ceiling", "blank", "incomplete", "pathological repetition"
        ],
        "raw_lock_required_before_evaluator": True,
        "no_tuning": True,
        "prohibited": [
            "retrieval rerun", "C4", "C5", "ROI", "Joint-MaxSim", "BM25", "BGE",
            "selector", "confidence gate", "abstention threshold", "training", "prompt change",
            "decoding change", "max_new_tokens change", "OCR", "agent", "router",
            "ACC/F1 before raw lock", "external evaluator before explicit authorization"
        ],
    }
    write_json(HERE / "BFULL_Q3_PREREGISTERED_CONFIG.json", prereg)

    provenance = {
        "schema_version": 1,
        "branch": git("branch", "--show-current"),
        "starting_scientific_head": git("rev-parse", "HEAD"),
        "r5_tag": R5_TAG,
        "r5_tag_commit": git("rev-list", "-n", "1", R5_TAG),
        "r5_exact": True,
        "phase2_p0a_branch_preserved": "phase2-p0a-auto-evidence-label-reconciliation" in git("branch", "--list"),
        "historical_artifacts_modified": False,
        "paper_modified": False,
    }
    write_json(OUTPUTS / "bfull_q3_provenance_verification.json", provenance)

    rollback = {
        "schema_version": 1,
        "milestone": "BFULL-Q3",
        "branch": "bfull-qwen3-c3-full-v1-robustness",
        "starting_commit": STARTING_COMMIT,
        "rollback_instruction": "Return to starting_commit; preserve R1-R5.1, PHASE2 branches/artifacts, paper, deployment, and historical BFULL.",
        "evaluated_results_lock_created": False,
        "scientific_final_tag_created": False,
    }
    write_json(HERE / "BFULL_Q3_ROLLBACK_POINT.json", rollback)

    print(json.dumps({
        "status": "PREFLIGHT_PASS_READY_TO_COMMIT_PREREGISTRATION",
        "population": {"total": 1091, "documents": 135, "answerable": 847, "unanswerable": 244},
        "baseline_evaluator": "BASELINE_EVALUATOR_EXACT_MATCH",
        "C3_matches": 1091,
        "image_hashes_checked": image_refs,
        "scientific_config_sha256": scientific_config_sha256,
        "future_evaluator_payloads": 1091,
    }, indent=2))


if __name__ == "__main__":
    main()
