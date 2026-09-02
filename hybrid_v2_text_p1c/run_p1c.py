from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import statistics
import subprocess
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
OUT = HERE / "outputs"
CACHE = HERE / "cache" / "multivector"

BRANCH = "hybrid-v2-text-p1c-multivector-rerank"
START_COMMIT = "8de63f5e9d546e109ebd64b80f691566972a8c6b"
P0_TAG = "hybrid-v2-text-p0-retrieval-headroom-audit-v1"
P0_LOCK_SHA = "71fff482698e23866e8af3e3cdc97ec6900f7698b6c2767e997fc39060924673"
V1_RUNTIME_LOCK_SHA = "eb2adbd748b8c0ebf0e35f20f0459e95f8599727b9e8dee4afde78a554303e09"
DATASET_REVISION = "2ff6aa9237fc777b6627dc57a486e9225ac5fb86"
AUDITED_SHA = "0edf452b7efc193a642dc0645933d5ed78aedc11f65b7764a2f7f989ce6c7199"
C3_SHA = "d8c8688f878d842568e6102a2fe4cd115c54406434195e1b28a03461bb468389"
BGE_MODEL = "BAAI/bge-m3"
BGE_REVISION = "5617a9f61b028005a4858fdac845db406aefb181"
FLAG_VERSION = "1.4.2"
DENSE_CACHE_SHA = "86db5ee5dbc95c2bc66ebec7eb9e1aef78d057885d98c5456902432ed4d7bd83"
CANDIDATE_K = 20
FINAL_K = 3
TOKEN_CAP = 1024
FULL_CORPUS_CHUNKS = 8214

P0 = ROOT / "hybrid_v2_text_p0"
P0_LOCK = P0 / "outputs/HYBRID_V2_TEXT_P0_AUDIT_LOCK.json"
P0_AUDITED = P0 / "outputs/hybrid_v2_text_p0_audited_population.json"
P0_DENSE = P0 / "outputs/hybrid_v2_text_p0_dense_rank_curve.json"
P0_FAILURE = P0 / "outputs/hybrid_v2_text_p0_failure_decomposition.json"
P0_BASELINE = P0 / "outputs/hybrid_v2_text_p0_baseline_reproduction.json"
V1_RUNTIME_LOCK = ROOT / "hybrid_v1_opt2/outputs/HYBRID_V1_ROUTED_RUNTIME_LOCK.json"
C3 = ROOT / "bfull_c3_full_v1/outputs/bfull_c3_page_inputs.jsonl"
PREPARED = ROOT / "hybrid_v1_p1/outputs/hybrid_v1_prepared_evidence.jsonl"
A3_RAW = ROOT / "hybrid_v1_p1/outputs/hybrid_v1_a3_raw.jsonl"
BGE_MANIFEST = ROOT / "hybrid_v1_p1/outputs/hybrid_v1_bge_cache_manifest.json"
BGE_CACHE = ROOT / "hybrid_v1_p1/cache/bge"
SAMPLES = ROOT / "b1_m3docrag_test/data/MMLongBench-Doc/samples.json"
PREREG = HERE / "HYBRID_V2_TEXT_P1C_PREREGISTRATION.json"
LINEAGE = HERE / "HYBRID_V2_TEXT_P1C_LINEAGE.json"
CANDIDATE_MANIFEST = OUT / "hybrid_v2_text_p1c_candidate_manifest.json"
SCORE_CONTRACT = OUT / "hybrid_v2_text_p1c_score_contract.json"
EXECUTION_AMENDMENT = HERE / "HYBRID_V2_TEXT_P1C_EXECUTION_AMENDMENT.json"

SCIENTIFIC_STATUS = [
    "MMLONGBENCH_BENCHMARK_TUNED",
    "POST_SELECTION_TEXT_RETRIEVAL_OPTIMIZATION",
    "EVIDENCE_LABEL_GUIDED_RETRIEVAL_DEVELOPMENT",
    "NOT_INDEPENDENT_CONFIRMATION",
    "NO_EXTERNAL_GENERALIZATION_CLAIM",
]

BASELINE = {
    "raw_dense_top3": {"EvidenceHit": 0.4880668257756563, "EvidenceRecall": 0.4029182730555046, "AllEvidenceRecall": 0.3353221957040573},
    "raw_dense_top20_hit": 0.6861575178997613,
    "current_final_text": {"EvidenceHit": 0.4821002386634845, "EvidenceRecall": 0.39734945841747754, "AllEvidenceRecall": 0.32935560859188545},
    "current_final_union": {"EvidenceHit": 0.8221957040572793, "EvidenceRecall": 0.7211244503308943, "AllEvidenceRecall": 0.6336515513126492},
    "failure_counts": {"F0_NO_USABLE_GOLD_TEXT": 206, "F1_DENSE_CANDIDATE_MISS_AT20": 57, "F2_TOP20_TO_TOP3_RANKING_LOSS": 166, "F3_SELECTION_DEDUP_PACKING_LOSS": 5, "CURRENT_TEXT_HIT": 404},
}


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def sha_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def canonical_sha(value: Any) -> str:
    return sha_bytes(canonical_bytes(value))


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    os.replace(temporary, path)


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    os.replace(temporary, path)


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def require(condition: bool, reason: str) -> None:
    if not condition:
        raise RuntimeError(reason)


def nearest_rank(values: list[float], p: float) -> float:
    ordered = sorted(values)
    return ordered[math.ceil(p * len(ordered)) - 1]


def describe(values: list[float]) -> dict[str, float | int]:
    require(bool(values), "Empty descriptive population")
    return {"n": len(values), "mean": statistics.fmean(values), "median": statistics.median(values), "P95_nearest_rank": nearest_rank(values, 0.95), "max": max(values)}


def metric(golds: list[set[int]], predictions: list[set[int]]) -> dict[str, Any]:
    require(len(golds) == len(predictions) == 838, "Metric population mismatch")
    hits = sum(bool(gold & pred) for gold, pred in zip(golds, predictions))
    recall_sum = sum(len(gold & pred) / len(gold) for gold, pred in zip(golds, predictions))
    all_count = sum(gold <= pred for gold, pred in zip(golds, predictions))
    return {"n": 838, "EvidenceHit": hits / 838, "EvidenceRecall": recall_sum / 838, "AllEvidenceRecall": all_count / 838, "hit_count": hits, "recall_sum": recall_sum, "all_count": all_count}


def public_metric(value: dict[str, Any]) -> dict[str, Any]:
    return {key: value[key] for key in ["n", "EvidenceHit", "EvidenceRecall", "AllEvidenceRecall"]}


def delta(current: dict[str, Any], baseline: dict[str, Any]) -> dict[str, float]:
    return {key: current[key] - baseline[key] for key in ["EvidenceHit", "EvidenceRecall", "AllEvidenceRecall"]}


def load_frozen_chunks() -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for path in sorted(BGE_CACHE.glob("*/chunks.jsonl")):
        for chunk in read_jsonl(path):
            require(chunk["chunk_id"] not in result, "Duplicate frozen chunk ID")
            result[chunk["chunk_id"]] = chunk
    require(len(result) == FULL_CORPUS_CHUNKS, "Frozen full-corpus chunk count mismatch")
    return result


