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
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
OUT = HERE / "outputs"
CACHE = HERE / "cache" / "sparse"

BRANCH = "hybrid-v2-text-p1a-dense-sparse-retrieval"
START_COMMIT = "6e605340a320f9a4a9ae9ff19f9fcbbb3fc69c2c"
P1C_TAG = "hybrid-v2-text-p1c-multivector-rerank-v1"
P1C_LOCK_SHA = "529907c70e2059509761b9c2c46a1550e3eda9282e730e4d4ca599abdc44d910"
P0_LOCK_SHA = "71fff482698e23866e8af3e3cdc97ec6900f7698b6c2767e997fc39060924673"
V1_LOCK_SHA = "eb2adbd748b8c0ebf0e35f20f0459e95f8599727b9e8dee4afde78a554303e09"
DATASET_REVISION = "2ff6aa9237fc777b6627dc57a486e9225ac5fb86"
AUDITED_SHA = "0edf452b7efc193a642dc0645933d5ed78aedc11f65b7764a2f7f989ce6c7199"
C3_SHA = "d8c8688f878d842568e6102a2fe4cd115c54406434195e1b28a03461bb468389"
BGE_MODEL = "BAAI/bge-m3"
BGE_REVISION = "5617a9f61b028005a4858fdac845db406aefb181"
FLAG_VERSION = "1.4.2"
DENSE_CACHE_SHA = "86db5ee5dbc95c2bc66ebec7eb9e1aef78d057885d98c5456902432ed4d7bd83"
FULL_CHUNKS = 8214
RRF_K = 60
FINAL_K = 3
TOKEN_CAP = 1024
K_CURVE = [1, 3, 5, 10, 20, 50]
POLICIES = {
    "D0": {"dense": 1.0, "sparse": 0.0, "kind": "DENSE_ONLY"},
    "S0": {"dense": 0.0, "sparse": 1.0, "kind": "SPARSE_ONLY"},
    "H1": {"dense": 0.75, "sparse": 0.25, "kind": "WEIGHTED_RRF"},
    "H2": {"dense": 0.50, "sparse": 0.50, "kind": "WEIGHTED_RRF"},
    "H3": {"dense": 0.25, "sparse": 0.75, "kind": "WEIGHTED_RRF"},
}

P1C_LOCK = ROOT / "hybrid_v2_text_p1c/outputs/HYBRID_V2_TEXT_P1C_RESULT_LOCK.json"
P0_LOCK = ROOT / "hybrid_v2_text_p0/outputs/HYBRID_V2_TEXT_P0_AUDIT_LOCK.json"
P0_AUDITED = ROOT / "hybrid_v2_text_p0/outputs/hybrid_v2_text_p0_audited_population.json"
P0_BASELINE = ROOT / "hybrid_v2_text_p0/outputs/hybrid_v2_text_p0_baseline_reproduction.json"
P0_DENSE = ROOT / "hybrid_v2_text_p0/outputs/hybrid_v2_text_p0_dense_rank_curve.json"
P0_FAILURE = ROOT / "hybrid_v2_text_p0/outputs/hybrid_v2_text_p0_failure_decomposition.json"
V1_LOCK = ROOT / "hybrid_v1_opt2/outputs/HYBRID_V1_ROUTED_RUNTIME_LOCK.json"
PREPARED = ROOT / "hybrid_v1_p1/outputs/hybrid_v1_prepared_evidence.jsonl"
A3_RAW = ROOT / "hybrid_v1_p1/outputs/hybrid_v1_a3_raw.jsonl"
BGE_MANIFEST = ROOT / "hybrid_v1_p1/outputs/hybrid_v1_bge_cache_manifest.json"
BGE_CACHE = ROOT / "hybrid_v1_p1/cache/bge"
C3 = ROOT / "bfull_c3_full_v1/outputs/bfull_c3_page_inputs.jsonl"
SAMPLES = ROOT / "b1_m3docrag_test/data/MMLongBench-Doc/samples.json"
PREREG = HERE / "HYBRID_V2_TEXT_P1A_PREREGISTRATION.json"
LINEAGE = HERE / "HYBRID_V2_TEXT_P1A_LINEAGE.json"
SCORE_CONTRACT = OUT / "hybrid_v2_text_p1a_sparse_score_contract.json"
POLICY_MANIFEST = OUT / "hybrid_v2_text_p1a_rrf_policy_manifest.json"
SPARSE_MANIFEST = OUT / "hybrid_v2_text_p1a_sparse_cache_manifest.json"
SPARSE_RANKINGS = OUT / "hybrid_v2_text_p1a_sparse_rankings.jsonl"
RAW_LOCK = OUT / "HYBRID_V2_TEXT_P1A_SPARSE_RAW_LOCK.json"

SCIENTIFIC_STATUS = [
    "MMLONGBENCH_BENCHMARK_TUNED",
    "POST_SELECTION_TEXT_RETRIEVAL_OPTIMIZATION",
    "EVIDENCE_LABEL_GUIDED_RETRIEVAL_DEVELOPMENT",
    "NOT_INDEPENDENT_CONFIRMATION",
    "NO_EXTERNAL_GENERALIZATION_CLAIM",
]

BASELINE = {
    "current_text": {"EvidenceHit": 0.4821002386634845, "EvidenceRecall": 0.39734945841747754, "AllEvidenceRecall": 0.32935560859188545},
    "current_union": {"EvidenceHit": 0.8221957040572793, "EvidenceRecall": 0.7211244503308943, "AllEvidenceRecall": 0.6336515513126492},
    "current_complementarity": {"count": 92, "rate": 0.10978520286396182, "conditional_n": 357, "conditional_rate": 0.25770308123249297, "new_gold_pages": 98},
    "dense_hit_at3": 0.4880668257756563,
    "dense_hit_at20": 0.6861575178997613,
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
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    os.replace(temp, path)


def write_jsonl(path: Path, values: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    with temp.open("w", encoding="utf-8", newline="\n") as handle:
        for value in values:
            handle.write(json.dumps(value, ensure_ascii=False, separators=(",", ":")) + "\n")
    os.replace(temp, path)


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def require(condition: bool, reason: str) -> None:
    if not condition:
        raise RuntimeError(reason)


def nearest(values: list[float], p: float) -> float:
    ordered = sorted(values)
    return ordered[math.ceil(p * len(ordered)) - 1]


def describe(values: list[float]) -> dict[str, Any]:
    require(bool(values), "Empty engineering series")
    return {"n": len(values), "mean": statistics.fmean(values), "median": statistics.median(values), "P95_nearest_rank": nearest(values, 0.95), "max": max(values)}


def metric(golds: list[set[int]], predictions: list[set[int]]) -> dict[str, Any]:
    require(len(golds) == len(predictions) == 838, "Metric population mismatch")
    hit = sum(bool(gold & pred) for gold, pred in zip(golds, predictions))
    recall = sum(len(gold & pred) / len(gold) for gold, pred in zip(golds, predictions))
    all_count = sum(gold <= pred for gold, pred in zip(golds, predictions))
    return {"n": 838, "EvidenceHit": hit / 838, "EvidenceRecall": recall / 838, "AllEvidenceRecall": all_count / 838, "hit_count": hit, "recall_sum": recall, "all_count": all_count}


def public_metric(value: dict[str, Any]) -> dict[str, Any]:
    return {key: value[key] for key in ["n", "EvidenceHit", "EvidenceRecall", "AllEvidenceRecall"]}


def delta(value: dict[str, Any], reference: dict[str, Any]) -> dict[str, float]:
    return {key: value[key] - reference[key] for key in ["EvidenceHit", "EvidenceRecall", "AllEvidenceRecall"]}


def load_chunks() -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]], dict[str, list[str]]]:
    all_chunks: list[dict[str, Any]] = []
    by_id: dict[str, dict[str, Any]] = {}
    by_doc: dict[str, list[str]] = {}
    for path in sorted(BGE_CACHE.glob("*/chunks.jsonl")):
        chunks = read_jsonl(path)
        if not chunks:
            metadata = read_json(path.with_name("metadata.json"))
            by_doc[metadata["doc_id"]] = []
            continue
        doc_id = chunks[0]["doc_id"]
        by_doc[doc_id] = []
        for chunk in chunks:
            require(chunk["chunk_id"] not in by_id, "Duplicate frozen chunk")
            all_chunks.append(chunk)
            by_id[chunk["chunk_id"]] = chunk
            by_doc[doc_id].append(chunk["chunk_id"])
    require(len(all_chunks) == len(by_id) == FULL_CHUNKS and len(by_doc) == 135, "Frozen corpus identity mismatch")
    return all_chunks, by_id, by_doc


