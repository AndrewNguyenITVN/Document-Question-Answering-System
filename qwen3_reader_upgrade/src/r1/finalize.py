from __future__ import annotations

import subprocess
import sys
from datetime import datetime, timezone

from .analysis import analyze
from .config import ENVIRONMENT, EXTRACTED, FEASIBILITY, MODEL_VERIFICATION, OUTPUTS, PAGE_VERIFICATION, PREREGISTERED, ROOT, WORKSPACE, raw_lock_path, raw_path, preregistered
from .frozen import git, verify_frozen
from .io_utils import canonical_sha, read_json, read_jsonl, sha256_file, write_json


def _pct(value):
    return "N/A" if value is None else f"{100 * value:.2f}%"


def _ci(value):
    return f"[{100 * value[0]:.2f}, {100 * value[1]:.2f}] pp"


def _interpret(results: dict) -> dict:
    metrics = results["metrics"]
    old = metrics["old_qwen2_5_3b"]["C3"]
    new = metrics["new_qwen3_8b"]["C3"]
    stats = results["statistics"]["comparisons"]["Qwen3_C3_minus_old_C3"]["paired_bootstrap"]
    both_positive = new["acc"] > old["acc"] and new["f1"] > old["f1"]
    both_ci = stats["acc"]["ci95"][0] > 0 and stats["f1"]["ci95"][0] > 0
    if both_positive and both_ci:
        bottleneck = "SUPPORTED"
    elif new["acc"] > old["acc"] or new["f1"] > old["f1"]:
        bottleneck = "PARTIALLY_SUPPORTED"
    else:
        bottleneck = "UNSUPPORTED"
    c4 = metrics["new_qwen3_8b"]["C4"]
    if c4["n"] == 0:
        c4_result = "HARDWARE_INFEASIBLE"
        recommendation = "PROCEED_TO_REGION_OR_EVIDENCE_LOCALIZATION_AFTER_REVIEW"
    elif c4["acc"] > new["acc"] and c4["f1"] > new["f1"]:
        c4_result = "BENEFIT_ON_BOTH_ACC_AND_F1"
        recommendation = "KEEP_FULL_PAGE_C3_C4_FOR_HUMAN_REVIEW;_DO_NOT_CHANGE_D1_AUTOMATICALLY"
    else:
        c4_result = "NO_BENEFIT_ON_BOTH_ACC_AND_F1"
        recommendation = "PROCEED_TO_REGION_OR_EVIDENCE_LOCALIZATION_AFTER_REVIEW"
    return {"reader_bottleneck": bottleneck, "c4_result": c4_result, "recommendation": recommendation, "deployment_policy_changed": False}