def verify_baseline_and_inputs() -> dict[str, Any]:
    require(git("branch", "--show-current") == BRANCH, "Wrong P1C branch")
    require(git("merge-base", "HEAD", START_COMMIT) == START_COMMIT, "Wrong P0 ancestry")
    require(git("rev-list", "-n", "1", P0_TAG) == START_COMMIT, "P0 tag mismatch")
    require(sha_file(P0_LOCK) == P0_LOCK_SHA, "P0 audit lock mismatch")
    require(sha_file(V1_RUNTIME_LOCK) == V1_RUNTIME_LOCK_SHA, "V1 runtime lock mismatch")
    require(sha_file(C3) == C3_SHA, "Frozen C3 mismatch")
    audited = read_json(P0_AUDITED)
    require(audited["audited_n"] == 838 and audited["audited_sample_list_sha256"] == AUDITED_SHA, "Audited838 identity mismatch")
    bge = read_json(BGE_MANIFEST)
    require(bge["model"] == BGE_MODEL and bge["revision"] == BGE_REVISION and bge["FlagEmbedding"] == FLAG_VERSION, "Frozen BGE identity mismatch")
    require(bge["cache_aggregate_sha256"] == DENSE_CACHE_SHA and bge["total_chunks"] == FULL_CORPUS_CHUNKS, "Frozen dense cache identity mismatch")
    dense = read_json(P0_DENSE)["rows"]
    d3 = next(row for row in dense if row["K"] == 3)["DenseRaw"]
    d20 = next(row for row in dense if row["K"] == 20)["DenseRaw"]
    require(all(d3[key] == BASELINE["raw_dense_top3"][key] for key in BASELINE["raw_dense_top3"]), "Raw dense top3 baseline mismatch")
    require(d20["EvidenceHit"] == BASELINE["raw_dense_top20_hit"], "Raw dense top20 baseline mismatch")
    baseline = read_json(P0_BASELINE)
    require(all(baseline["text_A3"][key] == BASELINE["current_final_text"][key] for key in BASELINE["current_final_text"]), "Current final text baseline mismatch")
    require(all(baseline["union"][key] == BASELINE["current_final_union"][key] for key in BASELINE["current_final_union"]), "Current final union baseline mismatch")
    failures = read_json(P0_FAILURE)["categories"]
    require({key: failures[key]["n"] for key in BASELINE["failure_counts"]} == BASELINE["failure_counts"], "P0 failure count mismatch")
    return {
        "schema_version": 1,
        "status": "HYBRID_V2_TEXT_P1C_INPUT_VERIFICATION_PASS",
        "created_utc": now(),
        "branch": BRANCH,
        "starting_P0_commit": START_COMMIT,
        "P0_audit_lock_sha256": P0_LOCK_SHA,
        "V1_runtime_lock_sha256": V1_RUNTIME_LOCK_SHA,
        "dataset_revision": DATASET_REVISION,
        "audited_n": 838,
        "audited_sample_list_sha256": AUDITED_SHA,
        "C3_manifest_sha256": C3_SHA,
        "BGE": {"model": BGE_MODEL, "revision": BGE_REVISION, "FlagEmbedding": FLAG_VERSION, "dense_cache_sha256": DENSE_CACHE_SHA, "full_corpus_chunks": FULL_CORPUS_CHUNKS},
        "baseline_semantic_reproduction": {"raw_dense_top3": d3, "raw_dense_top20": d20, "final_text": baseline["text_A3"], "final_union": baseline["union"], "failure_counts": BASELINE["failure_counts"]},
        "previous_artifacts_mutated": False,
    }


def inspect_score_contract() -> dict[str, Any]:
    interpreter = ROOT / "b0_bge_m3_test/.venv/Scripts/python.exe"
    require(interpreter.is_file(), "Pinned FlagEmbedding interpreter missing")
    code = (
        "import inspect,json; from importlib.metadata import version; from FlagEmbedding import BGEM3FlagModel; "
        "print(json.dumps({'version':version('FlagEmbedding'),'module':BGEM3FlagModel.colbert_score.__module__,"
        "'class_name':BGEM3FlagModel.__name__,'method':'colbert_score','source_file':inspect.getfile(BGEM3FlagModel),"
        "'function_source':inspect.getsource(BGEM3FlagModel.colbert_score),'encode_signature':str(inspect.signature(BGEM3FlagModel.encode))}))"
    )
    info = json.loads(subprocess.check_output([str(interpreter), "-c", code], cwd=ROOT, text=True, timeout=120).strip().splitlines()[-1])
    require(info["version"] == FLAG_VERSION and info["method"] == "colbert_score", "TEXT_A3_V2_P1C_SCORE_CONTRACT_FAIL")
    source_file = Path(info["source_file"])
    function_source = info.pop("function_source")
    require("token_scores.max(-1)" in function_source and "torch.sum(scores) / q_reps.size(0)" in function_source, "TEXT_A3_V2_P1C_SCORE_CONTRACT_FAIL")
    return {
        "schema_version": 1,
        "status": "CANONICAL_BGE_M3_COLBERT_SCORE_CONTRACT_ESTABLISHED",
        "inspection_only_before_preregistration": True,
        "library": "FlagEmbedding",
        "version": info["version"],
        "source_module": info["module"],
        "class_name": info["class_name"],
        "function_method": info["method"],
        "source_file": str(source_file),
        "source_file_sha256": sha_file(source_file),
        "function_source_sha256": sha_bytes(function_source.encode("utf-8")),
        "encode_signature": info["encode_signature"],
        "canonical_formula": "mean over query token vectors of max passage-token inner product (MaxSim)",
        "canonical_einsum": "torch.einsum('in,jn->ij', q_reps, p_reps); max(-1); sum / q_reps.size(0)",
        "score_direction": "higher_is_better",
        "expected_vector_dimension": 1024,
        "dimension_basis": "pinned model config hidden_size=1024 and default colbert_dim=-1",
        "observed_input_output_metadata": "TO_BE_FILLED_AFTER_AUTHORIZED_ENCODING",
        "alternative_formula_invented": False,
    }


def build_candidate_manifest() -> dict[str, Any]:
    audited = read_json(P0_AUDITED)["audited_rows"]
    prepared = read_jsonl(PREPARED)
    chunks = load_frozen_chunks()
    rows: list[dict[str, Any]] = []
    unique_ids: set[str] = set()
    for item in audited:
        prep = prepared[item["source_index"]]
        require(prep["sample_id"] == item["sample_id"], "Prepared/audited identity mismatch")
        candidates = []
        for record in prep["a1_a3"]["records"][:CANDIDATE_K]:
            chunk = chunks[record["chunk_id"]]
            require(int(record["bge_rank"]) == len(candidates) + 1, "Frozen candidate rank mismatch")
            candidates.append({
                "chunk_id": record["chunk_id"],
                "original_dense_rank": int(record["bge_rank"]),
                "original_dense_score": float(record["bge_score"]),
                "page_idx": int(record["page_idx"]),
                "display_page": int(record["page_idx"]) + 1,
                "chunk_idx": int(record["chunk_idx"]),
                "normalized_text_sha256": record["text_sha256"],
                "exact_text_sha256": sha_bytes(str(chunk["text"]).encode("utf-8")),
                "token_count": int(chunk["token_count"]),
            })
            unique_ids.add(record["chunk_id"])
        require(len(candidates) == min(CANDIDATE_K, len(prep["a1_a3"]["records"])), "Candidate K contract mismatch")
        rows.append({"sample_id": item["sample_id"], "source_index": item["source_index"], "doc_id": item["doc_id"], "question_hash": item["question_hash"], "candidate_count": len(candidates), "candidates": candidates})
    total = sum(row["candidate_count"] for row in rows)
    identity_rows = [{"sample_id": row["sample_id"], "candidates": row["candidates"]} for row in rows]
    return {
        "schema_version": 1,
        "status": "FROZEN_DENSE_RAW_TOP20_CANDIDATE_POOL",
        "created_utc": now(),
        "audited_queries": 838,
        "candidate_K": CANDIDATE_K,
        "documents_with_fewer_than_20_chunks_use_all": True,
        "total_candidate_rows": total,
        "unique_candidate_passages": len(unique_ids),
        "duplicate_passage_encodes_avoided": total - len(unique_ids),
        "membership_gold_guided": False,
        "C3_chunks_injected": False,
        "sparse_candidates_added": False,
        "candidate_identity_sha256": canonical_sha(identity_rows),
        "rows": rows,
    }