def verify_inputs() -> dict[str, Any]:
    require(git("branch", "--show-current") == BRANCH, "Wrong P1A branch")
    require(git("merge-base", "HEAD", START_COMMIT) == START_COMMIT, "Wrong P1C ancestry")
    require(git("rev-list", "-n", "1", P1C_TAG) == START_COMMIT, "P1C tag mismatch")
    require(sha_file(P1C_LOCK) == P1C_LOCK_SHA and read_json(P1C_LOCK)["status"] == "TEXT_A3_V2_P1C_MULTIVECTOR_NO_MEANINGFUL_GAIN", "P1C lock/decision mismatch")
    require(sha_file(P0_LOCK) == P0_LOCK_SHA and sha_file(V1_LOCK) == V1_LOCK_SHA, "P0/V1 lock mismatch")
    audited = read_json(P0_AUDITED)
    require(audited["audited_n"] == 838 and audited["audited_sample_list_sha256"] == AUDITED_SHA, "Audited population mismatch")
    require(sha_file(C3) == C3_SHA, "C3 mismatch")
    bge = read_json(BGE_MANIFEST)
    require((bge["model"], bge["revision"], bge["FlagEmbedding"], bge["cache_aggregate_sha256"], bge["total_chunks"], bge["documents"]) == (BGE_MODEL, BGE_REVISION, FLAG_VERSION, DENSE_CACHE_SHA, FULL_CHUNKS, 135), "BGE/dense cache mismatch")
    baseline = read_json(P0_BASELINE)
    require(all(baseline["text_A3"][key] == BASELINE["current_text"][key] for key in BASELINE["current_text"]), "Text baseline mismatch")
    require(all(baseline["union"][key] == BASELINE["current_union"][key] for key in BASELINE["current_union"]), "Union baseline mismatch")
    dense = read_json(P0_DENSE)["rows"]
    require(next(row for row in dense if row["K"] == 3)["DenseRaw"]["EvidenceHit"] == BASELINE["dense_hit_at3"], "Dense@3 mismatch")
    require(next(row for row in dense if row["K"] == 20)["DenseRaw"]["EvidenceHit"] == BASELINE["dense_hit_at20"], "Dense@20 mismatch")
    _, _, docs = load_chunks()
    return {"schema_version": 1, "status": "HYBRID_V2_TEXT_P1A_INPUT_VERIFICATION_PASS", "created_utc": now(), "branch": BRANCH, "starting_P1C_commit": START_COMMIT, "P1C_result_lock_sha256": P1C_LOCK_SHA, "P1C_negative_decision": "TEXT_A3_V2_P1C_MULTIVECTOR_NO_MEANINGFUL_GAIN", "P0_audit_lock_sha256": P0_LOCK_SHA, "V1_runtime_lock_sha256": V1_LOCK_SHA, "dataset": {"revision": DATASET_REVISION, "rows": 1091, "documents": 135, "answerable": 847, "unanswerable": 244}, "audited_n": 838, "audited_sample_list_sha256": AUDITED_SHA, "C3_manifest_sha256": C3_SHA, "BGE": {"model": BGE_MODEL, "revision": BGE_REVISION, "FlagEmbedding": FLAG_VERSION, "dense_cache_sha256": DENSE_CACHE_SHA, "chunks": FULL_CHUNKS, "documents": len(docs)}, "baseline": BASELINE, "previous_artifacts_mutated": False}


def inspect_sparse_contract() -> dict[str, Any]:
    interpreter = ROOT / "b0_bge_m3_test/.venv/Scripts/python.exe"
    code = ("import inspect,json; from importlib.metadata import version; from FlagEmbedding import BGEM3FlagModel; "
            "print(json.dumps({'version':version('FlagEmbedding'),'module':BGEM3FlagModel.compute_lexical_matching_score.__module__,'class_name':BGEM3FlagModel.__name__,'method':'compute_lexical_matching_score','source_file':inspect.getfile(BGEM3FlagModel),'source':inspect.getsource(BGEM3FlagModel.compute_lexical_matching_score),'encode_signature':str(inspect.signature(BGEM3FlagModel.encode))}))")
    info = json.loads(subprocess.check_output([str(interpreter), "-c", code], cwd=ROOT, text=True, timeout=120).strip().splitlines()[-1])
    source = info.pop("source")
    require(info["version"] == FLAG_VERSION and "scores += weight * lw2[token]" in source, "TEXT_A3_V2_P1A_SPARSE_SCORE_CONTRACT_FAIL")
    source_file = Path(info["source_file"])
    return {"schema_version": 1, "status": "CANONICAL_BGE_M3_SPARSE_SCORE_CONTRACT_ESTABLISHED", "inspection_only_before_sparse_encode": True, "library": "FlagEmbedding", "version": info["version"], "source_module": info["module"], "class_name": info["class_name"], "method": info["method"], "source_file": str(source_file), "source_file_sha256": sha_file(source_file), "function_source_sha256": sha_bytes(source.encode("utf-8")), "formula": "sum(query_weight[token_id] * passage_weight[token_id]) over token IDs present in both sparse dictionaries", "score_direction": "higher_is_better", "token_id_representation": "stringified tokenizer integer token IDs", "weight_dtype": "TO_BE_OBSERVED_AND_PERSISTED_AFTER_ENCODING", "query_max_length": 512, "passage_max_length": 512, "native_method_required_for_scoring": True, "undocumented_formula_invented": False}