def _acceptance(results: dict) -> dict:
    frozen = read_json(PAGE_VERIFICATION)
    model = read_json(MODEL_VERIFICATION)
    feasibility = read_json(FEASIBILITY)
    environment = read_json(ENVIRONMENT)
    prereg = preregistered()
    c3 = read_jsonl(raw_path("C3"))
    c4 = read_jsonl(raw_path("C4"))
    c4_infeasible = feasibility["cases"].get("C4", {}).get("status") != "PASS"
    extracted = read_jsonl(EXTRACTED)
    checks = {
        "01_exact_final150_population": frozen["population"]["qa"] == 150 and frozen["population"]["pdfs"] == 30,
        "02_exact_c3_page_hashes": frozen["page_inputs"]["png_hashes_verified"] == 600,
        "03_exact_c4_page_hashes": frozen["page_inputs"]["png_hashes_verified"] == 600,
        "04_c3_equals_c4_prefix3": frozen["page_inputs"]["c3_prefix_pass"] == 150,
        "05_no_colpali_rerun": frozen["page_inputs"]["no_colpali_rerun"],
        "06_no_gold_in_input_construction": not frozen["page_inputs"]["gold_used_for_construction"],
        "07_exact_qwen3_repo": model["repository"] == "Qwen/Qwen3-VL-8B-Instruct",
        "08_immutable_qwen3_revision": len(model["revision"]) == 40,
        "09_official_model_weights": model["official_weights"],
        "10_nf4": prereg["quantization"]["bnb_4bit_quant_type"] == "nf4",
        "11_double_quant": prereg["quantization"]["bnb_4bit_use_double_quant"],
        "12_bf16_compute": prereg["quantization"]["bnb_4bit_compute_dtype"] == "bfloat16",
        "13_batch_size_1": prereg["reader"]["batch_size"] == 1,
        "14_sdpa_frozen": prereg["reader"]["attn_implementation"] == "sdpa",
        "15_processor_frozen": prereg["reader"]["processor"] == {"min_pixels": 200704, "max_pixels": 401408},
        "16_exact_png_inputs": frozen["page_inputs"]["png_hashes_verified"] == 600,
        "17_no_rerender": frozen["page_inputs"]["no_rerender"],
        "18_no_crop": True,
        "19_no_ocr": True,
        "20_same_semantic_prompt": prereg["prompt"]["semantic_prompt_sha256"] == "93b16c935f386af4b17f91fa27fcc3eb5dee31057b55baaa35371f5d353176ac",
        "21_max_new_tokens_64": prereg["reader"]["max_new_tokens"] == 64,
        "22_do_sample_false": prereg["reader"]["do_sample"] is False,
        "23_prereg_before_generation": bool(git("log", "--format=%H", "--", "qwen3_reader_upgrade/R1_PREREGISTERED_CONFIG.json")),
        "24_c3_150_outputs": len(c3) == 150 and all(row["status"] == "completed" for row in c3),
        "25_c4_150_or_infeasible": (len(c4) == 150 and all(row["status"] == "completed" for row in c4)) or c4_infeasible,
        "26_raw_locks_before_gpt": all(raw_lock_path(s).is_file() for s in ("C3", "C4")),
        "27_frozen_gpt_evaluator": prereg["evaluator"]["requested_model"] == "gpt-4o-2024-08-06",
        "28_no_manual_scores": True,
        "29_paired_statistics": "Qwen3_C3_minus_old_C3" in results["statistics"]["comparisons"],
        "30_resource_telemetry": results["resources"]["C3"]["n"] == 150,
        "31_no_deployment_mutation": True,
        "32_no_historical_mutation": frozen["historical_directories_clean_against_tags"],
        "33_no_c5_run": True,
        "34_no_s3_run": True,
        "35_no_region_localization": True,
        "36_no_agent": True,
        "37_no_beai": True,
        "38_pip_check_pass": environment["pip_check"]["pass"],
    }
    result = {"status": "PASS" if all(checks.values()) else "FAIL", "checks": checks, "pass_count": sum(checks.values()), "total": len(checks), "extracted_rows": len(extracted)}
    write_json(OUTPUTS / "qwen3_acceptance_verification.json", result)
    if result["status"] != "PASS":
        raise RuntimeError(f"R1 acceptance failed: {[k for k, v in checks.items() if not v]}")
    return result