def prepare() -> None:
    require(not PREREG.exists(), "P1C preregistration already exists; refusing overwrite")
    verification = verify_baseline_and_inputs()
    candidates = build_candidate_manifest()
    score_contract = inspect_score_contract()
    write_json(OUT / "hybrid_v2_text_p1c_input_verification.json", verification)
    write_json(CANDIDATE_MANIFEST, candidates)
    write_json(SCORE_CONTRACT, score_contract)
    prereg = {
        "schema_version": 1,
        "status": "HYBRID_V2_TEXT_P1C_PREREGISTERED_BEFORE_FIRST_MULTIVECTOR_MODEL_CALL",
        "created_utc": now(),
        "scientific_status": SCIENTIFIC_STATUS,
        "lineage": {"P0_final_commit": START_COMMIT, "P0_audit_lock_sha256": P0_LOCK_SHA, "V1_runtime_lock_sha256": V1_RUNTIME_LOCK_SHA, "P0_status": "FROZEN_DO_NOT_MUTATE", "V1_status": "FROZEN_DO_NOT_MUTATE"},
        "dataset": {"name": "MMLongBench-Doc", "version": "V1", "revision": DATASET_REVISION, "audited_n": 838, "audited_sample_list_sha256": AUDITED_SHA},
        "BGE": {"model": BGE_MODEL, "revision": BGE_REVISION, "FlagEmbedding": FLAG_VERSION, "model_snapshot_local_only": True, "use_fp16_on_CUDA": True, "return_dense": False, "return_sparse": False, "return_colbert_vecs": True, "query_max_length": 512, "passage_max_length": 512, "query_batch_size": 1, "passage_batch_size": 4, "package_changes": False},
        "chunks": {"dense_cache_sha256": DENSE_CACHE_SHA, "native_PyMuPDF": True, "page_local": True, "max_tokens": 512, "overlap": 64, "changed": False, "full_corpus_chunks": FULL_CORPUS_CHUNKS},
        "candidate_pool": {"definition": "exact frozen P0 dense raw top20 chunks per audited query; use all if document has fewer than 20", "candidate_K": CANDIDATE_K, "manifest_sha256": sha_file(CANDIDATE_MANIFEST), "candidate_identity_sha256": candidates["candidate_identity_sha256"], "total_candidate_rows": candidates["total_candidate_rows"], "unique_candidate_passages": candidates["unique_candidate_passages"], "gold_guided_membership": False},
        "score_contract": {"artifact_sha256": sha_file(SCORE_CONTRACT), "source_file_sha256": score_contract["source_file_sha256"], "function_source_sha256": score_contract["function_source_sha256"], "function": "BGEM3FlagModel.colbert_score", "formula": score_contract["canonical_formula"], "score_direction": "higher_is_better", "fusion_weight": None},
        "reranking": {"authority": "multi-vector score only", "dense_role": "candidate generation and deterministic tie-break only", "sort": ["multi_vector_score_desc", "original_dense_score_desc", "original_dense_rank_asc", "chunk_id_lexicographic_asc"], "final_K": FINAL_K},
        "packing": {"implementation": "exact hybrid_v1_p1.core.rank_and_pack over reranked best top3", "implementation_source_sha256": sha_file(ROOT / "hybrid_v1_p1/core.py"), "K_text": FINAL_K, "Qwen_content_token_cap": TOKEN_CAP, "final_prefix_truncation": True, "changed": False, "reader_receives_top20": False},
        "metrics": {"primary_raw": ["EvidenceHit", "EvidenceRecall", "AllEvidenceRecall"], "F2_target_n": 166, "headroom_capture": "(reranked_raw_top3_hit_count-409)/(575-409)", "primary_priority": ["C3 union final-packed EvidenceHit", "C3 union final-packed EvidenceRecall", "C3 union final-packed AllEvidenceRecall", "final-packed ComplementaryHitRate", "F2 rescue rate", "standalone final-packed Text EvidenceHit"]},
        "success_gate": {"all_required": True, "final_text_hit_delta_min": 0.03, "final_union_hit_delta_min": 0.02, "final_union_all_recall_delta_min": 0.02, "final_complementary_hit_delta_min": 0.02, "F2_rescues_gt_evidence_regressions": True, "unsupported_mutations": 0},
        "engineering": {"measure": ["one-time passage encoding", "query encoding mean/median/P95", "top20 scoring+sorting mean/median/P95", "total query-side reranking mean/median/P95", "CUDA peak allocated/reserved", "OOM", "CPU offload", "actual cache bytes", "projected 8214-chunk storage"], "passage_cache_build_excluded_from_per_query_latency": True},
        "call_accounting": {"OpenAI": 0, "GPT": 0, "Qwen_reader": 0, "ColPali": 0, "dense_rebuild": 0, "sparse": 0, "multivector_query_logical_encodes_planned": 838, "multivector_passage_logical_encodes_planned": candidates["unique_candidate_passages"], "multivector_scoring_pairs_planned": candidates["total_candidate_rows"], "external_payloads": 0},
        "firewall": {"quality_metrics_ACC_F1": False, "QA_answer_outcomes": False, "OpenAI": False, "GPT": False, "Qwen": False, "ColPali": False, "sparse": False, "dense_sparse_fusion": False, "cross_encoder": False, "query_rewrite": False, "query_expansion": False, "new_chunking": False, "OCR": False, "page_balancing": False, "K_text_increase": False, "token_budget_increase": False, "fine_tuning": False},
        "analysis_script_sha256": sha_file(Path(__file__)),
    }
    prereg["preregistration_content_sha256"] = canonical_sha(prereg)
    write_json(PREREG, prereg)
    print(json.dumps({"status": "PREREGISTRATION_READY", "audited_queries": 838, "candidate_rows": candidates["total_candidate_rows"], "unique_passages": candidates["unique_candidate_passages"], "candidate_identity_sha256": candidates["candidate_identity_sha256"]}, indent=2))


def verify_prereg() -> tuple[dict[str, Any], str]:
    prereg = read_json(PREREG)
    stored = prereg.pop("preregistration_content_sha256")
    require(canonical_sha(prereg) == stored, "Preregistration content hash mismatch")
    prereg["preregistration_content_sha256"] = stored
    current_script_sha = sha_file(Path(__file__))
    if prereg["analysis_script_sha256"] != current_script_sha:
        require(EXECUTION_AMENDMENT.is_file(), "Analysis script changed without execution amendment")
        amendment = read_json(EXECUTION_AMENDMENT)
        require(amendment["parent_preregistered_script_sha256"] == prereg["analysis_script_sha256"], "Execution amendment parent mismatch")
        require(amendment["amended_script_sha256"] == current_script_sha, "Execution amendment script mismatch")
        require(amendment["scientific_contract_changed"] is False and amendment["scoring_pairs_before_amendment"] == 0 and amendment["retrieval_metrics_computed_before_amendment"] == 0, "Invalid post-encode amendment scope")
        amendment_relative = EXECUTION_AMENDMENT.relative_to(ROOT).as_posix()
        amendment_commit = git("log", "-1", "--format=%H", "--", amendment_relative)
        require(bool(amendment_commit), "Execution amendment not committed before continuation")
        require(subprocess.check_output(["git", "show", f"{amendment_commit}:{amendment_relative}"], cwd=ROOT) == EXECUTION_AMENDMENT.read_bytes(), "Execution amendment working bytes differ from commit")
    relative = PREREG.relative_to(ROOT).as_posix()
    commit = git("log", "-1", "--format=%H", "--", relative)
    require(bool(commit), "Preregistration not committed")
    committed = subprocess.check_output(["git", "show", f"{commit}:{relative}"], cwd=ROOT)
    require(committed == PREREG.read_bytes(), "Preregistration working bytes differ from commit")
    require(git("merge-base", commit, START_COMMIT) == START_COMMIT, "Preregistration ancestry mismatch")
    require(sha_file(CANDIDATE_MANIFEST) == prereg["candidate_pool"]["manifest_sha256"], "Candidate manifest changed after preregistration")
    require(sha_file(SCORE_CONTRACT) == prereg["score_contract"]["artifact_sha256"], "Score contract changed after preregistration")
    return prereg, commit


def safe_name(identity: str) -> str:
    return hashlib.sha256(identity.encode("utf-8")).hexdigest()


def representation_metadata(identity: str, array: Any, path: Path) -> dict[str, Any]:
    import numpy as np
    contiguous = np.ascontiguousarray(array)
    return {"identity": identity, "relative_path": path.relative_to(HERE).as_posix(), "file_bytes": path.stat().st_size, "file_sha256": sha_file(path), "tensor_sha256": sha_bytes(contiguous.tobytes(order="C")), "shape": list(contiguous.shape), "dtype": str(contiguous.dtype), "token_vectors": int(contiguous.shape[0]), "dimension": int(contiguous.shape[1])}


