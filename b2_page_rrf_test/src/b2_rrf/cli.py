from __future__ import annotations

import argparse
import json
import platform
import subprocess
from pathlib import Path

from .analysis import run_analysis
from .config import (
    B0_COMPARISON, B0_COMPLEMENTARITY, B0_METRICS, B0_RETRIEVAL, B0_ROOT,
    B1_METRICS, B1_RETRIEVAL, B1_ROOT, BGE_FULL_RANKINGS, COLPALI_FULL_RANKINGS,
    CORRECTION_REGISTRY, OUTPUTS_ROOT, PROJECT_ROOT, RRF_K, TIE_BREAK, WEIGHT_BGE,
    WEIGHT_COLPALI, WORKSPACE_ROOT,
)
from .io_utils import read_jsonl, sha256_file, write_json, write_jsonl
from .metrics import metrics_with_categories
from .rrf import fuse_population


def git_value(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=WORKSPACE_ROOT, text=True, encoding="utf-8").strip()


def cmd_fuse(args):
    load_started = __import__("time").perf_counter()
    bge_rows, colpali_rows = read_jsonl(Path(args.bge_rankings)), read_jsonl(Path(args.colpali_rankings))
    loading_ms = (__import__("time").perf_counter() - load_started) * 1000
    rows, telemetry = fuse_population(bge_rows, colpali_rows)
    telemetry["ranking_loading_ms"] = loading_ms
    write_jsonl(Path(args.output), rows)
    write_json(Path(args.telemetry_output), telemetry)
    print(json.dumps({"samples": len(rows), "telemetry": telemetry}, indent=2))


def cmd_evaluate(args):
    rows = read_jsonl(Path(args.input))
    metrics = metrics_with_categories(rows)
    telemetry = json.loads(Path(args.telemetry).read_text(encoding="utf-8"))
    metrics["fusion_latency"] = telemetry
    write_json(Path(args.output), metrics)
    print(json.dumps(metrics, indent=2))


def cmd_analyze(args):
    result = run_analysis(
        Path(args.bge_rankings), Path(args.colpali_rankings), Path(args.b2_input),
        Path(args.b0_metrics), Path(args.b1_metrics), Path(args.b0_comparison),
        Path(args.b0_complementarity), Path(args.comparison_output), Path(args.capture_output),
        Path(args.rescue_output), Path(args.union_output),
    )
    print(json.dumps({"overall": result["comparison"]["overall"], "capture": result["capture"], "rescue_regression": result["rescue_regression"], "union": result["union"], "decision": result["comparison"]["decision"]}, indent=2))


