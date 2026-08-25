from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from b2_rrf.config import (
    B0_ROOT, B1_ROOT, BGE_FULL_RANKINGS, COLPALI_FULL_RANKINGS,
    CORRECTION_REGISTRY, OUTPUTS_ROOT, PROJECT_ROOT, WORKSPACE_ROOT,
)
from b2_rrf.io_utils import read_jsonl, sha256_file
from b2_rrf.rrf import fuse_population


def run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(args, cwd=WORKSPACE_ROOT, text=True, encoding="utf-8", capture_output=True)


def main() -> None:
    checks: list[dict] = []

    def check(name: str, condition: bool, detail: str = "") -> None:
        checks.append({"name": name, "status": "PASS" if condition else "FAIL", "detail": detail})

    manifest_path = OUTPUTS_ROOT / "b2_experiment_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    metrics = json.loads((OUTPUTS_ROOT / "b2_rrf_metrics.json").read_text(encoding="utf-8"))
    comparison = json.loads((OUTPUTS_ROOT / "b2_vs_b0_b1_retrieval.json").read_text(encoding="utf-8"))
    bge, colpali = read_jsonl(BGE_FULL_RANKINGS), read_jsonl(COLPALI_FULL_RANKINGS)
    fused = read_jsonl(OUTPUTS_ROOT / "b2_rrf_retrieval.jsonl")
    registry = json.loads(CORRECTION_REGISTRY.read_text(encoding="utf-8"))
    eligible = [sid for sid, value in registry["samples"].items() if value.get("include_in_retrieval_metrics") and value.get("resolved_pages")]

    b0_tag = run("git", "rev-list", "-n", "1", "b0-bge-m3-smoke-v1").stdout.strip()
    b1_tag = run("git", "rev-list", "-n", "1", "b1-m3docrag-smoke-v1").stdout.strip()
    check("B0 frozen", b0_tag.startswith("c282026"), b0_tag)
    check("B1 frozen", b1_tag.startswith("7878642"), b1_tag)
    check("no B0 artifact modified", run("git", "diff", "--quiet", "c282026", "--", str(B0_ROOT.relative_to(WORKSPACE_ROOT))).returncode == 0)
    check("no B1 artifact modified", run("git", "diff", "--quiet", "7878642", "--", str(B1_ROOT.relative_to(WORKSPACE_ROOT))).returncode == 0)

    ids = [row["sample_id"] for row in fused]
    check("same 37 audited answerable QA", len(ids) == 37 and ids == eligible)
    check("same correction registry", sha256_file(CORRECTION_REGISTRY) == manifest["population"]["correction_registry_sha256"])
    check("page-level rankings aligned", ids == [r["sample_id"] for r in bge] == [r["sample_id"] for r in colpali])
    valid = all(
        b["doc_id"] == c["doc_id"] == f["doc_id"]
        and len(b["ranking"]) == len(c["ranking"]) == b["page_count"] == c["page_count"]
        and {x["page_idx"] for x in b["ranking"]} == set(range(b["page_count"]))
        and {x["page_idx"] for x in c["ranking"]} == set(range(c["page_count"]))
        for b, c, f in zip(bge, colpali, fused)
    )
    check("canonical doc_id/page_idx used", valid)
    check("no raw-score fusion", manifest["rrf"]["raw_scores_used"] is False)
    check("exact RRF formula used", manifest["rrf"]["formula"] == "1.0/(60+rank_bge) + 1.0/(60+rank_colpali)")
    check("RRF K=60", manifest["rrf"]["k_rrf"] == 60)
    check("equal 1:1 weights", manifest["rrf"]["weight_bge"] == manifest["rrf"]["weight_colpali"] == 1.0)
    regenerated, _ = fuse_population(bge, colpali)
    deterministic = all(
        a["retrieved_pages"] == b["retrieved_pages"]
        and a["fused_top5"] == b["fused_top5"]
        for a, b in zip(regenerated, fused)
    )
    check("deterministic fusion", deterministic)
    check("top-5 fused ranking generated", all(len(row["fused_top5"]) == 5 for row in fused))

    required_metrics = [f"{name}@{k}" for name in ("hit", "recall", "all_evidence_recall") for k in (1, 3, 5)] + ["mrr"]
    for metric in required_metrics:
        check(metric, metric in metrics["overall"])
    check("category breakdown", set(metrics["categories"]) == {"single_page", "cross_page", "text_layout", "table", "chart_figure"})
    check("B0 vs B1 vs B2 comparison", comparison.get("status") == "controlled_same_37_same_registry_same_metrics")
    check("complementarity capture analysis", (OUTPUTS_ROOT / "b2_complementarity_capture.json").is_file())
    rescue = json.loads((OUTPUTS_ROOT / "b2_rescue_regression.json").read_text(encoding="utf-8"))
    check("rescue/regression analysis", "hit_at_3" in rescue and "details" in rescue)
    check("all-evidence rescue/regression", "all_evidence_at_3" in rescue)
    union = json.loads((OUTPUTS_ROOT / "b2_union_diagnostic.json").read_text(encoding="utf-8"))
    check("union upper-bound diagnostic", union.get("status") == "diagnostic_union_upper_bound_not_a_retriever")
    check("manifest written", manifest_path.is_file())

    tests = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"], cwd=PROJECT_ROOT, text=True, capture_output=True)
    pip_check = subprocess.run([sys.executable, "-m", "pip", "check"], cwd=PROJECT_ROOT, text=True, capture_output=True)
    check("tests pass", tests.returncode == 0, tests.stderr.strip().splitlines()[-1] if tests.stderr.strip() else tests.stdout.strip())
    check("pip check passes", pip_check.returncode == 0, pip_check.stdout.strip())
    required_files = [
        "b2_rrf_retrieval.jsonl", "b2_rrf_metrics.json", "b2_vs_b0_b1_retrieval.json",
        "b2_complementarity_capture.json", "b2_rescue_regression.json",
        "b2_union_diagnostic.json", "b2_experiment_manifest.json",
    ]
    check("required machine-readable outputs", all((OUTPUTS_ROOT / name).is_file() for name in required_files))
    check("RRF fusion used no GPU", manifest["fusion_telemetry"]["gpu_used"] is False)
    result = {
        "milestone": "B2.1 fixed page-level RRF",
        "overall_status": "PASS" if all(item["status"] == "PASS" for item in checks) else "FAIL",
        "passed": sum(item["status"] == "PASS" for item in checks),
        "total": len(checks),
        "checks": checks,
    }
    output = OUTPUTS_ROOT / "b2_acceptance_verification.json"
    output.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(result, indent=2, ensure_ascii=False))
    if result["overall_status"] != "PASS":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