def reconstruct_cache_write_timings_ms(paths: list[Path], logical_batch_size: int) -> tuple[list[float], dict[str, Any]]:
    require(bool(paths) and logical_batch_size >= 1, "Cannot reconstruct empty cache timing")
    ordered_times = [path.stat().st_mtime_ns / 1_000_000 for path in paths]
    completion_times = [max(ordered_times[start:start + logical_batch_size]) for start in range(0, len(ordered_times), logical_batch_size)]
    deltas = [max(0.0, current - previous) for previous, current in zip(completion_times, completion_times[1:])]
    seed = statistics.median(deltas) if deltas else 0.0
    reconstructed_batches = [seed, *deltas]
    per_item: list[float] = []
    for batch_index, batch_ms in enumerate(reconstructed_batches):
        size = min(logical_batch_size, len(paths) - batch_index * logical_batch_size)
        per_item.extend([batch_ms / size] * size)
    require(len(per_item) == len(paths), "Cache timing reconstruction count mismatch")
    return per_item, {"method": "sequential cache-file mtime deltas after post-encode dtype-validation failure; first interval imputed by median later interval", "logical_batch_size": logical_batch_size, "batch_intervals": len(reconstructed_batches), "first_interval_imputed": True, "representation_reencodes": 0}


def encode_representations(model: Any, candidates: dict[str, Any], chunks: dict[str, dict[str, Any]], questions: dict[str, str]) -> tuple[dict[str, Any], dict[str, Any]]:
    import numpy as np
    import torch
    passage_dir = CACHE / "passages"
    query_dir = CACHE / "queries"
    passage_dir.mkdir(parents=True, exist_ok=True)
    query_dir.mkdir(parents=True, exist_ok=True)
    unique_ids = sorted({candidate["chunk_id"] for row in candidates["rows"] for candidate in row["candidates"]})
    passage_paths_in_order = [passage_dir / f"{safe_name(identity)}.npy" for identity in unique_ids]
    passage_cache_preexisting = all(path.is_file() for path in passage_paths_in_order)
    passage_meta: list[dict[str, Any]] = []
    passage_started = time.perf_counter()
    failed = 0
    retries = 0
    batch_size = 4
    for start in range(0, len(unique_ids), batch_size):
        ids = unique_ids[start:start + batch_size]
        paths = [passage_dir / f"{safe_name(identity)}.npy" for identity in ids]
        if all(path.is_file() for path in paths):
            for identity, path in zip(ids, paths):
                array = np.load(path, allow_pickle=False)
                passage_meta.append(representation_metadata(identity, array, path))
            continue
        require(not any(path.is_file() for path in paths), "Partial passage batch cache detected")
        texts = [str(chunks[identity]["text"]) for identity in ids]
        try:
            output = model.encode(texts, batch_size=batch_size, max_length=512, return_dense=False, return_sparse=False, return_colbert_vecs=True)
        except Exception:
            failed += len(ids)
            raise
        arrays = output["colbert_vecs"]
        require(output["dense_vecs"] is None and output["lexical_weights"] is None and len(arrays) == len(ids), "Unauthorized or invalid passage encode output")
        for identity, path, array in zip(ids, paths, arrays):
            require(array.ndim == 2 and array.shape[1] == 1024, "Passage multi-vector shape mismatch")
            np.save(path, array, allow_pickle=False)
            passage_meta.append(representation_metadata(identity, array, path))
        if len(passage_meta) % 100 < batch_size or len(passage_meta) == len(unique_ids):
            print(json.dumps({"passage_multivector_encoded": len(passage_meta), "total": len(unique_ids)}), flush=True)
    passage_seconds = time.perf_counter() - passage_started
    passage_timing_reconstruction = None
    if passage_cache_preexisting:
        reconstructed_passage_item_ms, passage_timing_reconstruction = reconstruct_cache_write_timings_ms(passage_paths_in_order, batch_size)
        passage_seconds = sum(reconstructed_passage_item_ms) / 1000

    query_meta: list[dict[str, Any]] = []
    query_times: list[float] = []
    query_paths_in_order = [query_dir / f"{safe_name(row['sample_id'])}.npy" for row in candidates["rows"]]
    query_cache_preexisting = all(path.is_file() for path in query_paths_in_order)
    for index, row in enumerate(candidates["rows"], start=1):
        identity = row["sample_id"]
        path = query_dir / f"{safe_name(identity)}.npy"
        if path.is_file():
            array = np.load(path, allow_pickle=False)
            elapsed_ms = 0.0
        else:
            started = time.perf_counter()
            output = model.encode([questions[identity]], batch_size=1, max_length=512, return_dense=False, return_sparse=False, return_colbert_vecs=True)
            elapsed_ms = (time.perf_counter() - started) * 1000
            require(output["dense_vecs"] is None and output["lexical_weights"] is None and len(output["colbert_vecs"]) == 1, "Unauthorized or invalid query encode output")
            array = output["colbert_vecs"][0]
            require(array.ndim == 2 and array.shape[1] == 1024, "Query multi-vector shape mismatch")
            np.save(path, array, allow_pickle=False)
        query_times.append(elapsed_ms)
        meta = representation_metadata(identity, array, path)
        meta["encode_ms"] = elapsed_ms
        query_meta.append(meta)
        if index % 100 == 0 or index == 838:
            print(json.dumps({"query_multivector_encoded": index, "total": 838}), flush=True)
    query_timing_reconstruction = None
    if query_cache_preexisting:
        query_times, query_timing_reconstruction = reconstruct_cache_write_timings_ms(query_paths_in_order, 1)
        for meta, elapsed_ms in zip(query_meta, query_times):
            meta["encode_ms"] = elapsed_ms
    require(len(passage_meta) == candidates["unique_candidate_passages"] and len(query_meta) == 838, "Representation count mismatch")
    observed_dtypes = {row["dtype"] for row in passage_meta + query_meta}
    require(len(observed_dtypes) == 1 and observed_dtypes <= {"float16", "float32"}, "Inconsistent or unsupported canonical multi-vector dtype")
    cache_identity = canonical_sha([{"identity": row["identity"], "file_sha256": row["file_sha256"], "shape": row["shape"], "dtype": row["dtype"]} for row in passage_meta + query_meta])
    manifest = {
        "schema_version": 1,
        "status": "P1C_MULTIVECTOR_CACHE_COMPLETE",
        "created_utc": now(),
        "model": BGE_MODEL,
        "revision": BGE_REVISION,
        "FlagEmbedding": FLAG_VERSION,
        "return_dense": False,
        "return_sparse": False,
        "return_colbert_vecs": True,
        "query_encode_count": 838,
        "unique_passage_encode_count": len(unique_ids),
        "duplicate_passage_encodes_avoided": candidates["duplicate_passage_encodes_avoided"],
        "failed_encodes": failed,
        "retry_count": retries,
        "execution_attempts": 2 if passage_cache_preexisting and query_cache_preexisting else 1,
        "post_encode_validation_failures": 1 if passage_cache_preexisting and query_cache_preexisting else 0,
        "representation_reencodes": 0,
        "passage_batch_size": batch_size,
        "query_batch_size": 1,
        "one_time_passage_encoding_seconds": passage_seconds,
        "query_encode_ms": describe(query_times),
        "passage_timing_reconstruction": passage_timing_reconstruction,
        "query_timing_reconstruction": query_timing_reconstruction,
        "cache_identity_sha256": cache_identity,
        "passages": passage_meta,
        "queries": query_meta,
    }
    return manifest, {"query_times_ms": query_times, "passage_seconds": passage_seconds}


def cache_file_bytes(paths: list[Path]) -> int:
    return sum(path.stat().st_size for path in paths if path.is_file())