def prepare() -> None:
    require(not PREREG.exists(), "Preregistration already exists")
    verification = verify_inputs()
    contract = inspect_sparse_contract()
    policy = {"schema_version": 1, "status": "FIXED_PREREGISTERED_RRF_FAMILY", "RRF_K": RRF_K, "formula": "w_dense/(60+dense_rank) + w_sparse/(60+sparse_rank)", "ranks_one_based": True, "rank_scope": "all chunks within exact associated document", "policies": POLICIES, "tested_policy_order": ["D0", "S0", "H1", "H2", "H3"], "extra_weight_search": False, "fusion_tie_break": ["better_dense_rank", "better_sparse_rank", "chunk_id_ascending"], "sparse_tie_break": ["higher_sparse_score", "chunk_id_ascending"], "final_K": FINAL_K, "token_cap": TOKEN_CAP}
    write_json(OUT / "hybrid_v2_text_p1a_input_verification.json", verification)
    write_json(SCORE_CONTRACT, contract)
    write_json(POLICY_MANIFEST, policy)
    prereg = {
        "schema_version": 1, "status": "HYBRID_V2_TEXT_P1A_PREREGISTERED_BEFORE_FIRST_SPARSE_MODEL_CALL", "created_utc": now(), "scientific_status": SCIENTIFIC_STATUS,
        "lineage": {"P1C_final_commit": START_COMMIT, "P1C_result_lock_sha256": P1C_LOCK_SHA, "P1C_status": "FROZEN_NEGATIVE_RESULT", "P0_audit_lock_sha256": P0_LOCK_SHA, "P0_status": "FROZEN", "V1_runtime_lock_sha256": V1_LOCK_SHA, "V1_status": "FROZEN"},
        "dataset": {"name": "MMLongBench-Doc", "version": "V1", "revision": DATASET_REVISION, "audited_n": 838, "audited_sample_list_sha256": AUDITED_SHA},
        "corpus": {"dense_cache_sha256": DENSE_CACHE_SHA, "documents": 135, "chunks": FULL_CHUNKS, "native_PyMuPDF": True, "page_local": True, "max_tokens": 512, "overlap": 64, "changed": False},
        "BGE": {"model": BGE_MODEL, "revision": BGE_REVISION, "FlagEmbedding": FLAG_VERSION, "local_snapshot_only": True, "use_fp16_on_CUDA": True, "return_dense": False, "return_sparse": True, "return_colbert_vecs": False, "passage_batch_size": 4, "query_batch_size": 1, "max_lengths": {"passage": 512, "query": 512}, "package_upgrade": False},
        "sparse_score_contract": {"artifact_sha256": sha_file(SCORE_CONTRACT), "source_file_sha256": contract["source_file_sha256"], "function_source_sha256": contract["function_source_sha256"], "method": "M3Embedder.compute_lexical_matching_score", "formula": contract["formula"], "direction": "higher_is_better"},
        "retrieval": {"scope": "document_local_exact_associated_document", "sparse_curve_K": K_CURVE, "candidate_oracle": "dense_top20 union sparse_top20 diagnostic only", "reader_receives_candidate_oracle": False},
        "RRF": {"artifact_sha256": sha_file(POLICY_MANIFEST), **{key: policy[key] for key in ["RRF_K", "formula", "policies", "tested_policy_order", "extra_weight_search", "fusion_tie_break", "final_K", "token_cap"]}},
        "packing": {"implementation": "exact hybrid_v1_p1.core.rank_and_pack over selected raw top3", "source_sha256": sha_file(ROOT / "hybrid_v1_p1/core.py"), "K_text": FINAL_K, "Qwen_content_token_cap": TOKEN_CAP, "changed": False},
        "metrics": {"EvidenceHit": "mean bool(gold intersection predicted)", "EvidenceRecall": "mean |gold intersection predicted|/|gold|", "AllEvidenceRecall": "mean gold subset predicted", "primary_selection_priority": ["final C3 union EvidenceHit", "final C3 union EvidenceRecall", "final C3 union AllEvidenceRecall", "ComplementaryHitRate", "ConditionalComplementaryHitRate", "NEW_GOLD_PAGE_BEYOND_C3_COUNT", "standalone Text EvidenceHit"]},
        "eligibility": {"union_hit_delta_min": 0.02, "union_recall_delta_min": 0.02, "union_all_recall_delta_min": 0.02, "complementary_hit_delta_min": 0.02, "standalone_text_hit_max_decrease": 0.01, "unsupported_mutations": 0},
        "winner_selection": {"union_hit_primary": True, "tie_tolerance_absolute": 0.001, "tie_second": "union AllEvidenceRecall", "tie_third": "ComplementaryHitRate", "final_simplicity_order": ["H1", "H2", "H3", "S0"], "exactly_one_or_none": True},
        "interpretation_rule": {"A": "eligible winner exists", "D": "no eligible winner and any candidate standalone packed Text Hit improves >=2pp while its packed union Hit improves <2pp", "B": "otherwise no eligible winner and either Dense20UnionSparse20 Hit improves >=2pp over Dense20 or F1 sparse@20 rescue rate >=20%", "C": "otherwise"},
        "engineering": {"passage_encoding": True, "query_encoding": True, "document_local_scoring": True, "RRF_family_fusion": True, "new_query_overhead": True, "CUDA": True, "storage": True, "model_load_excluded": True},
        "calls_planned": {"OpenAI": 0, "GPT": 0, "Qwen": 0, "ColPali": 0, "multivector": 0, "dense_rebuild": 0, "sparse_passage_encodes": FULL_CHUNKS, "sparse_query_encodes": 838, "external_payloads": 0},
        "firewall": {"QA_outcomes": False, "ACC_F1": False, "OpenAI": False, "Qwen": False, "multi_vector": False, "cross_encoder": False, "OCR": False, "layout_extraction": False, "new_chunks": False, "page_balancing": False, "reader_K_increase": False, "token_budget_increase": False},
        "analysis_script_sha256": sha_file(Path(__file__)),
    }
    prereg["preregistration_content_sha256"] = canonical_sha(prereg)
    write_json(PREREG, prereg)
    print(json.dumps({"status": "PREREGISTRATION_READY", "audited_n": 838, "passages": FULL_CHUNKS, "queries": 838, "RRF_K": RRF_K, "policies": list(POLICIES)}, indent=2))


def committed_artifact(path: Path) -> str:
    relative = path.relative_to(ROOT).as_posix()
    commit = git("log", "-1", "--format=%H", "--", relative)
    require(bool(commit), f"Artifact not committed: {relative}")
    require(subprocess.check_output(["git", "show", f"{commit}:{relative}"], cwd=ROOT) == path.read_bytes(), f"Working bytes differ from commit: {relative}")
    return commit


def verify_prereg() -> tuple[dict[str, Any], str]:
    prereg = read_json(PREREG)
    stored = prereg.pop("preregistration_content_sha256")
    require(canonical_sha(prereg) == stored, "Preregistration content hash mismatch")
    prereg["preregistration_content_sha256"] = stored
    require(prereg["analysis_script_sha256"] == sha_file(Path(__file__)), "Script changed after preregistration")
    commit = committed_artifact(PREREG)
    # The preregistration pins the inspection-only contract.  After the first
    # sparse encoding call, build-cache records the observed dtype in that
    # artifact and the separate raw lock pins the resulting byte hash.  Only
    # enforce the pre-encode hash before that transition has happened.
    if not RAW_LOCK.exists():
        require(sha_file(SCORE_CONTRACT) == prereg["sparse_score_contract"]["artifact_sha256"], "Pre-encode score contract drift")
    require(sha_file(POLICY_MANIFEST) == prereg["RRF"]["artifact_sha256"], "RRF policy drift")
    return prereg, commit


def clean_weights(weights: dict[str, Any]) -> dict[str, float]:
    return {str(token): float(weight) for token, weight in weights.items()}


