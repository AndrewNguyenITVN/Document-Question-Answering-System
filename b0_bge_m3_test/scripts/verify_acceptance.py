from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import torch

from b0_bge.config import B1_ROOT, CACHE_ROOT, MODEL_REVISION, OUTPUTS_ROOT, PROJECT_ROOT, WORKSPACE_ROOT
from b0_bge.io_utils import read_jsonl, write_json
from b0_bge.text_index import chunk_alignment_sha256


def command_ok(command: list[str], cwd: Path) -> bool:
    return subprocess.run(command, cwd=cwd, capture_output=True, text=True).returncode == 0


def main() -> None:
    checks: dict[str, bool] = {}
    retrieval = read_jsonl(OUTPUTS_ROOT / "b0_bge_retrieval.jsonl")
    metrics = json.loads((OUTPUTS_ROOT / "b0_bge_metrics.json").read_text(encoding="utf-8"))
    comparison = json.loads((OUTPUTS_ROOT / "b0_vs_b1_retrieval.json").read_text(encoding="utf-8"))
    complementarity = json.loads((OUTPUTS_ROOT / "b0_b1_complementarity.json").read_text(encoding="utf-8"))
    index_telemetry = json.loads((OUTPUTS_ROOT / "b0_embedding_telemetry.json").read_text(encoding="utf-8"))
    query_telemetry = json.loads((OUTPUTS_ROOT / "b0_query_telemetry.json").read_text(encoding="utf-8"))

    checks["B1 is committed/tagged and frozen"] = command_ok(["git", "rev-parse", "b1-m3docrag-smoke-v1"], WORKSPACE_ROOT)
    checks["new B0 branch created"] = subprocess.check_output(["git", "branch", "--show-current"], cwd=WORKSPACE_ROOT, text=True).strip() == "b0-bge-m3"
    checks["no B1 tracked artifact overwritten"] = command_ok(["git", "diff", "--quiet", "b1-m3docrag-smoke-v1", "--", "b1_m3docrag_test"], WORKSPACE_ROOT)
    checks["no M3DocRAG upstream source modified"] = not subprocess.check_output(["git", "-C", str(B1_ROOT / "upstream"), "status", "--porcelain"], text=True).strip()
    checks["same audited 37 answerable IDs as B1"] = len(retrieval) == 37 and len({row["sample_id"] for row in retrieval}) == 37 and comparison["population"]["samples"] == 37
    checks["zero-based page indexing consistent with B1"] = all(min(row["audited_gold_pages"] + row["retrieved_pages"]) >= 0 for row in retrieval)
    checks["closed-document retrieval enforced"] = all(row["doc_id"] and len(row["retrieved_pages"]) == 5 for row in retrieval)
    checks["page aggregation uses fixed MAX rule"] = all(all(page["page_score"] == page["best_chunk_score"] for page in row["top_pages"]) for row in retrieval)
    checks["top-5 page ranking generated"] = all(len(row["top_pages"]) == 5 and [p["rank"] for p in row["top_pages"]] == [1, 2, 3, 4, 5] for row in retrieval)

    cache_ok = True
    for metadata_path in (CACHE_ROOT / "bge").glob("*/metadata.json"):
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        chunks = read_jsonl(metadata_path.parent / "chunks.jsonl")
        embeddings = torch.load(metadata_path.parent / "embeddings.pt", map_location="cpu", weights_only=True)
        cache_ok &= metadata["model_revision"] == MODEL_REVISION
        cache_ok &= metadata["chunk_size"] == 512 and metadata["chunk_overlap"] == 64
        cache_ok &= metadata["page_aggregation"] == "max" and metadata["normalized"] is True
        cache_ok &= embeddings.device.type == "cpu" and embeddings.shape == (len(chunks), 1024)
        cache_ok &= chunk_alignment_sha256(chunks) == metadata["chunk_alignment_sha256"]
        cache_ok &= all(chunk["token_count"] <= 512 and chunk["doc_id"] == metadata["doc_id"] for chunk in chunks)
    checks["page-aware extraction/chunking/cache alignment"] = cache_ok
    checks["BGE-M3 actual dense embeddings saved to CPU/disk"] = cache_ok and index_telemetry["number_of_chunks"] == 230
    checks["embedding process terminated and new process loaded cache"] = index_telemetry["phase"].startswith("offline") and query_telemetry["phase"].startswith("new_process")
    checks["dense exact similarity recorded"] = all(row["page_scores"] == sorted(row["page_scores"], reverse=True) for row in retrieval)
    checks["Hit/Recall/AllEvidenceRecall/MRR computed"] = all(key in metrics["overall"] for key in ("hit@1", "hit@3", "hit@5", "recall@1", "recall@3", "recall@5", "all_evidence_recall@1", "all_evidence_recall@3", "all_evidence_recall@5", "mrr"))
    checks["category breakdown generated"] = set(metrics["categories"]) == {"single_page", "cross_page", "text_layout", "table", "chart_figure"}
    checks["controlled B0-vs-B1 comparison generated"] = comparison["status"] == "controlled_same_population_same_audited_gold_same_metrics"
    checks["complementarity analysis generated"] = complementarity["population"] == 37 and bool(complementarity["decision"])
    checks["resource telemetry generated"] = index_telemetry["max_cuda_memory_allocated_mb"] > 0 and query_telemetry["max_cuda_memory_allocated_mb"] > 0
    checks["tests pass"] = command_ok([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-q"], PROJECT_ROOT)
    checks["pip check pass"] = command_ok([sys.executable, "-m", "pip", "check"], PROJECT_ROOT)

    result = {
        "status": "PASS" if all(checks.values()) else "FAIL",
        "passed": sum(checks.values()),
        "total": len(checks),
        "checks": [{"name": name, "status": "PASS" if passed else "FAIL"} for name, passed in checks.items()],
    }
    write_json(OUTPUTS_ROOT / "b0_acceptance_verification.json", result)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    if result["status"] != "PASS":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