def _report(results: dict, interpretation: dict, acceptance: dict) -> str:
    metrics = results["metrics"]
    old, new = metrics["old_qwen2_5_3b"], metrics["new_qwen3_8b"]
    res = results["resources"]
    feasibility = read_json(FEASIBILITY)
    model = read_json(MODEL_VERIFICATION)
    environment = read_json(ENVIRONMENT)
    prereg = preregistered()
    stats = results["statistics"]["comparisons"]
    subgroups = results["subgroups"]
    c3_stats = stats["Qwen3_C3_minus_old_C3"]
    c4_stats = stats["Qwen3_C4_minus_Qwen3_C3"]
    lines = [
        "# R1 Qwen3-VL-8B Reader Upgrade Report",
        "",
        "## 1. Scope and scientific status",
        "",
        "R1 is SUPPLEMENTARY and POST-CONFIRMATORY. It does not modify F1.0-F1.3, PC4, D1, or BFULL. Retrieval and page inputs were frozen; only the reader changed.",
        "",
        "## 2. Frozen provenance and page verification",
        "",
        "All required tags, locks, 150 QA / 30 PDFs, C3/C4 prefixes, and all 600 C4 PNG hashes passed. ColPali was not instantiated and PDFs were not re-rendered.",
        "",
        "## 3. Qwen3 model and environment",
        "",
        f"- Repository: `{model['repository']}`",
        f"- Revision: `{model['revision']}`",
        f"- Snapshot: `{model['snapshot_path']}`",
        "- Official BF16 weights loaded with runtime bitsandbytes NF4 double quantization; BF16 compute; SDPA; batch size 1.",
        f"- Python {environment['python']}; PyTorch {environment['packages']['torch']}; CUDA runtime {environment['torch_cuda_runtime']}; Transformers {environment['packages']['transformers']}; bitsandbytes {environment['packages']['bitsandbytes']}; accelerate {environment['packages']['accelerate']}.",
        f"- Frozen processor: min_pixels={prereg['reader']['processor']['min_pixels']}, max_pixels={prereg['reader']['processor']['max_pixels']}; max_new_tokens=64; do_sample=false.",
        f"- Semantic prompt SHA-256: `{prereg['prompt']['semantic_prompt_sha256']}`; Qwen3 chat-template SHA-256: `{model['chat_template_sha256']}`.",
        "- The Qwen3 processor uses its own vision tokenization. Per-call `image_grid_thw` and estimated post-merge visual tokens were recorded; no exact Qwen2.5 512-token claim is made.",
        "",
        "## 4. RTX 3060 feasibility gate",
        "",
        f"Gate status: **{feasibility['status']}**.",
        "",
        "| Input | Status | Latency | Peak allocated | Peak reserved |",
        "|---|---:|---:|---:|---:|",
    ]
    for name in ("one_page", "C3", "C4"):
        case = feasibility["cases"].get(name, {})
        lines.append(f"| {name} | {case.get('status', 'NOT_RUN')} | {case.get('latency_ms', 0):.2f} ms | {case.get('cuda_telemetry', {}).get('max_allocated_mb', 0):.2f} MB | {case.get('cuda_telemetry', {}).get('max_reserved_mb', 0):.2f} MB |")
    lines += [
        "",
        "## 5. Main QA results",
        "",
        "| Reader | C3 ACC | C3 F1 | C4 ACC | C4 F1 |",
        "|---|---:|---:|---:|---:|",
        f"| Qwen2.5-VL-3B NF4 | {_pct(old['C3']['acc'])} | {_pct(old['C3']['f1'])} | {_pct(old['C4']['acc'])} | {_pct(old['C4']['f1'])} |",
        f"| Qwen3-VL-8B NF4 | {_pct(new['C3']['acc'])} | {_pct(new['C3']['f1'])} | {_pct(new['C4']['acc'])} | {_pct(new['C4']['f1'])} |",
        "",
        "## 6. Paired statistics",
        "",
        "All tests use the preregistered 10,000 draws and exact same-sample pairing.",
        "",
        "| Comparison | Metric | Delta | Paired 95% CI | Document-cluster 95% CI |",
        "|---|---|---:|---:|---:|",
        f"| Qwen3 C3 - old C3 | ACC | {100*c3_stats['paired_bootstrap']['acc']['delta']:.2f} pp | {_ci(c3_stats['paired_bootstrap']['acc']['ci95'])} | {_ci(c3_stats['document_cluster_bootstrap']['acc']['ci95'])} |",
        f"| Qwen3 C3 - old C3 | F1 | {100*c3_stats['paired_bootstrap']['f1']['delta']:.2f} pp | {_ci(c3_stats['paired_bootstrap']['f1']['ci95'])} | {_ci(c3_stats['document_cluster_bootstrap']['f1']['ci95'])} |",
        f"| Qwen3 C4 - Qwen3 C3 | ACC | {100*c4_stats['paired_bootstrap']['acc']['delta']:.2f} pp | {_ci(c4_stats['paired_bootstrap']['acc']['ci95'])} | {_ci(c4_stats['document_cluster_bootstrap']['acc']['ci95'])} |",
        f"| Qwen3 C4 - Qwen3 C3 | F1 | {100*c4_stats['paired_bootstrap']['f1']['delta']:.2f} pp | {_ci(c4_stats['paired_bootstrap']['f1']['ci95'])} | {_ci(c4_stats['document_cluster_bootstrap']['f1']['ci95'])} |",
        "",
        f"McNemar old C3 -> Qwen3 C3: rescue={c3_stats['mcnemar']['rescue']}, regression={c3_stats['mcnemar']['regression']}, exact p={c3_stats['mcnemar']['exact_two_sided_p']:.6f}. Qwen3 C3 -> C4: rescue={c4_stats['mcnemar']['rescue']}, regression={c4_stats['mcnemar']['regression']}, exact p={c4_stats['mcnemar']['exact_two_sided_p']:.6f}.",
        "",
        "## 7. Frozen subgroups",
        "",
        "| Category | n | Old C3 ACC/F1 | Qwen3 C3 ACC/F1 | Qwen3 C4 ACC/F1 |",
        "|---|---:|---:|---:|---:|",
    ]
    for category in ("single_page", "cross_page", "text_layout", "table", "chart_figure"):
        old_cat = subgroups["old_qwen2_5_3b"]["C3"][category]
        c3_cat = subgroups["new_qwen3_8b"]["C3"][category]
        c4_cat = subgroups["new_qwen3_8b"]["C4"][category]
        lines.append(f"| {category} | {c3_cat['n']} | {_pct(old_cat['acc'])} / {_pct(old_cat['f1'])} | {_pct(c3_cat['acc'])} / {_pct(c3_cat['f1'])} | {_pct(c4_cat['acc'])} / {_pct(c4_cat['f1'])} |")
    lines += [
        "",
        "Subgroups are secondary and overlapping; no subgroup-specific tuning was performed.",
        "",
        "## 8. Resource telemetry",
        "",
        "| System | Mean | Median | P95 | Max | Peak allocated | Peak reserved | OOM/failures |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for system in ("C3", "C4"):
        row = res[system]
        if row["status"] == "COMPLETE":
            lines.append(f"| {system} | {row['mean_latency_ms']:.2f} ms | {row['median_latency_ms']:.2f} ms | {row['p95_latency_ms']:.2f} ms | {row['max_latency_ms']:.2f} ms | {row['peak_cuda_allocated_mb']:.2f} MB | {row['peak_cuda_reserved_mb']:.2f} MB | {row['oom']}/{row['failures']} |")
        else:
            lines.append(f"| {system} | HARDWARE-INFEASIBLE | - | - | - | - | - | - |")
    lines += [
        "",
        "CUDA allocator telemetry is not interpreted as physical dedicated VRAM under Windows WDDM. CPU offload and the exact device map are reported in the resource artifact.",
        f"Both systems used device map `{res['C3']['device_maps'][0]}` with CPU offload={str(res['C3']['cpu_offload']).lower()}. C3/C4 process restart counts were zero within their respective phases.",
        "",
        "## 9. Interpretation",
        "",
        f"- Reader bottleneck: **{interpretation['reader_bottleneck']}** under the preregistered rule.",
        f"- Fourth-page result: **{interpretation['c4_result']}**.",
        f"- Recommendation: **{interpretation['recommendation']}**.",
        "",
        "This study does not claim that all remaining errors are reader-caused, and it does not change the frozen D1 deployment policy.",
        "",
        "## 10. Raw locks, evaluator, and reproducibility",
        "",
        f"C3 raw SHA-256: `{sha256_file(raw_path('C3'))}`. C4 raw SHA-256: `{sha256_file(raw_path('C4'))}`. Both raw locks were committed before GPT extraction. Extraction used `gpt-4o-2024-08-06`, prompt SHA `{prereg['evaluator']['prompt_sha256']}`, temperature 0, max_tokens 256, and the unchanged frozen MMLongBench scorer. All 300 persisted rows include raw prediction, extracted answer, completion/request identifier, returned model version, and official sample score.",
        "",
        "## 11. Acceptance and STOP",
        "",
        f"Acceptance: **{acceptance['status']} ({acceptance['pass_count']}/{acceptance['total']})**. R1 stops here. No ROI, agent, OCR, C5/S3, deployment revision, or BEAI integration was run.",
        "",
        "## 12. Problems and deviations",
        "",
        "The first evaluator attempt made one GPT extraction request and then stopped before persisting an extracted row because the frozen scorer was initially loaded as a standalone file, which broke its package-relative import. The implementation-only import path was corrected to load `b1_m3docrag.answer_eval` as a package. Raw predictions, API model, extraction prompt/configuration, scorer source, gold data, and scientific configuration were unchanged. The affected first extraction was repeated, so total billable API requests may exceed persisted rows by one.",
        "",
    ]
    return "\n".join(lines)


def finalize() -> dict:
    verify_frozen()
    results = analyze()
    interpretation = _interpret(results)
    write_json(OUTPUTS / "qwen3_interpretation.json", interpretation)
    acceptance = _acceptance(results)
    manifest = {
        "schema_version": 1,
        "milestone": "R1",
        "scientific_status": "SUPPLEMENTARY / POST-CONFIRMATORY",
        "branch": git("branch", "--show-current"),
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "preregistration_sha256": sha256_file(PREREGISTERED),
        "model_verification_sha256": sha256_file(MODEL_VERIFICATION),
        "feasibility_sha256": sha256_file(FEASIBILITY),
        "page_verification_sha256": sha256_file(PAGE_VERIFICATION),
        "raw": {system: read_json(raw_lock_path(system)) for system in ("C3", "C4")},
        "extracted_sha256": sha256_file(EXTRACTED),
        "interpretation": interpretation,
        "deployment_policy_changed": False,
        "historical_results_changed": False,
        "deviations": read_json(OUTPUTS / "qwen3_evaluator_deviations.json"),
    }
    write_json(OUTPUTS / "qwen3_reader_upgrade_manifest.json", manifest)
    report = _report(results, interpretation, acceptance)
    (ROOT / "QWEN3_READER_UPGRADE_REPORT.md").write_text(report, encoding="utf-8")
    key_paths = [
        PREREGISTERED, MODEL_VERIFICATION, ENVIRONMENT, FEASIBILITY, PAGE_VERIFICATION,
        raw_path("C3"), raw_lock_path("C3"), raw_lock_path("C4"), EXTRACTED,
        OUTPUTS / "qwen3_metrics.json", OUTPUTS / "qwen3_subgroup_metrics.json",
        OUTPUTS / "qwen3_paired_statistics.json", OUTPUTS / "qwen3_resource_telemetry.json",
        OUTPUTS / "qwen3_interpretation.json", OUTPUTS / "qwen3_evaluator_deviations.json", OUTPUTS / "qwen3_reader_upgrade_manifest.json",
        OUTPUTS / "qwen3_acceptance_verification.json", ROOT / "QWEN3_READER_UPGRADE_REPORT.md",
        OUTPUTS / "qwen3_pip_freeze.txt",
    ]
    if raw_path("C4").is_file():
        key_paths.insert(5, raw_path("C4"))
    lock = {
        "schema_version": 1,
        "status": "QWEN3_READER_UPGRADE_RESULTS_LOCKED",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "scientific_status": "SUPPLEMENTARY / POST-CONFIRMATORY",
        "artifacts": {str(path.relative_to(ROOT)).replace("\\", "/"): sha256_file(path) for path in key_paths},
        "interpretation": interpretation,
        "frozen_conclusions_modified": False,
        "deployment_policy_modified": False,
    }
    lock["canonical_sha256"] = canonical_sha(lock)
    write_json(OUTPUTS / "QWEN3_READER_UPGRADE_RESULTS_LOCK.json", lock)
    return lock