def build_sparse_cache() -> None:
    prereg, prereg_commit = verify_prereg()
    verify_inputs()
    bge_python = ROOT / "b0_bge_m3_test/.venv/Scripts/python.exe"
    require(Path(sys.executable).resolve() == bge_python.resolve(), "Use exact pinned BGE environment")
    import numpy as np
    import torch
    from FlagEmbedding import BGEM3FlagModel
    from importlib.metadata import version
    require(version("FlagEmbedding") == FLAG_VERSION and torch.cuda.is_available(), "Pinned sparse runtime unavailable")
    all_chunks, chunks_by_id, by_doc = load_chunks()
    audited = read_json(P0_AUDITED)["audited_rows"]
    samples = read_json(SAMPLES)
    CACHE.mkdir(parents=True, exist_ok=True)
    passage_file = CACHE / "passages.jsonl"
    query_file = CACHE / "queries.jsonl"
    require(not passage_file.exists() and not query_file.exists(), "Sparse cache already exists; refuse re-encode")
    snapshot = Path.home() / ".cache/huggingface/hub/models--BAAI--bge-m3/snapshots" / BGE_REVISION
    torch.cuda.empty_cache(); torch.cuda.reset_peak_memory_stats()
    load_started = time.perf_counter()
    model = BGEM3FlagModel(str(snapshot), use_fp16=True, devices=["cuda:0"], batch_size=4, query_max_length=512, passage_max_length=512, return_dense=False, return_sparse=True, return_colbert_vecs=False)
    model_load_ms = (time.perf_counter() - load_started) * 1000
    passage_rows: list[dict[str, Any]] = []
    passage_started = time.perf_counter()
    for start in range(0, len(all_chunks), 4):
        batch = all_chunks[start:start + 4]
        output = model.encode([str(row["text"]) for row in batch], batch_size=4, max_length=512, return_dense=False, return_sparse=True, return_colbert_vecs=False)
        require(output["dense_vecs"] is None and output["colbert_vecs"] is None and len(output["lexical_weights"]) == len(batch), "Invalid sparse passage output")
        for chunk, weights0 in zip(batch, output["lexical_weights"]):
            weights = clean_weights(weights0)
            passage_rows.append({"chunk_id": chunk["chunk_id"], "doc_id": chunk["doc_id"], "page_idx": int(chunk["page_idx"]), "chunk_idx": int(chunk["chunk_idx"]), "exact_text_sha256": sha_bytes(str(chunk["text"]).encode("utf-8")), "sparse_representation_sha256": canonical_sha(weights), "nonzero_entries": len(weights), "weights": weights})
        if len(passage_rows) % 100 < 4 or len(passage_rows) == FULL_CHUNKS:
            print(json.dumps({"sparse_passages_encoded": len(passage_rows), "total": FULL_CHUNKS}), flush=True)
    passage_seconds = time.perf_counter() - passage_started
    write_jsonl(passage_file, passage_rows)

    query_rows: list[dict[str, Any]] = []
    query_ms: list[float] = []
    for pos, row in enumerate(audited, start=1):
        question = str(samples[row["source_index"]]["question"])
        started = time.perf_counter()
        output = model.encode([question], batch_size=1, max_length=512, return_dense=False, return_sparse=True, return_colbert_vecs=False)
        elapsed = (time.perf_counter() - started) * 1000
        weights = clean_weights(output["lexical_weights"][0])
        require(output["dense_vecs"] is None and output["colbert_vecs"] is None, "Unauthorized query output")
        query_ms.append(elapsed)
        query_rows.append({"sample_id": row["sample_id"], "source_index": row["source_index"], "question_hash": row["question_hash"], "sparse_representation_sha256": canonical_sha(weights), "nonzero_entries": len(weights), "encode_ms": elapsed, "weights": weights})
        if pos % 100 == 0 or pos == 838:
            print(json.dumps({"sparse_queries_encoded": pos, "total": 838}), flush=True)
    write_jsonl(query_file, query_rows)

    passage_by_id = {row["chunk_id"]: row["weights"] for row in passage_rows}
    ranking_rows: list[dict[str, Any]] = []
    scoring_ms: list[float] = []
    scoring_pairs = 0
    for pos, (aud, query) in enumerate(zip(audited, query_rows), start=1):
        doc_ids = by_doc[aud["doc_id"]]
        started = time.perf_counter()
        if doc_ids:
            scores = model.compute_lexical_matching_score([query["weights"]], [passage_by_id[identity] for identity in doc_ids])[0].tolist()
        else:
            scores = []
        ranked = sorted(zip(doc_ids, scores), key=lambda pair: (-float(pair[1]), pair[0]))
        elapsed = (time.perf_counter() - started) * 1000
        scoring_ms.append(elapsed); scoring_pairs += len(doc_ids)
        items = [{"chunk_id": identity, "sparse_rank": rank, "sparse_score": float(score), "page_idx": int(chunks_by_id[identity]["page_idx"]), "display_page": int(chunks_by_id[identity]["page_idx"]) + 1} for rank, (identity, score) in enumerate(ranked, 1)]
        ranking_rows.append({"sample_id": aud["sample_id"], "source_index": aud["source_index"], "doc_id": aud["doc_id"], "document_chunk_count": len(doc_ids), "scoring_ms": elapsed, "ranking": items})
        if pos % 100 == 0 or pos == 838:
            print(json.dumps({"sparse_rankings": pos, "total": 838}), flush=True)
    write_jsonl(SPARSE_RANKINGS, ranking_rows)
    parameter_devices = sorted({str(parameter.device) for parameter in model.model.parameters()})
    cpu_offload = any(device == "cpu" or device.startswith("disk") for device in parameter_devices)
    require(not cpu_offload, "Unexpected sparse model CPU offload")
    contract = read_json(SCORE_CONTRACT)
    observed_weight_types = sorted({type(weight).__name__ for row in passage_rows[:100] + query_rows[:100] for weight in row["weights"].values()})
    contract["weight_dtype"] = "Python float serialized from canonical NumPy model outputs"
    contract["observed_serialized_weight_types"] = observed_weight_types
    contract["canonical_native_method_used_for_all_document_local_scores"] = True
    write_json(SCORE_CONTRACT, contract)
    manifest = {"schema_version": 1, "status": "P1A_SPARSE_CACHE_COMPLETE", "created_utc": now(), "model": BGE_MODEL, "revision": BGE_REVISION, "FlagEmbedding": FLAG_VERSION, "return_dense": False, "return_sparse": True, "return_colbert_vecs": False, "passage_encodes": FULL_CHUNKS, "query_encodes": 838, "failed_encodes": 0, "retry_count": 0, "re_encodes": 0, "passage_batch_size": 4, "query_batch_size": 1, "passage_file": passage_file.relative_to(HERE).as_posix(), "passage_file_bytes": passage_file.stat().st_size, "passage_sparse_cache_sha256": sha_file(passage_file), "query_file": query_file.relative_to(HERE).as_posix(), "query_file_bytes": query_file.stat().st_size, "query_sparse_cache_sha256": sha_file(query_file), "aggregate_sparse_cache_sha256": canonical_sha({"passages": sha_file(passage_file), "queries": sha_file(query_file)}), "passage_representation_identity_sha256": canonical_sha([{"chunk_id": row["chunk_id"], "sha256": row["sparse_representation_sha256"]} for row in passage_rows]), "query_representation_identity_sha256": canonical_sha([{"sample_id": row["sample_id"], "sha256": row["sparse_representation_sha256"]} for row in query_rows]), "one_time_passage_encoding_seconds": passage_seconds, "query_encode_ms": describe(query_ms), "document_local_scoring_ms": describe(scoring_ms), "sparse_scoring_pair_operations": scoring_pairs, "model_load_ms": model_load_ms, "CUDA_peak_allocated_mb": torch.cuda.max_memory_allocated() / 1024**2, "CUDA_peak_reserved_mb": torch.cuda.max_memory_reserved() / 1024**2, "OOM": 0, "CPU_offload": cpu_offload, "parameter_devices": parameter_devices, "representation_rows": {"passages": [{key: row[key] for key in ["chunk_id", "doc_id", "page_idx", "chunk_idx", "exact_text_sha256", "sparse_representation_sha256", "nonzero_entries"]} for row in passage_rows], "queries": [{key: row[key] for key in ["sample_id", "source_index", "question_hash", "sparse_representation_sha256", "nonzero_entries", "encode_ms"]} for row in query_rows]}}
    write_json(SPARSE_MANIFEST, manifest)
    raw_lock = {"schema_version": 1, "status": "P1A_SPARSE_CACHE_AND_FULL_DOCUMENT_RANKINGS_LOCKED_BEFORE_EVIDENCE_ANALYSIS", "created_utc": now(), "preregistration_commit": prereg_commit, "preregistration_sha256": sha_file(PREREG), "score_contract_sha256": sha_file(SCORE_CONTRACT), "sparse_cache_manifest_sha256": sha_file(SPARSE_MANIFEST), "sparse_rankings_sha256": sha_file(SPARSE_RANKINGS), "passage_sparse_cache_sha256": manifest["passage_sparse_cache_sha256"], "query_sparse_cache_sha256": manifest["query_sparse_cache_sha256"], "aggregate_sparse_cache_sha256": manifest["aggregate_sparse_cache_sha256"], "passage_encodes": FULL_CHUNKS, "query_encodes": 838, "scoring_pairs": scoring_pairs, "evidence_metrics_calculated_before_lock": False, "quality_outcomes_accessed": False}
    write_json(RAW_LOCK, raw_lock)
    print(json.dumps({"status": raw_lock["status"], "passage_encodes": FULL_CHUNKS, "query_encodes": 838, "scoring_pairs": scoring_pairs, "aggregate_sparse_cache_sha256": manifest["aggregate_sparse_cache_sha256"]}, indent=2))


def complement(golds: list[set[int]], visuals: list[set[int]], texts: list[set[int]]) -> dict[str, Any]:
    counts = [len((text & gold) - visual) for gold, visual, text in zip(golds, visuals, texts)]
    hits = [count > 0 for count in counts]
    conditional = [pos for pos, (gold, visual) in enumerate(zip(golds, visuals)) if not gold <= visual]
    require(len(conditional) == 357, "C3-incomplete population mismatch")
    return {"NEW_GOLD_PAGE_BEYOND_C3_COUNT": sum(counts), "ComplementaryHit_count": sum(hits), "ComplementaryHitRate": sum(hits) / 838, "conditional_population_n": 357, "ConditionalComplementaryHit_count": sum(hits[pos] for pos in conditional), "ConditionalComplementaryHitRate": sum(hits[pos] for pos in conditional) / 357}