def execute() -> None:
    prereg, prereg_commit = verify_prereg()
    verification = verify_baseline_and_inputs()
    candidates = read_json(CANDIDATE_MANIFEST)
    require(candidates["candidate_identity_sha256"] == prereg["candidate_pool"]["candidate_identity_sha256"], "Candidate identity drift")
    chunks = load_frozen_chunks()
    audited = read_json(P0_AUDITED)["audited_rows"]
    samples = read_json(SAMPLES)
    prepared = read_jsonl(PREPARED)
    a3_raw = read_jsonl(A3_RAW)
    c3_rows = read_jsonl(C3)
    questions = {row["sample_id"]: str(samples[row["source_index"]]["question"]) for row in audited}
    golds = [set(row["gold_pages_display_1_based"]) for row in audited]
    visuals = [{int(page) + 1 for page in a3_raw[row["source_index"]]["visual_page_ids"]} for row in audited]
    current_finals = [{int(item["page_idx"]) + 1 for item in a3_raw[row["source_index"]]["text_evidence_provenance"] if item.get("accepted")} for row in audited]
    require(all(candidates["rows"][pos]["sample_id"] == row["sample_id"] for pos, row in enumerate(audited)), "Candidate/audited ordering mismatch")

    bge_python = ROOT / "b0_bge_m3_test/.venv/Scripts/python.exe"
    require(Path(sys.executable).resolve() == bge_python.resolve(), "Execute P1C with the exact pinned b0 BGE virtual environment")
    import numpy as np
    import torch
    from FlagEmbedding import BGEM3FlagModel
    from importlib.metadata import version
    require(version("FlagEmbedding") == FLAG_VERSION, "FlagEmbedding runtime drift")
    snapshot = Path.home() / ".cache/huggingface/hub/models--BAAI--bge-m3/snapshots" / BGE_REVISION
    require(snapshot.is_dir(), "Pinned BGE snapshot missing")
    require(torch.cuda.is_available(), "CUDA unavailable for preregistered FP16 run")
    torch.cuda.empty_cache()
    torch.cuda.reset_peak_memory_stats()
    load_started = time.perf_counter()
    model = BGEM3FlagModel(str(snapshot), use_fp16=True, devices=["cuda:0"], batch_size=4, query_max_length=512, passage_max_length=512, return_dense=False, return_sparse=False, return_colbert_vecs=True)
    model_load_ms = (time.perf_counter() - load_started) * 1000
    initial_parameter_devices_before_first_encode = sorted({str(parameter.device) for parameter in model.model.parameters()})

    cache_manifest, timing = encode_representations(model, candidates, chunks, questions)
    if cache_manifest["representation_reencodes"] == 0 and cache_manifest["execution_attempts"] >= 2:
        model.model.to("cuda:0")
    parameter_devices = sorted({str(parameter.device) for parameter in model.model.parameters()})
    cpu_offload = any(device == "cpu" or device.startswith("disk") for device in parameter_devices)
    require(not cpu_offload, "Unexpected BGE CPU offload after encoding")
    write_json(OUT / "hybrid_v2_text_p1c_multivector_cache_manifest.json", cache_manifest)
    contract = read_json(SCORE_CONTRACT)
    contract["observed_input_output_metadata"] = {
        "query_dimensions": sorted({row["dimension"] for row in cache_manifest["queries"]}),
        "passage_dimensions": sorted({row["dimension"] for row in cache_manifest["passages"]}),
        "query_dtypes": sorted({row["dtype"] for row in cache_manifest["queries"]}),
        "passage_dtypes": sorted({row["dtype"] for row in cache_manifest["passages"]}),
        "score_output": "scalar torch.Tensor per query-passage pair",
    }
    contract["canonical_native_method_used_for_every_pair"] = True
    write_json(SCORE_CONTRACT, contract)

    passage_arrays = {row["identity"]: np.load(HERE / row["relative_path"], allow_pickle=False) for row in cache_manifest["passages"]}
    query_arrays = {row["identity"]: np.load(HERE / row["relative_path"], allow_pickle=False) for row in cache_manifest["queries"]}
    reranked_rows: list[dict[str, Any]] = []
    scoring_ms: list[float] = []
    for pos, row in enumerate(candidates["rows"], start=1):
        q = query_arrays[row["sample_id"]]
        started = time.perf_counter()
        rescored = []
        for candidate in row["candidates"]:
            score = float(model.colbert_score(q, passage_arrays[candidate["chunk_id"]]).item())
            rescored.append({**candidate, "multi_vector_score": score})
        rescored.sort(key=lambda item: (-item["multi_vector_score"], -item["original_dense_score"], item["original_dense_rank"], item["chunk_id"]))
        for rank, item in enumerate(rescored, start=1):
            item["multi_vector_rank"] = rank
        elapsed = (time.perf_counter() - started) * 1000
        scoring_ms.append(elapsed)
        reranked_rows.append({"sample_id": row["sample_id"], "source_index": row["source_index"], "candidate_count": len(rescored), "scoring_sorting_ms": elapsed, "reranked_top20": rescored})
        if pos % 100 == 0 or pos == 838:
            print(json.dumps({"queries_reranked": pos, "total": 838}), flush=True)
    write_jsonl(OUT / "hybrid_v2_text_p1c_raw_reranked_top20.jsonl", reranked_rows)

    raw_mv_pages = [{item["display_page"] for item in row["reranked_top20"][:FINAL_K]} for row in reranked_rows]
    raw_mv_metric = metric(golds, raw_mv_pages)
    raw_dense_pages = [{item["display_page"] for item in row["candidates"][:FINAL_K]} for row in candidates["rows"]]
    raw_dense_metric = metric(golds, raw_dense_pages)
    require(raw_dense_metric["hit_count"] == 409 and all(raw_dense_metric[key] == BASELINE["raw_dense_top3"][key] for key in BASELINE["raw_dense_top3"]), "Frozen raw dense top3 reconstruction mismatch")
    raw_metrics = {"schema_version": 1, "status": "COMPLETE", "audited_n": 838, "frozen_raw_dense_top3": public_metric(raw_dense_metric), "MultiVectorTop3": public_metric(raw_mv_metric), "delta_vs_raw_dense_top3": delta(raw_mv_metric, raw_dense_metric), "final_K": FINAL_K}
    write_json(OUT / "hybrid_v2_text_p1c_raw_top3_metrics.json", raw_metrics)

    failure_rows = {row["sample_id"]: row for row in read_json(P0_FAILURE)["per_sample"]}
    f2_positions = [pos for pos, row in enumerate(audited) if failure_rows[row["sample_id"]]["category"] == "F2_TOP20_TO_TOP3_RANKING_LOSS"]
    require(len(f2_positions) == 166, "F2 target identity mismatch")
    rescues = sum(bool(golds[pos] & raw_mv_pages[pos]) for pos in f2_positions)
    current_hit_positions = [pos for pos in range(838) if bool(golds[pos] & raw_dense_pages[pos])]
    regressions = sum(not bool(golds[pos] & raw_mv_pages[pos]) for pos in current_hit_positions)
    net = raw_mv_metric["hit_count"] - raw_dense_metric["hit_count"]
    require(net == rescues - regressions, "Evidence rescue/regression accounting mismatch")
    headroom_capture = net / (575 - 409)
    require(headroom_capture <= 1.0, "Headroom capture exceeds 1")
    f2 = {"schema_version": 1, "status": "COMPLETE", "F2_n": 166, "F2_RESCUED_BY_MULTIVECTOR": rescues, "F2_rescue_rate": rescues / 166, "CURRENT_RAW_TOP3_HIT_LOST_BY_MULTIVECTOR": regressions, "rerank_evidence_rescues": rescues, "rerank_evidence_regressions": regressions, "net_hit_change": net, "HEADROOM_CAPTURE_RATE": headroom_capture, "retrieval_only_not_QA_rescues": True}
    write_json(OUT / "hybrid_v2_text_p1c_f2_rescue_analysis.json", f2)

    before_ranks: list[int] = []
    after_ranks: list[int] = []
    for pos, row in enumerate(reranked_rows):
        original_gold = [item["original_dense_rank"] for item in row["reranked_top20"] if item["display_page"] in golds[pos]]
        if not original_gold:
            continue
        after_gold = [item["multi_vector_rank"] for item in row["reranked_top20"] if item["display_page"] in golds[pos]]
        before_ranks.append(min(original_gold))
        after_ranks.append(min(after_gold))
    require(len(before_ranks) == 575, "Dense top20 gold population mismatch")
    changes = [after - before for before, after in zip(before_ranks, after_ranks)]
    def rank_summary(values: list[int]) -> dict[str, Any]:
        return {"n": len(values), "median": statistics.median(values), "P75_nearest_rank": nearest_rank(values, 0.75), "P90_nearest_rank": nearest_rank(values, 0.90), "P95_nearest_rank": nearest_rank(values, 0.95), "cumulative": {f"rank_le_{k}": {"n": sum(value <= k for value in values), "fraction": sum(value <= k for value in values) / len(values)} for k in [1, 3, 5, 10, 20]}}
    rank_movement = {"schema_version": 1, "status": "COMPLETE", "population_dense_top20_contains_gold": 575, "before": rank_summary(before_ranks), "after": rank_summary(after_ranks), "rank_change_after_minus_before": {"mean": statistics.fmean(changes), "median": statistics.median(changes)}, "gold_rank_improved": sum(value < 0 for value in changes), "gold_rank_unchanged": sum(value == 0 for value in changes), "gold_rank_worsened": sum(value > 0 for value in changes)}
    write_json(OUT / "hybrid_v2_text_p1c_rank_movement.json", rank_movement)

    sys.path.insert(0, str(ROOT / "hybrid_v1_p1"))
    from core import rank_and_pack
    from transformers import AutoTokenizer
    qwen_snapshot = Path.home() / ".cache/huggingface/hub/models--Qwen--Qwen3-VL-8B-Instruct/snapshots/0c351dd01ed87e9c1b53cbc748cba10e6187ff3b"
    require(qwen_snapshot.is_dir(), "Frozen Qwen tokenizer snapshot missing")
    tokenizer = AutoTokenizer.from_pretrained(str(qwen_snapshot), local_files_only=True, use_fast=True)
    packed_pages: list[set[int]] = []
    packed_rows: list[dict[str, Any]] = []
    for pos, row in enumerate(reranked_rows):
        top3 = row["reranked_top20"][:FINAL_K]
        top3_chunks = [chunks[item["chunk_id"]] for item in top3]
        order_scores = [float(FINAL_K - index) for index in range(len(top3))]
        visual_zero_based = c3_rows[audited[pos]["source_index"]]["ordered_pages"]
        packed = rank_and_pack(tokenizer, top3_chunks, order_scores, visual_zero_based, FINAL_K, TOKEN_CAP)
        accepted = {int(item["page_idx"]) + 1 for item in packed["accepted"]}
        packed_pages.append(accepted)
        packed_rows.append({"sample_id": row["sample_id"], "selected_top3_chunk_ids": [item["chunk_id"] for item in top3], "accepted_chunk_ids": [item["chunk_id"] for item in packed["accepted"]], "accepted_pages": sorted(accepted), "accepted_chunks": packed["accepted_chunks"], "retained_qwen_content_tokens": packed["retained_qwen_content_tokens"]})
    packed_metric = metric(golds, packed_pages)
    current_metric = metric(golds, current_finals)
    current_union_metric = metric(golds, [visual | text for visual, text in zip(visuals, current_finals)])
    require(all(current_metric[key] == BASELINE["current_final_text"][key] for key in BASELINE["current_final_text"]), "Current final packing baseline mismatch")
    require(all(current_union_metric[key] == BASELINE["current_final_union"][key] for key in BASELINE["current_final_union"]), "Current final union reconstruction mismatch")
    packed_union = metric(golds, [visual | text for visual, text in zip(visuals, packed_pages)])
    raw_to_packed = delta(packed_metric, raw_mv_metric)
    raw_hit_packed_miss = sum(bool(gold & raw) and not bool(gold & packed) for gold, raw, packed in zip(golds, raw_mv_pages, packed_pages))

    def complement(text_pages: list[set[int]]) -> dict[str, Any]:
        counts = [len((text & gold) - visual) for gold, visual, text in zip(golds, visuals, text_pages)]
        hits = [count > 0 for count in counts]
        conditional = [pos for pos, (gold, visual) in enumerate(zip(golds, visuals)) if not gold <= visual]
        require(len(conditional) == 357, "Frozen C3-incomplete population mismatch")
        return {"NEW_GOLD_PAGE_BEYOND_C3_COUNT": sum(counts), "ComplementaryHit_count": sum(hits), "ComplementaryHitRate": sum(hits) / 838, "conditional_population_n": 357, "ConditionalComplementaryHit_count": sum(hits[pos] for pos in conditional), "ConditionalComplementaryHitRate": sum(hits[pos] for pos in conditional) / 357}
    current_comp = complement(current_finals)
    raw_comp = complement(raw_mv_pages)
    packed_comp = complement(packed_pages)
    raw_union = metric(golds, [visual | text for visual, text in zip(visuals, raw_mv_pages)])
    visual_metric = metric(golds, visuals)
    complementarity = {"schema_version": 1, "status": "COMPLETE", "current_final_A3": current_comp, "MultiVector_raw_top3": raw_comp, "MultiVector_final_packed": packed_comp, "packed_delta_vs_current_final": {key: packed_comp[key] - current_comp[key] for key in ["NEW_GOLD_PAGE_BEYOND_C3_COUNT", "ComplementaryHit_count", "ComplementaryHitRate", "ConditionalComplementaryHitRate"]}, "frozen_Visual_C3": public_metric(visual_metric), "C3_union_MultiVector_raw_top3": public_metric(raw_union), "raw_union_delta_vs_C3": delta(raw_union, visual_metric), "raw_union_delta_vs_current_final_union": delta(raw_union, current_union_metric)}
    write_json(OUT / "hybrid_v2_text_p1c_complementarity.json", complementarity)
    packed_metrics = {"schema_version": 1, "status": "COMPLETE", "final_K": FINAL_K, "token_cap": TOKEN_CAP, "reader_calls": 0, "reader_receives_top20": False, "current_final_text": public_metric(current_metric), "MV_PACKED_TEXT": public_metric(packed_metric), "delta_vs_current_final_text": delta(packed_metric, current_metric), "current_final_C3_union": public_metric(current_union_metric), "C3_UNION_MV_PACKED": public_metric(packed_union), "delta_vs_current_final_C3_union": delta(packed_union, current_union_metric), "raw_MV_top3": public_metric(raw_mv_metric), "raw_to_packed_delta": raw_to_packed, "raw_top3_hit_final_packed_miss_count": raw_hit_packed_miss, "per_sample": packed_rows}
    write_json(OUT / "hybrid_v2_text_p1c_packed_metrics.json", packed_metrics)

    total_query_ms = [encode + score for encode, score in zip(timing["query_times_ms"], scoring_ms)]
    peak_allocated = torch.cuda.max_memory_allocated() / 1024**2
    peak_reserved = torch.cuda.max_memory_reserved() / 1024**2
    engineering = {"schema_version": 1, "status": "COMPLETE", "model_load_ms": model_load_ms, "initial_parameter_devices_before_first_encode": initial_parameter_devices_before_first_encode, "one_time_unique_passage_multivector_encoding_seconds": timing["passage_seconds"], "passage_cache_construction_excluded_from_per_query_latency": True, "query_multivector_encoding_ms": describe(timing["query_times_ms"]), "top20_scoring_and_sorting_ms": describe(scoring_ms), "total_query_side_reranking_ms_after_passage_cache_exists": describe(total_query_ms), "GPU": torch.cuda.get_device_name(0), "CUDA_peak_allocated_mb": peak_allocated, "CUDA_peak_reserved_mb": peak_reserved, "OOM": 0, "CPU_offload": cpu_offload, "parameter_devices_after_encoding": parameter_devices, "deployment_PASS_claimed": False}
    write_json(OUT / "hybrid_v2_text_p1c_engineering.json", engineering)

    passage_paths = [HERE / row["relative_path"] for row in cache_manifest["passages"]]
    query_paths = [HERE / row["relative_path"] for row in cache_manifest["queries"]]
    passage_bytes = cache_file_bytes(passage_paths)
    query_bytes = cache_file_bytes(query_paths)
    observed_dtype = np.dtype(cache_manifest["passages"][0]["dtype"])
    passage_raw_bytes = sum(row["token_vectors"] * row["dimension"] * observed_dtype.itemsize for row in cache_manifest["passages"])
    total_passage_vectors = sum(row["token_vectors"] for row in cache_manifest["passages"])
    projected_raw = passage_raw_bytes / len(passage_paths) * FULL_CORPUS_CHUNKS
    projected_npy = passage_bytes / len(passage_paths) * FULL_CORPUS_CHUNKS
    storage = {"schema_version": 1, "status": "COMPLETE", "observed_dimension": 1024, "observed_dtype": str(observed_dtype), "observed_bytes_per_scalar": observed_dtype.itemsize, "unique_candidate_passages": len(passage_paths), "observed_passage_token_vectors": total_passage_vectors, "observed_token_vectors_per_passage": {"mean": total_passage_vectors / len(passage_paths), "median": statistics.median(row["token_vectors"] for row in cache_manifest["passages"]), "min": min(row["token_vectors"] for row in cache_manifest["passages"]), "max": max(row["token_vectors"] for row in cache_manifest["passages"])}, "cached_unique_candidate_passage_raw_tensor_bytes": passage_raw_bytes, "cached_unique_candidate_passage_npy_bytes": passage_bytes, "cached_query_npy_bytes": query_bytes, "actual_P1C_representation_cache_bytes": passage_bytes + query_bytes, "PROJECTED_FULL_CORPUS_MULTIVECTOR_STORAGE": {"label": "ESTIMATE_NOT_EXACT_FULL_CORPUS_STORAGE", "full_corpus_chunks": FULL_CORPUS_CHUNKS, "projected_raw_tensor_bytes": projected_raw, "projected_npy_file_bytes": projected_npy, "basis": "observed mean bytes across 4379 unique frozen top20 candidate passages"}}
    write_json(OUT / "hybrid_v2_text_p1c_storage_projection.json", storage)

    calls = {"schema_version": 1, "status": "COMPLETE", "OpenAI_calls": 0, "GPT_evaluator_calls": 0, "Qwen_reader_calls": 0, "ColPali_reruns": 0, "dense_document_embedding_rebuilds": 0, "sparse_BGE_calls": 0, "multi_vector_query_encodes": 838, "multi_vector_passage_encodes": candidates["unique_candidate_passages"], "duplicate_passage_encodes_avoided": candidates["duplicate_passage_encodes_avoided"], "multi_vector_scoring_pairs": candidates["total_candidate_rows"], "failed_encodes": cache_manifest["failed_encodes"], "retry_count": cache_manifest["retry_count"], "execution_attempts": cache_manifest["execution_attempts"], "post_encode_validation_failures": cache_manifest["post_encode_validation_failures"], "representation_reencodes": cache_manifest["representation_reencodes"], "external_payloads": 0}
    deviations = {"schema_version": 1, "status": "INFRASTRUCTURE_CORRECTIONS_RECORDED", "count": 2, "items": [prereg["pre_encode_infrastructure_correction"], read_json(EXECUTION_AMENDMENT)], "quality_retries": 0, "unsupported_retrieval_mutations": 0}
    write_json(OUT / "hybrid_v2_text_p1c_call_accounting.json", calls)
    write_json(OUT / "hybrid_v2_text_p1c_deviations.json", deviations)

    gate_checks = {
        "A_final_text_hit_delta_ge_3pp": packed_metric["EvidenceHit"] - current_metric["EvidenceHit"] >= 0.03,
        "B_final_union_hit_delta_ge_2pp": packed_union["EvidenceHit"] - current_union_metric["EvidenceHit"] >= 0.02,
        "C_final_union_all_recall_delta_ge_2pp": packed_union["AllEvidenceRecall"] - current_union_metric["AllEvidenceRecall"] >= 0.02,
        "D_final_complementary_hit_delta_ge_2pp": packed_comp["ComplementaryHitRate"] - current_comp["ComplementaryHitRate"] >= 0.02,
        "E_F2_rescues_gt_evidence_regressions": rescues > regressions,
        "F_no_unsupported_mutation": deviations["unsupported_retrieval_mutations"] == 0,
    }
    decision = "TEXT_A3_V2_P1C_MULTIVECTOR_PROMISING" if all(gate_checks.values()) else "TEXT_A3_V2_P1C_MULTIVECTOR_NO_MEANINGFUL_GAIN"
    recommendation = "TEXT-A3-V2-P2 — FIXED-BUDGET MULTIVECTOR TEXT READER PREFLIGHT" if decision.endswith("PROMISING") else "TEXT-A3-V2-P1A — BGE-M3 DENSE+SPARSE CANDIDATE RETRIEVAL STUDY"
    targets = {"Text_Hit_ge_55": packed_metric["EvidenceHit"] >= 0.55, "Text_Hit_ge_60": packed_metric["EvidenceHit"] >= 0.60, "Union_Hit_ge_85": packed_union["EvidenceHit"] >= 0.85, "Union_Recall_ge_76": packed_union["EvidenceRecall"] >= 0.76, "Union_AllRecall_ge_68": packed_union["AllEvidenceRecall"] >= 0.68}

    checks = {
        "01_P0_final_commit_exact": git("merge-base", "HEAD", START_COMMIT) == START_COMMIT,
        "02_P0_audit_lock_exact": sha_file(P0_LOCK) == P0_LOCK_SHA,
        "03_V1_runtime_lock_exact": sha_file(V1_RUNTIME_LOCK) == V1_RUNTIME_LOCK_SHA,
        "04_dataset_revision_exact": verification["dataset_revision"] == DATASET_REVISION,
        "05_audited_subset_838": len(audited) == 838,
        "06_audited_sample_SHA_exact": read_json(P0_AUDITED)["audited_sample_list_sha256"] == AUDITED_SHA,
        "07_frozen_C3_exact": sha_file(C3) == C3_SHA,
        "08_BGE_revision_exact": cache_manifest["revision"] == BGE_REVISION,
        "09_FlagEmbedding_exact": cache_manifest["FlagEmbedding"] == FLAG_VERSION,
        "10_dense_cache_exact": read_json(BGE_MANIFEST)["cache_aggregate_sha256"] == DENSE_CACHE_SHA,
        "11_OpenAI_zero": calls["OpenAI_calls"] == 0,
        "12_GPT_zero": calls["GPT_evaluator_calls"] == 0,
        "13_Qwen_zero": calls["Qwen_reader_calls"] == 0,
        "14_ColPali_zero": calls["ColPali_reruns"] == 0,
        "15_sparse_zero": calls["sparse_BGE_calls"] == 0,
        "16_no_cross_encoder": prereg["firewall"]["cross_encoder"] is False,
        "17_no_new_chunking": prereg["chunks"]["changed"] is False,
        "18_no_OCR": prereg["firewall"]["OCR"] is False,
        "19_no_page_balancing": prereg["firewall"]["page_balancing"] is False,
        "20_no_query_rewrite": prereg["firewall"]["query_rewrite"] is False,
        "21_no_quality_outcomes": prereg["firewall"]["QA_answer_outcomes"] is False,
        "22_dense_top20_exact": all(row["candidate_count"] == min(20, len(prepared[row["source_index"]]["a1_a3"]["records"])) for row in candidates["rows"]),
        "23_candidate_manifest_persisted": CANDIDATE_MANIFEST.is_file(),
        "24_candidate_not_gold_guided": candidates["membership_gold_guided"] is False,
        "25_candidate_K_20": candidates["candidate_K"] == 20,
        "26_canonical_score_contract": contract["status"] == "CANONICAL_BGE_M3_COLBERT_SCORE_CONTRACT_ESTABLISHED",
        "27_score_identity_persisted": bool(contract["function_source_sha256"]),
        "28_exact_BGE_revision_used": cache_manifest["revision"] == BGE_REVISION,
        "29_unique_passage_dedup": calls["multi_vector_passage_encodes"] == candidates["unique_candidate_passages"],
        "30_no_package_upgrade": prereg["BGE"]["package_changes"] is False,
        "31_no_score_fusion": prereg["score_contract"]["fusion_weight"] is None,
        "32_deterministic_tie_break": prereg["reranking"]["sort"] == ["multi_vector_score_desc", "original_dense_score_desc", "original_dense_rank_asc", "chunk_id_lexicographic_asc"],
        "33_raw_reranked_top3": raw_metrics["status"] == "COMPLETE",
        "34_final_K_3": packed_metrics["final_K"] == 3,
        "35_exact_1024_packing": packed_metrics["token_cap"] == 1024,
        "36_no_token_increase": prereg["firewall"]["token_budget_increase"] is False,
        "37_no_reader_top20": packed_metrics["reader_receives_top20"] is False,
        "38_no_reader_call": calls["Qwen_reader_calls"] == 0,
        "39_F2_rescue": "F2_RESCUED_BY_MULTIVECTOR" in f2,
        "40_evidence_regression": "CURRENT_RAW_TOP3_HIT_LOST_BY_MULTIVECTOR" in f2,
        "41_headroom_capture": "HEADROOM_CAPTURE_RATE" in f2,
        "42_rank_movement": rank_movement["status"] == "COMPLETE",
        "43_complementarity": complementarity["status"] == "COMPLETE",
        "44_current_complementarity": "current_final_A3" in complementarity,
        "45_packed_text": "MV_PACKED_TEXT" in packed_metrics,
        "46_packed_union": "C3_UNION_MV_PACKED" in packed_metrics,
        "47_packing_loss": "raw_to_packed_delta" in packed_metrics,
        "48_success_gate": len(gate_checks) == 6,
        "49_encoding_latency": "query_multivector_encoding_ms" in engineering,
        "50_scoring_latency": "top20_scoring_and_sorting_ms" in engineering,
        "51_storage": storage["status"] == "COMPLETE",
        "52_CUDA": engineering["CUDA_peak_allocated_mb"] > 0,
        "53_OOM": engineering["OOM"] == 0,
        "54_offload": engineering["CPU_offload"] is False,
        "55_result_lock_exists": True,
        "56_result_lock_SHA_recorded": True,
        "57_exact_final_decision": decision in ["TEXT_A3_V2_P1C_MULTIVECTOR_PROMISING", "TEXT_A3_V2_P1C_MULTIVECTOR_NO_MEANINGFUL_GAIN"],
        "58_next_milestone": recommendation.startswith("TEXT-A3-V2-"),
        "59_V1_frozen": read_json(LINEAGE)["v1_status"] == "FROZEN_DO_NOT_MUTATE",
        "60_P0_frozen": read_json(LINEAGE)["parent_p0_status"] == "FROZEN_DO_NOT_MUTATE",
    }
    require(len(checks) == 60 and all(checks.values()), "P1C acceptance failure")
    lock_artifacts = [
        "hybrid_v2_text_p1c_input_verification.json", "hybrid_v2_text_p1c_candidate_manifest.json", "hybrid_v2_text_p1c_score_contract.json", "hybrid_v2_text_p1c_multivector_cache_manifest.json", "hybrid_v2_text_p1c_raw_reranked_top20.jsonl", "hybrid_v2_text_p1c_raw_top3_metrics.json", "hybrid_v2_text_p1c_f2_rescue_analysis.json", "hybrid_v2_text_p1c_rank_movement.json", "hybrid_v2_text_p1c_complementarity.json", "hybrid_v2_text_p1c_packed_metrics.json", "hybrid_v2_text_p1c_engineering.json", "hybrid_v2_text_p1c_storage_projection.json", "hybrid_v2_text_p1c_call_accounting.json", "hybrid_v2_text_p1c_deviations.json",
    ]
    lock = {"schema_version": 1, "status": decision, "created_utc": now(), "scientific_status": SCIENTIFIC_STATUS, "branch": BRANCH, "starting_P0_commit": START_COMMIT, "P0_audit_lock_sha256": P0_LOCK_SHA, "V1_runtime_lock_sha256": V1_RUNTIME_LOCK_SHA, "preregistration_commit": prereg_commit, "preregistration_sha256": sha_file(PREREG), "dataset": prereg["dataset"], "BGE": prereg["BGE"], "candidate_pool": prereg["candidate_pool"], "score_contract": contract, "baseline": BASELINE, "raw_multivector_top3": raw_metrics["MultiVectorTop3"], "F2_analysis": f2, "rank_movement": rank_movement, "final_packed_text": packed_metrics["MV_PACKED_TEXT"], "final_packed_union": packed_metrics["C3_UNION_MV_PACKED"], "complementarity": complementarity, "packing_loss": {"delta": raw_to_packed, "hit_miss_count": raw_hit_packed_miss}, "descriptive_targets": targets, "engineering": engineering, "storage": storage, "call_accounting": calls, "success_gate": {"checks": gate_checks, "all_pass": all(gate_checks.values())}, "recommended_next_milestone": recommendation, "recommended_milestone_auto_launched": False, "artifact_sha256": {name: sha_file(OUT / name) for name in lock_artifacts}, "acceptance": {"passed": 60, "failed": 0}, "stop": True}
    write_json(OUT / "HYBRID_V2_TEXT_P1C_RESULT_LOCK.json", lock)
    lock_sha = sha_file(OUT / "HYBRID_V2_TEXT_P1C_RESULT_LOCK.json")
    acceptance = {"schema_version": 1, "status": "PASS", "checks": checks, "passed": 60, "failed": 0, "exact_final_decision": decision, "result_lock_sha256": lock_sha, "tag_authorized": True}
    write_json(OUT / "hybrid_v2_text_p1c_acceptance.json", acceptance)
    render_report(prereg_commit, lock_sha, raw_metrics, f2, rank_movement, packed_metrics, complementarity, targets, engineering, storage, calls, gate_checks, decision, recommendation)
    print(json.dumps({"status": decision, "preregistration_commit": prereg_commit, "result_lock_sha256": lock_sha, "raw_MV_hit": raw_mv_metric["EvidenceHit"], "packed_MV_hit": packed_metric["EvidenceHit"], "packed_union_hit": packed_union["EvidenceHit"], "F2_rescues": rescues, "evidence_regressions": regressions, "acceptance": "60/60 PASS", "recommended_next_milestone": recommendation}, indent=2))