def cmd_manifest(args):
    bge_rows, colpali_rows = read_jsonl(Path(args.bge_rankings)), read_jsonl(Path(args.colpali_rankings))
    b2_rows = read_jsonl(Path(args.b2_input))
    registry = json.loads(CORRECTION_REGISTRY.read_text(encoding="utf-8"))
    eligible_ids = [sid for sid, audit in registry["samples"].items() if audit.get("include_in_retrieval_metrics") and audit.get("resolved_pages")]
    payload = {
        "milestone": "B2.1 fixed equal-weight page-level RRF",
        "b2_implementation_commit": git_value("rev-parse", "HEAD"),
        "branch": git_value("branch", "--show-current"),
        "frozen_references": {
            "b0": {"commit": "c282026", "tag": "b0-bge-m3-smoke-v1"},
            "b1": {"commit": "7878642", "tag": "b1-m3docrag-smoke-v1"},
        },
        "population": {"samples": len(eligible_ids), "sample_ids": eligible_ids, "correction_registry_sha256": sha256_file(CORRECTION_REGISTRY)},
        "rrf": {
            "formula": "1.0/(60+rank_bge) + 1.0/(60+rank_colpali)",
            "k_rrf": RRF_K,
            "weight_bge": WEIGHT_BGE,
            "weight_colpali": WEIGHT_COLPALI,
            "rank_convention": "1_based",
            "missing_rank_behavior": "zero contribution",
            "tie_breaking": TIE_BREAK,
            "raw_scores_used": False,
        },
        "ranking_regeneration": {
            "method": "query encoding and exact scoring from frozen embeddings; no PDF render or document/page embedding recomputation",
            "bge_depths": [row["page_count"] for row in bge_rows],
            "colpali_depths": [row["page_count"] for row in colpali_rows],
            "top5_matches_frozen_b0": all(row.get("top5_matches_frozen") for row in bge_rows),
            "top5_matches_frozen_b1": all(row.get("top5_matches_frozen") for row in colpali_rows),
        },
        "artifact_hashes": {
            "b0_retrieval": sha256_file(B0_RETRIEVAL), "b0_metrics": sha256_file(B0_METRICS), "b0_complementarity": sha256_file(B0_COMPLEMENTARITY),
            "b1_retrieval": sha256_file(B1_RETRIEVAL), "b1_metrics": sha256_file(B1_METRICS),
            "bge_full_rankings": sha256_file(Path(args.bge_rankings)), "colpali_full_rankings": sha256_file(Path(args.colpali_rankings)),
            "b2_retrieval": sha256_file(Path(args.b2_input)), "b2_metrics": sha256_file(Path(args.b2_metrics)),
            "three_way": sha256_file(Path(args.comparison)), "capture": sha256_file(Path(args.capture)), "rescue": sha256_file(Path(args.rescue)), "union": sha256_file(Path(args.union)),
        },
        "metric_implementation": {
            "path": "src/b2_rrf/metrics.py",
            "definition": "identical Hit/Recall/AllEvidenceRecall equations and frozen B0/B1 top-5-cutoff MRR protocol",
            "mrr_cutoff": 5,
        },
        "software": {"python": platform.python_version(), "platform": platform.platform(), "new_runtime_dependencies": []},
        "fusion_telemetry": json.loads(Path(args.fusion_telemetry).read_text(encoding="utf-8")),
        "ranking_regeneration_telemetry": {
            "bge": json.loads(Path(args.bge_telemetry).read_text(encoding="utf-8")),
            "colpali": json.loads(Path(args.colpali_telemetry).read_text(encoding="utf-8")),
        },
    }
    if [row["sample_id"] for row in b2_rows] != eligible_ids:
        raise ValueError("Manifest population differs from correction registry")
    write_json(Path(args.output), payload)
    print(json.dumps(payload, indent=2))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="B2.1 page-level RRF")
    sub = parser.add_subparsers(dest="command", required=True)
    fuse = sub.add_parser("fuse"); fuse.add_argument("--bge-rankings", default=str(BGE_FULL_RANKINGS)); fuse.add_argument("--colpali-rankings", default=str(COLPALI_FULL_RANKINGS)); fuse.add_argument("--output", default=str(OUTPUTS_ROOT / "b2_rrf_retrieval.jsonl")); fuse.add_argument("--telemetry-output", default=str(OUTPUTS_ROOT / "b2_fusion_telemetry.json")); fuse.set_defaults(func=cmd_fuse)
    evaluate = sub.add_parser("evaluate"); evaluate.add_argument("--input", default=str(OUTPUTS_ROOT / "b2_rrf_retrieval.jsonl")); evaluate.add_argument("--telemetry", default=str(OUTPUTS_ROOT / "b2_fusion_telemetry.json")); evaluate.add_argument("--output", default=str(OUTPUTS_ROOT / "b2_rrf_metrics.json")); evaluate.set_defaults(func=cmd_evaluate)
    analyze = sub.add_parser("analyze"); analyze.add_argument("--bge-rankings", default=str(BGE_FULL_RANKINGS)); analyze.add_argument("--colpali-rankings", default=str(COLPALI_FULL_RANKINGS)); analyze.add_argument("--b2-input", default=str(OUTPUTS_ROOT / "b2_rrf_retrieval.jsonl")); analyze.add_argument("--b0-metrics", default=str(B0_METRICS)); analyze.add_argument("--b1-metrics", default=str(B1_METRICS)); analyze.add_argument("--b0-comparison", default=str(B0_COMPARISON)); analyze.add_argument("--b0-complementarity", default=str(B0_COMPLEMENTARITY)); analyze.add_argument("--comparison-output", default=str(OUTPUTS_ROOT / "b2_vs_b0_b1_retrieval.json")); analyze.add_argument("--capture-output", default=str(OUTPUTS_ROOT / "b2_complementarity_capture.json")); analyze.add_argument("--rescue-output", default=str(OUTPUTS_ROOT / "b2_rescue_regression.json")); analyze.add_argument("--union-output", default=str(OUTPUTS_ROOT / "b2_union_diagnostic.json")); analyze.set_defaults(func=cmd_analyze)
    manifest = sub.add_parser("manifest"); manifest.add_argument("--bge-rankings", default=str(BGE_FULL_RANKINGS)); manifest.add_argument("--colpali-rankings", default=str(COLPALI_FULL_RANKINGS)); manifest.add_argument("--b2-input", default=str(OUTPUTS_ROOT / "b2_rrf_retrieval.jsonl")); manifest.add_argument("--b2-metrics", default=str(OUTPUTS_ROOT / "b2_rrf_metrics.json")); manifest.add_argument("--comparison", default=str(OUTPUTS_ROOT / "b2_vs_b0_b1_retrieval.json")); manifest.add_argument("--capture", default=str(OUTPUTS_ROOT / "b2_complementarity_capture.json")); manifest.add_argument("--rescue", default=str(OUTPUTS_ROOT / "b2_rescue_regression.json")); manifest.add_argument("--union", default=str(OUTPUTS_ROOT / "b2_union_diagnostic.json")); manifest.add_argument("--fusion-telemetry", default=str(OUTPUTS_ROOT / "b2_fusion_telemetry.json")); manifest.add_argument("--bge-telemetry", default=str(OUTPUTS_ROOT / "b2_bge_ranking_telemetry.json")); manifest.add_argument("--colpali-telemetry", default=str(OUTPUTS_ROOT / "b2_colpali_ranking_telemetry.json")); manifest.add_argument("--output", default=str(OUTPUTS_ROOT / "b2_experiment_manifest.json")); manifest.set_defaults(func=cmd_manifest)
    return parser


def main() -> None:
    args = build_parser().parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