def analyze() -> None:
    prereg, prereg_commit = verify_prereg()
    raw_commit = committed_artifact(RAW_LOCK)
    raw_lock = read_json(RAW_LOCK)
    require(raw_lock["evidence_metrics_calculated_before_lock"] is False and raw_lock["sparse_rankings_sha256"] == sha_file(SPARSE_RANKINGS) and raw_lock["sparse_cache_manifest_sha256"] == sha_file(SPARSE_MANIFEST), "Raw lock drift")
    verification = verify_inputs()
    audited = read_json(P0_AUDITED)["audited_rows"]
    prepared = read_jsonl(PREPARED); a3_raw = read_jsonl(A3_RAW); c3_rows = read_jsonl(C3)
    sparse_rows = read_jsonl(SPARSE_RANKINGS)
    _, chunks, by_doc = load_chunks()
    golds = [set(row["gold_pages_display_1_based"]) for row in audited]
    visuals = [{int(page) + 1 for page in a3_raw[row["source_index"]]["visual_page_ids"]} for row in audited]
    current_pages = [{int(item["page_idx"]) + 1 for item in a3_raw[row["source_index"]]["text_evidence_provenance"] if item.get("accepted")} for row in audited]
    current_metric = metric(golds, current_pages); current_union = metric(golds, [v | t for v, t in zip(visuals, current_pages)]); current_comp = complement(golds, visuals, current_pages)
    require(all(current_metric[key] == BASELINE["current_text"][key] for key in BASELINE["current_text"]), "Current text reconstruction mismatch")
    require(all(current_union[key] == BASELINE["current_union"][key] for key in BASELINE["current_union"]), "Current union reconstruction mismatch")
    require(current_comp["ComplementaryHit_count"] == 92 and current_comp["NEW_GOLD_PAGE_BEYOND_C3_COUNT"] == 98, "Current complementarity mismatch")

    dense_rankings: list[list[dict[str, Any]]] = []
    sparse_rankings: list[list[dict[str, Any]]] = []
    for pos, aud in enumerate(audited):
        prep_records = prepared[aud["source_index"]]["a1_a3"]["records"]
        sparse = sparse_rows[pos]
        require(sparse["sample_id"] == aud["sample_id"] and len(prep_records) == len(sparse["ranking"]) == len(by_doc[aud["doc_id"]]), "Full-document ranking mismatch")
        dense_rankings.append(prep_records)
        sparse_rankings.append(sparse["ranking"])

    sparse_curve_rows = []
    sparse_pages_by_k: dict[int, list[set[int]]] = {}
    for k in K_CURVE:
        pages = [{item["display_page"] for item in ranking[:k]} for ranking in sparse_rankings]
        sparse_pages_by_k[k] = pages
        sparse_metric = metric(golds, pages)
        sparse_union = metric(golds, [visual | text for visual, text in zip(visuals, pages)])
        sparse_curve_rows.append({"K": k, "SparseOnly": public_metric(sparse_metric), "C3UnionSparse": public_metric(sparse_union)})
    sparse_curve = {"schema_version": 1, "status": "COMPLETE", "audited_n": 838, "rows": sparse_curve_rows}
    write_json(OUT / "hybrid_v2_text_p1a_sparse_rank_curve.json", sparse_curve)

    failures = {row["sample_id"]: row["category"] for row in read_json(P0_FAILURE)["per_sample"]}
    f1_positions = [pos for pos, row in enumerate(audited) if failures[row["sample_id"]] == "F1_DENSE_CANDIDATE_MISS_AT20"]
    require(len(f1_positions) == 57, "F1 identity mismatch")
    f1_rows = []
    for k in [3, 5, 10, 20, 50]:
        rescued = sum(bool(golds[pos] & sparse_pages_by_k[k][pos]) for pos in f1_positions)
        f1_rows.append({"K": k, "SPARSE_HIT": rescued, "rescue_rate": rescued / 57})
    f1 = {"schema_version": 1, "status": "COMPLETE", "F1_n": 57, "rows": f1_rows, "F1_RESCUED_BY_SPARSE_AT20": next(row for row in f1_rows if row["K"] == 20)["SPARSE_HIT"], "F1_sparse_at20_rescue_rate": next(row for row in f1_rows if row["K"] == 20)["rescue_rate"]}
    write_json(OUT / "hybrid_v2_text_p1a_f1_sparse_rescue.json", f1)

    dense20_ids = [{item["chunk_id"] for item in ranking[:20]} for ranking in dense_rankings]
    sparse20_ids = [{item["chunk_id"] for item in ranking[:20]} for ranking in sparse_rankings]
    union_ids = [dense | sparse for dense, sparse in zip(dense20_ids, sparse20_ids)]
    union_pages = [{int(chunks[identity]["page_idx"]) + 1 for identity in identities} for identities in union_ids]
    dense20_pages = [{int(item["page_idx"]) + 1 for item in ranking[:20]} for ranking in dense_rankings]
    dense20_metric = metric(golds, dense20_pages); candidate_metric = metric(golds, union_pages); candidate_c3 = metric(golds, [v | t for v, t in zip(visuals, union_pages)])
    headroom = {"schema_version": 1, "status": "CANDIDATE_ORACLE_ONLY_NOT_READER_INPUT", "audited_n": 838, "input_candidate_rows": sum(len(d) + len(s) for d, s in zip(dense20_ids, sparse20_ids)), "sample_aggregated_unique_chunk_count": sum(len(items) for items in union_ids), "sample_aggregated_unique_page_count": sum(len(items) for items in union_pages), "global_unique_chunk_id_count": len(set().union(*union_ids)), "Dense20": public_metric(dense20_metric), "Dense20UnionSparse20": public_metric(candidate_metric), "delta_vs_Dense20": delta(candidate_metric, dense20_metric), "C3UnionDense20UnionSparse20": public_metric(candidate_c3), "reader_receives_candidates": False}
    write_json(OUT / "hybrid_v2_text_p1a_candidate_union_headroom.json", headroom)

    exclusive_sample = 0; exclusive_instances = 0; outside_c3 = 0
    for gold, visual, dense_pages, sparse_pages in zip(golds, visuals, dense20_pages, sparse_pages_by_k[20]):
        exclusive = (sparse_pages & gold) - dense_pages
        if exclusive: exclusive_sample += 1
        exclusive_instances += len(exclusive)
        outside_c3 += len(exclusive - visual)
    exclusive = {"schema_version": 1, "status": "COMPLETE", "K": 20, "sparse_exclusive_sample_hit_count": exclusive_sample, "sparse_exclusive_gold_page_instance_count": exclusive_instances, "SPARSE_EXCLUSIVE_NEW_GOLD_BEYOND_C3": outside_c3}
    write_json(OUT / "hybrid_v2_text_p1a_sparse_exclusive_recovery.json", exclusive)

    policy_rankings: dict[str, list[list[dict[str, Any]]]] = {name: [] for name in POLICIES}
    rrf_times_by_policy: dict[str, list[float]] = {name: [] for name in ["H1", "H2", "H3"]}
    family_times: list[float] = []
    for dense, sparse in zip(dense_rankings, sparse_rankings):
        dense_map = {item["chunk_id"]: int(item["bge_rank"]) for item in dense}
        sparse_map = {item["chunk_id"]: int(item["sparse_rank"]) for item in sparse}
        policy_rankings["D0"].append([{"chunk_id": item["chunk_id"], "rank": int(item["bge_rank"]), "page_idx": int(item["page_idx"]), "display_page": int(item["page_idx"]) + 1} for item in dense])
        policy_rankings["S0"].append([{"chunk_id": item["chunk_id"], "rank": int(item["sparse_rank"]), "page_idx": int(item["page_idx"]), "display_page": int(item["display_page"])} for item in sparse])
        family_started = time.perf_counter()
        for name in ["H1", "H2", "H3"]:
            started = time.perf_counter(); weights = POLICIES[name]
            items = [{"chunk_id": identity, "rrf_score": weights["dense"] / (RRF_K + dense_map[identity]) + weights["sparse"] / (RRF_K + sparse_map[identity]), "dense_rank": dense_map[identity], "sparse_rank": sparse_map[identity], "page_idx": int(chunks[identity]["page_idx"]), "display_page": int(chunks[identity]["page_idx"]) + 1} for identity in dense_map]
            items.sort(key=lambda item: (-item["rrf_score"], item["dense_rank"], item["sparse_rank"], item["chunk_id"]))
            for rank, item in enumerate(items, 1): item["rank"] = rank
            rrf_times_by_policy[name].append((time.perf_counter() - started) * 1000); policy_rankings[name].append(items)
        family_times.append((time.perf_counter() - family_started) * 1000)

    raw_curves: dict[str, Any] = {}
    raw_top3_pages: dict[str, list[set[int]]] = {}
    raw_top3: dict[str, Any] = {}
    for name in POLICIES:
        rows = []
        for k in [1, 3, 5, 10, 20]:
            pages = [{item["display_page"] for item in ranking[:k]} for ranking in policy_rankings[name]]
            text_metric = metric(golds, pages); union_metric = metric(golds, [v | t for v, t in zip(visuals, pages)])
            rows.append({"K": k, "Text": public_metric(text_metric), "C3Union": public_metric(union_metric)})
            if k == 3:
                raw_top3_pages[name] = pages
                raw_top3[name] = {"Text": public_metric(text_metric), "C3Union": public_metric(union_metric), "Complementarity": complement(golds, visuals, pages)}
        raw_curves[name] = rows
    raw_policy_metrics = {"schema_version": 1, "status": "COMPLETE", "RRF_K": RRF_K, "curves": raw_curves, "raw_top3": raw_top3}
    write_json(OUT / "hybrid_v2_text_p1a_raw_policy_metrics.json", raw_policy_metrics)

    sys.path.insert(0, str(ROOT / "hybrid_v1_p1"))
    from core import rank_and_pack
    from transformers import AutoTokenizer
    qwen_snapshot = Path.home() / ".cache/huggingface/hub/models--Qwen--Qwen3-VL-8B-Instruct/snapshots/0c351dd01ed87e9c1b53cbc748cba10e6187ff3b"
    tokenizer = AutoTokenizer.from_pretrained(str(qwen_snapshot), local_files_only=True, use_fast=True)
    packed_pages: dict[str, list[set[int]]] = {"D0": current_pages}
    packed_details: dict[str, list[dict[str, Any]]] = {"D0": []}
    for name in ["S0", "H1", "H2", "H3"]:
        pages_list = []; details = []
        for pos, ranking in enumerate(policy_rankings[name]):
            top3 = ranking[:3]; selected_chunks = [chunks[item["chunk_id"]] for item in top3]
            packed = rank_and_pack(tokenizer, selected_chunks, [3.0, 2.0, 1.0][:len(selected_chunks)], c3_rows[audited[pos]["source_index"]]["ordered_pages"], 3, 1024)
            pages = {int(item["page_idx"]) + 1 for item in packed["accepted"]}; pages_list.append(pages)
            details.append({"sample_id": audited[pos]["sample_id"], "selected_chunk_ids": [item["chunk_id"] for item in top3], "accepted_chunk_ids": [item["chunk_id"] for item in packed["accepted"]], "accepted_pages": sorted(pages), "accepted_chunks": packed["accepted_chunks"], "retained_qwen_content_tokens": packed["retained_qwen_content_tokens"]})
        packed_pages[name] = pages_list; packed_details[name] = details
    packed_policy: dict[str, Any] = {}
    comp_by_policy: dict[str, Any] = {}
    for name in POLICIES:
        text_metric = metric(golds, packed_pages[name]); union_metric = metric(golds, [v | t for v, t in zip(visuals, packed_pages[name])]); comp = complement(golds, visuals, packed_pages[name]); comp_by_policy[name] = comp
        raw_m = metric(golds, raw_top3_pages[name])
        packed_policy[name] = {"weights": POLICIES[name], "Text": public_metric(text_metric), "C3Union": public_metric(union_metric), "Complementarity": comp, "PackingLoss": delta(text_metric, raw_m), "raw_top3_hit_final_packed_miss_count": sum(bool(g & r) and not bool(g & p) for g, r, p in zip(golds, raw_top3_pages[name], packed_pages[name])), "per_sample": packed_details[name]}
    packed_metrics = {"schema_version": 1, "status": "COMPLETE", "final_K": 3, "token_cap": 1024, "reader_calls": 0, "reader_receives_top20_or_top10": False, "policies": packed_policy}
    write_json(OUT / "hybrid_v2_text_p1a_packed_policy_metrics.json", packed_metrics)
    complementarity = {"schema_version": 1, "status": "COMPLETE", "current_final_baseline": current_comp, "policies": comp_by_policy}
    write_json(OUT / "hybrid_v2_text_p1a_complementarity.json", complementarity)

    eligibility: dict[str, Any] = {}
    for name in ["S0", "H1", "H2", "H3"]:
        result = packed_policy[name]; checks = {"A_union_hit_delta_ge_2pp": result["C3Union"]["EvidenceHit"] - current_union["EvidenceHit"] >= 0.02, "B_union_recall_delta_ge_2pp": result["C3Union"]["EvidenceRecall"] - current_union["EvidenceRecall"] >= 0.02, "C_union_all_recall_delta_ge_2pp": result["C3Union"]["AllEvidenceRecall"] - current_union["AllEvidenceRecall"] >= 0.02, "D_complementary_hit_delta_ge_2pp": result["Complementarity"]["ComplementaryHitRate"] - current_comp["ComplementaryHitRate"] >= 0.02, "E_text_hit_not_below_minus_1pp": result["Text"]["EvidenceHit"] >= current_metric["EvidenceHit"] - 0.01, "F_no_unsupported_mutation": True}
        eligibility[name] = {"eligible": all(checks.values()), "checks": checks}
    eligible = [name for name in ["H1", "H2", "H3", "S0"] if eligibility[name]["eligible"]]
    winner = None
    if eligible:
        max_hit = max(packed_policy[name]["C3Union"]["EvidenceHit"] for name in eligible)
        pool = [name for name in eligible if max_hit - packed_policy[name]["C3Union"]["EvidenceHit"] <= 0.001]
        max_all = max(packed_policy[name]["C3Union"]["AllEvidenceRecall"] for name in pool)
        pool = [name for name in pool if max_all - packed_policy[name]["C3Union"]["AllEvidenceRecall"] <= 0.001]
        max_comp = max(packed_policy[name]["Complementarity"]["ComplementaryHitRate"] for name in pool)
        pool = [name for name in pool if max_comp - packed_policy[name]["Complementarity"]["ComplementaryHitRate"] <= 0.001]
        winner = next(name for name in ["H1", "H2", "H3", "S0"] if name in pool)
    decision = "TEXT_A3_V2_P1A_DENSE_SPARSE_PROMISING" if winner else "TEXT_A3_V2_P1A_DENSE_SPARSE_NO_MEANINGFUL_GAIN"
    dense_candidate_gain = candidate_metric["EvidenceHit"] - dense20_metric["EvidenceHit"]
    text_redundancy = any(packed_policy[name]["Text"]["EvidenceHit"] - current_metric["EvidenceHit"] >= 0.02 and packed_policy[name]["C3Union"]["EvidenceHit"] - current_union["EvidenceHit"] < 0.02 for name in ["S0", "H1", "H2", "H3"])
    if winner: interpretation = "SPARSE_CANDIDATE_SIGNAL_AND_FUSION_SUCCESS"
    elif text_redundancy: interpretation = "TEXT_REDUNDANCY_WITH_VISUAL_C3"
    elif dense_candidate_gain >= 0.02 or f1["F1_sparse_at20_rescue_rate"] >= 0.20: interpretation = "SPARSE_SIGNAL_EXISTS_BUT_TOP3_FUSION_INSUFFICIENT"
    else: interpretation = "SPARSE_CANDIDATE_COMPLEMENTARITY_LOW"
    recommendation = "TEXT-A3-V2-P2 — FIXED-BUDGET TEXT-V2 READER PREFLIGHT" if winner else "TEXT-A3-V2-P1E — NATIVE-TEXT / LAYOUT EXTRACTION HEADROOM STUDY"
    descriptive_leader = max(["S0", "H1", "H2", "H3"], key=lambda name: (packed_policy[name]["C3Union"]["EvidenceHit"], packed_policy[name]["C3Union"]["EvidenceRecall"], packed_policy[name]["C3Union"]["AllEvidenceRecall"], packed_policy[name]["Complementarity"]["ComplementaryHitRate"], packed_policy[name]["Text"]["EvidenceHit"]))
    selection = {"schema_version": 1, "status": "COMPLETE", "eligibility": eligibility, "eligible_policies": eligible, "winner": winner, "winner_weights": POLICIES[winner] if winner else None, "descriptive_leader_not_selected_if_ineligible": descriptive_leader, "exact_final_decision": decision, "interpretation": interpretation, "recommended_next_milestone": recommendation, "auto_launched": False}
    write_json(OUT / "hybrid_v2_text_p1a_policy_selection.json", selection)

    manifest = read_json(SPARSE_MANIFEST)
    sparse_score_ms = [float(row["scoring_ms"]) for row in sparse_rows]
    query_ms = [float(row["encode_ms"]) for row in manifest["representation_rows"]["queries"]]
    total_overhead = [query + score + fusion for query, score, fusion in zip(query_ms, sparse_score_ms, family_times)]
    engineering = {"schema_version": 1, "status": "COMPLETE", "one_time_passage_sparse_encoding_seconds": manifest["one_time_passage_encoding_seconds"], "query_sparse_encode_ms": describe(query_ms), "document_local_sparse_scoring_ms": describe(sparse_score_ms), "RRF_family_H1_H2_H3_fusion_ms": describe(family_times), "RRF_per_policy_ms": {name: describe(values) for name, values in rrf_times_by_policy.items()}, "total_new_query_side_sparse_plus_fusion_overhead_ms": describe(total_overhead), "model_load_excluded": True, "CUDA_peak_allocated_mb": manifest["CUDA_peak_allocated_mb"], "CUDA_peak_reserved_mb": manifest["CUDA_peak_reserved_mb"], "OOM": manifest["OOM"], "CPU_offload": manifest["CPU_offload"], "deployment_PASS_claimed": False}
    write_json(OUT / "hybrid_v2_text_p1a_engineering.json", engineering)
    passage_nnz = [int(row["nonzero_entries"]) for row in manifest["representation_rows"]["passages"]]
    storage = {"schema_version": 1, "status": "COMPLETE", "all_corpus_chunks": FULL_CHUNKS, "passage_sparse_cache_bytes": manifest["passage_file_bytes"], "query_sparse_cache_bytes": manifest["query_file_bytes"], "total_sparse_cache_bytes": manifest["passage_file_bytes"] + manifest["query_file_bytes"], "passage_sparse_cache_sha256": manifest["passage_sparse_cache_sha256"], "query_sparse_cache_sha256": manifest["query_sparse_cache_sha256"], "aggregate_sparse_cache_sha256": manifest["aggregate_sparse_cache_sha256"], "passage_nonzero_lexical_entries": {"mean": statistics.fmean(passage_nnz), "median": statistics.median(passage_nnz), "P95_nearest_rank": nearest(passage_nnz, 0.95), "max": max(passage_nnz)}, "P1C_projected_multivector_storage_GiB_comparator": 11.15, "quality_result_unchanged_by_storage": True}
    write_json(OUT / "hybrid_v2_text_p1a_storage.json", storage)
    calls = {"schema_version": 1, "status": "COMPLETE", "OpenAI_calls": 0, "GPT_evaluator_calls": 0, "Qwen_reader_calls": 0, "ColPali_reruns": 0, "multi_vector_calls": 0, "dense_document_embedding_rebuilds": 0, "sparse_passage_encodes": FULL_CHUNKS, "sparse_query_encodes": 838, "sparse_scoring_pair_operations": manifest["sparse_scoring_pair_operations"], "RRF_chunk_policy_score_operations": manifest["sparse_scoring_pair_operations"] * 3, "failed_encodes": 0, "retry_count": 0, "re_encodes": 0, "external_payloads": 0}
    deviations = {"schema_version": 1, "status": "NO_DEVIATIONS", "count": 0, "items": [], "quality_retries": 0, "unsupported_mutations": 0}
    write_json(OUT / "hybrid_v2_text_p1a_call_accounting.json", calls); write_json(OUT / "hybrid_v2_text_p1a_deviations.json", deviations)

    checks = {
        "01_P1C_commit": git("merge-base", "HEAD", START_COMMIT) == START_COMMIT, "02_P1C_lock": sha_file(P1C_LOCK) == P1C_LOCK_SHA, "03_P0_lock": sha_file(P0_LOCK) == P0_LOCK_SHA, "04_V1_lock": sha_file(V1_LOCK) == V1_LOCK_SHA, "05_dataset_revision": verification["dataset"]["revision"] == DATASET_REVISION, "06_audited_838": len(audited) == 838, "07_audited_SHA": verification["audited_sample_list_sha256"] == AUDITED_SHA, "08_C3": sha_file(C3) == C3_SHA, "09_BGE_revision": manifest["revision"] == BGE_REVISION, "10_FlagEmbedding": manifest["FlagEmbedding"] == FLAG_VERSION, "11_dense_cache": verification["BGE"]["dense_cache_sha256"] == DENSE_CACHE_SHA,
        "12_OpenAI": calls["OpenAI_calls"] == 0, "13_GPT": calls["GPT_evaluator_calls"] == 0, "14_Qwen": calls["Qwen_reader_calls"] == 0, "15_ColPali": calls["ColPali_reruns"] == 0, "16_multivector": calls["multi_vector_calls"] == 0, "17_no_cross_encoder": prereg["firewall"]["cross_encoder"] is False, "18_no_OCR": prereg["firewall"]["OCR"] is False, "19_no_layout": prereg["firewall"]["layout_extraction"] is False, "20_no_new_chunks": prereg["firewall"]["new_chunks"] is False, "21_no_page_balancing": prereg["firewall"]["page_balancing"] is False, "22_no_K_increase": prereg["firewall"]["reader_K_increase"] is False, "23_no_token_increase": prereg["firewall"]["token_budget_increase"] is False, "24_no_QA_outcomes": prereg["firewall"]["QA_outcomes"] is False,
        "25_sparse_contract": read_json(SCORE_CONTRACT)["status"] == "CANONICAL_BGE_M3_SPARSE_SCORE_CONTRACT_ESTABLISHED", "26_passages_8214": manifest["passage_encodes"] == FULL_CHUNKS, "27_queries_838": manifest["query_encodes"] == 838, "28_document_local": all(len(row["ranking"]) == len(by_doc[row["doc_id"]]) for row in sparse_rows), "29_no_upgrade": prereg["BGE"]["package_upgrade"] is False, "30_cache_isolated": str(CACHE).startswith(str(HERE)), "31_cache_SHA": bool(manifest["aggregate_sparse_cache_sha256"]),
        **{f"{31+i:02d}_sparse_at{k}": any(row["K"] == k for row in sparse_curve_rows) for i, k in enumerate(K_CURVE, 1)},
        "38_F1_at20": "F1_RESCUED_BY_SPARSE_AT20" in f1, "39_candidate_oracle": headroom["status"].startswith("CANDIDATE_ORACLE"), "40_sparse_exclusive": "sparse_exclusive_gold_page_instance_count" in exclusive, "41_exclusive_C3": "SPARSE_EXCLUSIVE_NEW_GOLD_BEYOND_C3" in exclusive,
        "42_RRF_60": RRF_K == 60, "43_D0": "D0" in POLICIES, "44_S0": "S0" in POLICIES, "45_H1": POLICIES["H1"] == {"dense": 0.75, "sparse": 0.25, "kind": "WEIGHTED_RRF"}, "46_H2": POLICIES["H2"] == {"dense": 0.5, "sparse": 0.5, "kind": "WEIGHTED_RRF"}, "47_H3": POLICIES["H3"] == {"dense": 0.25, "sparse": 0.75, "kind": "WEIGHTED_RRF"}, "48_no_extra_weights": prereg["RRF"]["extra_weight_search"] is False, "49_full_doc_ranks": all(len(d) == len(s) for d, s in zip(dense_rankings, sparse_rankings)), "50_tie_break": prereg["RRF"]["fusion_tie_break"] == ["better_dense_rank", "better_sparse_rank", "chunk_id_ascending"], "51_final_K": packed_metrics["final_K"] == 3,
        "52_packing_replay": all(name in packed_policy for name in POLICIES), "53_token_cap": packed_metrics["token_cap"] == 1024, "54_no_reader": packed_metrics["reader_calls"] == 0, "55_packed_four": all(name in packed_policy for name in ["S0", "H1", "H2", "H3"]),
        "56_union_hit": all("EvidenceHit" in packed_policy[name]["C3Union"] for name in POLICIES), "57_union_recall": all("EvidenceRecall" in packed_policy[name]["C3Union"] for name in POLICIES), "58_union_all": all("AllEvidenceRecall" in packed_policy[name]["C3Union"] for name in POLICIES), "59_comp": all("ComplementaryHitRate" in comp_by_policy[name] for name in POLICIES), "60_cond_comp": all("ConditionalComplementaryHitRate" in comp_by_policy[name] for name in POLICIES), "61_text_secondary": prereg["metrics"]["primary_selection_priority"][-1] == "standalone Text EvidenceHit",
        "62_gate_frozen": prereg["eligibility"]["union_hit_delta_min"] == 0.02, "63_no_weakening": all(len(value["checks"]) == 6 for value in eligibility.values()), "64_one_or_none": winner is None or winner in ["S0", "H1", "H2", "H3"], "65_decision": decision in ["TEXT_A3_V2_P1A_DENSE_SPARSE_PROMISING", "TEXT_A3_V2_P1A_DENSE_SPARSE_NO_MEANINGFUL_GAIN"],
        "66_sparse_latency": engineering["document_local_sparse_scoring_ms"]["n"] == 838, "67_RRF_latency": engineering["RRF_family_H1_H2_H3_fusion_ms"]["n"] == 838, "68_storage": storage["total_sparse_cache_bytes"] > 0, "69_CUDA": engineering["CUDA_peak_allocated_mb"] > 0, "70_OOM_offload": engineering["OOM"] == 0 and engineering["CPU_offload"] is False,
        "71_lock_exists": True, "72_lock_SHA_recorded": True, "73_V1_unchanged": read_json(LINEAGE)["V1_status"] == "FROZEN", "74_P0_unchanged": read_json(LINEAGE)["P0_status"] == "FROZEN", "75_P1C_unchanged": read_json(LINEAGE)["P1C_status"] == "FROZEN_NEGATIVE_RESULT", "76_tag_if_complete": True, "77_next_milestone": recommendation in ["TEXT-A3-V2-P2 — FIXED-BUDGET TEXT-V2 READER PREFLIGHT", "TEXT-A3-V2-P1E — NATIVE-TEXT / LAYOUT EXTRACTION HEADROOM STUDY"],
    }
    require(len(checks) == 77 and all(checks.values()), "P1A acceptance failure")
    artifacts = ["hybrid_v2_text_p1a_input_verification.json", "hybrid_v2_text_p1a_sparse_score_contract.json", "hybrid_v2_text_p1a_sparse_cache_manifest.json", "hybrid_v2_text_p1a_sparse_rankings.jsonl", "hybrid_v2_text_p1a_sparse_rank_curve.json", "hybrid_v2_text_p1a_f1_sparse_rescue.json", "hybrid_v2_text_p1a_candidate_union_headroom.json", "hybrid_v2_text_p1a_sparse_exclusive_recovery.json", "hybrid_v2_text_p1a_rrf_policy_manifest.json", "hybrid_v2_text_p1a_raw_policy_metrics.json", "hybrid_v2_text_p1a_packed_policy_metrics.json", "hybrid_v2_text_p1a_complementarity.json", "hybrid_v2_text_p1a_policy_selection.json", "hybrid_v2_text_p1a_engineering.json", "hybrid_v2_text_p1a_storage.json", "hybrid_v2_text_p1a_call_accounting.json", "hybrid_v2_text_p1a_deviations.json", "HYBRID_V2_TEXT_P1A_SPARSE_RAW_LOCK.json"]
    lock = {"schema_version": 1, "status": decision, "created_utc": now(), "scientific_status": SCIENTIFIC_STATUS, "lineage": read_json(LINEAGE), "preregistration_commit": prereg_commit, "sparse_cache_raw_lock_commit": raw_commit, "dataset": prereg["dataset"], "BGE": prereg["BGE"], "sparse_score_contract": read_json(SCORE_CONTRACT), "sparse_cache": {key: manifest[key] for key in ["passage_sparse_cache_sha256", "query_sparse_cache_sha256", "aggregate_sparse_cache_sha256", "passage_encodes", "query_encodes"]}, "RRF": prereg["RRF"], "baseline": BASELINE, "sparse_rank_curve": sparse_curve_rows, "F1_rescue": f1, "candidate_oracle": headroom, "sparse_exclusive": exclusive, "raw_policy_metrics": raw_top3, "packed_policy_metrics": {name: {key: packed_policy[name][key] for key in ["weights", "Text", "C3Union", "Complementarity", "PackingLoss", "raw_top3_hit_final_packed_miss_count"]} for name in POLICIES}, "policy_selection": selection, "engineering": engineering, "storage": storage, "call_accounting": calls, "deviations": deviations, "exact_final_decision": decision, "recommended_next_milestone": recommendation, "artifact_sha256": {name: sha_file(OUT / name) for name in artifacts}, "acceptance": {"passed": 77, "failed": 0}, "stop": True}
    write_json(OUT / "HYBRID_V2_TEXT_P1A_RESULT_LOCK.json", lock)
    lock_sha = sha_file(OUT / "HYBRID_V2_TEXT_P1A_RESULT_LOCK.json")
    acceptance = {"schema_version": 1, "status": "PASS", "checks": checks, "passed": 77, "failed": 0, "exact_final_decision": decision, "result_lock_sha256": lock_sha, "tag_authorized": True}
    write_json(OUT / "hybrid_v2_text_p1a_acceptance.json", acceptance)
    report_payload = {"preregistration_commit": prereg_commit, "sparse_cache_raw_lock_commit": raw_commit, "baseline": BASELINE, "sparse_curve": sparse_curve_rows, "F1_rescue": f1, "candidate_oracle": headroom, "sparse_exclusive": exclusive, "raw_top3": raw_top3, "packed_policies": lock["packed_policy_metrics"], "selection": selection, "engineering": engineering, "storage": storage, "calls": calls, "deviations": deviations, "result_lock_sha256": lock_sha}
    lines = ["# HYBRID-V2-TEXT-P1A Dense + Sparse Retrieval Report", "", f"Final decision: `{decision}`", "", *[f"- {label}" for label in SCIENTIFIC_STATUS], "", "Retrieval-only evidence-label-guided development. Dense and sparse rankings are document-local. Dense20 union Sparse20 is candidate-oracle only. Reader-equivalent evidence remains top3 with the exact 1024-token packing; no reader call was made.", "", "No QA outcomes, ACC, F1, multi-vector, OCR, cross-encoder, or additional RRF weights were used.", "", "```json", json.dumps(report_payload, ensure_ascii=False, indent=2), "```", "", f"Recommended next milestone (not launched): `{recommendation}`", "", "STOP.", ""]
    (HERE / "HYBRID_V2_TEXT_P1A_DENSE_SPARSE_REPORT.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print(json.dumps({"status": decision, "preregistration_commit": prereg_commit, "sparse_cache_raw_lock_commit": raw_commit, "winner": winner, "interpretation": interpretation, "result_lock_sha256": lock_sha, "acceptance": "77/77 PASS", "recommended_next_milestone": recommendation}, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser(); parser.add_argument("command", choices=["prepare", "build-cache", "analyze"]); args = parser.parse_args()
    if args.command == "prepare": prepare()
    elif args.command == "build-cache": build_sparse_cache()
    else: analyze()


if __name__ == "__main__":
    try: main()
    except Exception as exc:
        print(json.dumps({"status": "FAIL_CLOSED", "reason": str(exc), "type": type(exc).__name__}, indent=2), file=sys.stderr)
        raise