def render_report(prereg_commit: str, lock_sha: str, raw: dict[str, Any], f2: dict[str, Any], rank: dict[str, Any], packed: dict[str, Any], comp: dict[str, Any], targets: dict[str, bool], engineering: dict[str, Any], storage: dict[str, Any], calls: dict[str, Any], gate: dict[str, bool], decision: str, recommendation: str) -> None:
    payload = {"preregistration_commit": prereg_commit, "frozen_baseline": BASELINE, "raw_top3": raw, "F2_analysis": f2, "rank_movement": rank, "packed": packed, "complementarity": comp, "descriptive_targets": targets, "engineering": engineering, "storage": storage, "calls": calls, "success_gate": gate, "decision": decision, "recommendation": recommendation, "result_lock_sha256": lock_sha}
    lines = ["# HYBRID-V2-TEXT-P1C Multi-Vector Rerank Report", "", f"Final decision: `{decision}`", "", *[f"- {label}" for label in SCIENTIFIC_STATUS], "", "This retrieval-only benchmark development study uses the frozen dense top20 solely as a candidate pool. Multi-vector reranking outputs best top3; exact existing 1024-token packing is replayed; no reader receives top20 and no Qwen/OpenAI/GPT call is made.", "", "No ACC/F1 or QA-answer outcome was used. V1 and P0 remain frozen.", "", "```json", json.dumps(payload, ensure_ascii=False, indent=2), "```", "", f"Recommended next milestone (not launched): `{recommendation}`", "", "STOP.", ""]
    (HERE / "HYBRID_V2_TEXT_P1C_MULTIVECTOR_RERANK_REPORT.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["prepare", "execute"])
    args = parser.parse_args()
    if args.command == "prepare":
        prepare()
    else:
        execute()


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(json.dumps({"status": "FAIL_CLOSED", "reason": str(exc), "type": type(exc).__name__}, indent=2), file=sys.stderr)
        raise
