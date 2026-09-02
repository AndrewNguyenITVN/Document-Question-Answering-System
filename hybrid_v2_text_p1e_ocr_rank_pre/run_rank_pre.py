from __future__ import annotations

import hashlib
import itertools
import json
import math
import os
import statistics
import subprocess
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
OUT = HERE / "outputs"
OCR = ROOT / "hybrid_v2_text_p1e_ocr1" / "outputs"
PRE = ROOT / "hybrid_v2_text_p1e_ocr_pre" / "outputs"
BGE_CACHE = ROOT / "hybrid_v1_p1" / "cache" / "bge"
DENSE = Path(r"D:\LuanVan_OCR\hybrid_v2_text_p1e_ocr1\dense")
HEAVY = Path(r"D:\LuanVan_OCR\hybrid_v2_text_p1e_ocr_rank_pre")
SAMPLES = ROOT / "b1_m3docrag_test" / "data" / "MMLongBench-Doc" / "samples.json"
A3 = ROOT / "hybrid_v1_p1" / "outputs" / "hybrid_v1_a3_raw.jsonl"
C3 = ROOT / "bfull_c3_full_v1" / "outputs" / "bfull_c3_page_inputs.jsonl"
QWEN_CFG = ROOT / "hybrid_v1_p1" / "HYBRID_V1_P1_PREREGISTERED_CONFIG.json"

sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "b0_bge_m3_test" / "src"))
from b0_bge.bge_runtime import BGERuntime
from hybrid_v1_p1.core import normalized_text_sha, rank_and_pack

EXPECTED = {
    "D0": (0.8221957040572793, 0.7211244503308943, 0.6336515513126492),
    "PA": (0.8400954653937948, 0.7397324797981122, 0.6503579952267303),
    "TB": (0.8377088305489260, 0.7391903508848615, 0.6515513126491647),
    "PA20": (0.9379474940334129, 0.8979742016138198, 0.8436754176610979),
    "TB20": (0.9379474940334129, 0.8966811132383926, 0.8436754176610979),
}


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def read(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8", newline="") as f:
        return [json.loads(line) for line in f if line.strip()]


def write(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n")


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def metric(golds: list[set[int]], preds: list[set[int]], indices: list[int]) -> dict[str, Any]:
    n = len(indices)
    if n == 0:
        return {"n": 0, "EvidenceHit": None, "EvidenceRecall": None, "AllEvidenceRecall": None, "hit_count": 0, "recall_sum": 0.0, "all_evidence_count": 0}
    hits = sum(bool(golds[i] & preds[i]) for i in indices)
    recall = sum(len(golds[i] & preds[i]) / len(golds[i]) for i in indices)
    all_count = sum(golds[i] <= preds[i] for i in indices)
    return {"n": n, "EvidenceHit": hits / n, "EvidenceRecall": recall / n, "AllEvidenceRecall": all_count / n, "hit_count": hits, "recall_sum": recall, "all_evidence_count": all_count}


def public(m: dict[str, Any]) -> dict[str, Any]:
    return {k: m[k] for k in ["n", "EvidenceHit", "EvidenceRecall", "AllEvidenceRecall"]}


def delta_pp(a: dict[str, Any], b: dict[str, Any]) -> dict[str, float | None]:
    return {k: None if a[k] is None or b[k] is None else (a[k] - b[k]) * 100 for k in ["EvidenceHit", "EvidenceRecall", "AllEvidenceRecall"]}


def percentile(values: list[float], q: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    return float(ordered[max(0, math.ceil(q * len(ordered)) - 1)])


def distribution(values: list[float]) -> dict[str, Any]:
    return {"n": len(values), "median": statistics.median(values) if values else None, "P25": percentile(values, .25), "P75": percentile(values, .75), "P90": percentile(values, .90), "P95": percentile(values, .95), "min": min(values) if values else None, "max": max(values) if values else None}


def load_native():
    chunks, embeddings = {}, {}
    for p in sorted(BGE_CACHE.glob("*/metadata.json")):
        meta = read(p)
        doc = meta["doc_id"]
        c = read_jsonl(p.with_name("chunks.jsonl"))
        e = torch.load(p.with_name("embeddings.pt"), map_location="cpu", weights_only=True).float().numpy()
        if len(c) != len(e):
            raise RuntimeError(f"native alignment {doc}")
        chunks[doc] = c
        embeddings[doc] = e
    if len(chunks) != 135 or sum(map(len, chunks.values())) != 8214:
        raise RuntimeError("native frozen identity")
    return chunks, embeddings


def load_population():
    pop = read(OUT / "hybrid_v2_text_p1e_ocr_rank_pre_population_manifest.json")["rows"]
    samples, a3, c3 = read(SAMPLES), read_jsonl(A3), read_jsonl(C3)
    if not (len(pop) == 838 and len(samples) == len(a3) == len(c3) == 1091):
        raise RuntimeError("population row identity")
    rows = []
    for x in pop:
        i = x["source_index"]
        visual = {int(p) + 1 for p in a3[i]["visual_page_ids"]}
        if visual != {int(p) + 1 for p in c3[i]["ordered_pages"]}:
            raise RuntimeError("C3 row identity")
        rows.append({**x, "question": samples[i].get("question", a3[i]["question"]), "gold": set(x["gold_pages_display_1_based"]), "C3": visual, "C3_zero": not bool(set(x["gold_pages_display_1_based"]) & visual), "C3_incomplete": not set(x["gold_pages_display_1_based"]) <= visual})
    return rows


def bundle(golds, visuals, text_preds, indices):
    text = metric(golds, text_preds, indices)
    union_preds = [visuals[i] | text_preds[i] for i in range(len(golds))]
    union = metric(golds, union_preds, indices)
    conditional = [i for i in indices if not golds[i] <= visuals[i]]
    comp_flags = [bool((text_preds[i] & golds[i]) - visuals[i]) for i in indices]
    conditional_flags = [bool((text_preds[i] & golds[i]) - visuals[i]) for i in conditional]
    new_pages = sum(len((text_preds[i] & golds[i]) - visuals[i]) for i in indices)
    return {
        "Text": public(text),
        "C3_union": public(union),
        "ComplementaryHit_count": sum(comp_flags),
        "ComplementaryHitRate": sum(comp_flags) / len(indices) if indices else None,
        "conditional_population_n": len(conditional),
        "ConditionalComplementaryHit_count": sum(conditional_flags),
        "ConditionalComplementaryHitRate": sum(conditional_flags) / len(conditional) if conditional else None,
        "NEW_GOLD_PAGE_BEYOND_C3_COUNT": new_pages,
    }


def rank_bucket(value: int | None) -> str:
    if value is None: return "MISS_AT20"
    if value <= 3: return "1-3"
    if value <= 5: return "4-5"
    if value <= 10: return "6-10"
    return "11-20"


def rank_summary(values: list[int | None], indices: list[int], eligible: list[bool]) -> dict[str, Any]:
    chosen = [values[i] for i in indices if eligible[i]]
    counts = Counter(rank_bucket(x) for x in chosen)
    ordered = ["1-3", "4-5", "6-10", "11-20", "MISS_AT20"]
    return {"population_n": len(indices), "M_nonempty_n": len(chosen), "counts": {k: counts[k] for k in ordered}, "rates_over_M_nonempty": {k: counts[k] / len(chosen) if chosen else None for k in ordered}}


def better(base, ids, best_base, best_ids) -> bool:
    return best_base is None or base > best_base or (base == best_base and ids < best_ids)


def oracle_for_sample(candidates: list[dict[str, Any]], gold: set[int], visual: set[int], tokenizer) -> dict[str, Any]:
    n = len(candidates)
    token_ids = [tokenizer.encode(str(c["_chunk"]["text"]).strip(), add_special_tokens=False) for c in candidates]
    digests = [normalized_text_sha(str(c["_chunk"].get("text", ""))) for c in candidates]
    trunc_cache: dict[tuple[int, int], int] = {}
    evaluated = 0
    feasible = 0
    best_c3 = best_text = None
    best_c3_base = best_text_base = None
    best_c3_ids = best_text_ids = None
    missing = gold - visual

    def pack(combo):
        remaining = 1024
        seen_ids, seen_hashes = set(), set()
        accepted = []
        for idx in combo:
            c = candidates[idx]
            cid = c["chunk_id"]
            digest = digests[idx]
            if cid in seen_ids or digest in seen_hashes:
                return None
            seen_ids.add(cid); seen_hashes.add(digest)
            if remaining <= 0:
                return None
            ids = token_ids[idx]
            if len(ids) <= remaining:
                retained = len(ids)
            else:
                key = (idx, remaining)
                if key not in trunc_cache:
                    kept = ids[:remaining]
                    value = tokenizer.decode(kept, skip_special_tokens=True).strip()
                    retained = len(tokenizer.encode(value, add_special_tokens=False)) if value else 0
                    while retained > remaining and kept:
                        kept = kept[:-1]
                        value = tokenizer.decode(kept, skip_special_tokens=True).strip()
                        retained = len(tokenizer.encode(value, add_special_tokens=False)) if value else 0
                    trunc_cache[key] = retained
                retained = trunc_cache[key]
            if retained <= 0:
                return None
            accepted.append({"index": idx, "chunk_id": cid, "page": c["display_page"], "score": c["score"], "retained_qwen_tokens": retained, "truncated": retained < len(ids), "source": c["source"], "engine": c["engine"]})
            remaining -= retained
        return accepted

    for size in [0, 1, 2, 3]:
        for combo in itertools.combinations(range(n), size):
            evaluated += 1
            accepted = pack(combo)
            if accepted is None or len(accepted) != size:
                continue
            feasible += 1
            pages = {x["page"] for x in accepted}
            ids = tuple(x["chunk_id"] for x in accepted)
            score_sum = sum(x["score"] for x in accepted)
            common = (len(missing & pages), score_sum, -len(accepted))
            c3_base = (len(gold & (visual | pages)),) + common
            text_base = (len(gold & pages),) + common
            if better(c3_base, ids, best_c3_base, best_c3_ids):
                best_c3_base, best_c3_ids, best_c3 = c3_base, ids, accepted
            if better(text_base, ids, best_text_base, best_text_ids):
                best_text_base, best_text_ids, best_text = text_base, ids, accepted
    return {"evaluated_subsets": evaluated, "feasible_subsets": feasible, "C3_aware": {"selected": best_c3, "pages": sorted({x["page"] for x in best_c3}), "objective": list(best_c3_base)}, "text_only": {"selected": best_text, "pages": sorted({x["page"] for x in best_text}), "objective": list(best_text_base)}}


def main() -> None:
    total_started = time.perf_counter()
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    try:
        import psutil
        process = psutil.Process()
        peak_rss = process.memory_info().rss
        def ram():
            nonlocal peak_rss
            peak_rss = max(peak_rss, process.memory_info().rss)
    except Exception:
        peak_rss = None
        def ram(): pass

    load_started = time.perf_counter()
    population = load_population()
    native_chunks, native_embeddings = load_native()
    ocr_chunks = {"PA": read_jsonl(OCR / "hybrid_v2_text_p1e_ocr1_paddle_chunk_manifest.jsonl"), "TB": read_jsonl(OCR / "hybrid_v2_text_p1e_ocr1_tesseract_chunk_manifest.jsonl")}
    ocr_embeddings = {"PA": np.load(DENSE / "paddle_ocr_embeddings.npy"), "TB": np.load(DENSE / "tesseract_ocr_embeddings.npy")}
    if ocr_embeddings["PA"].shape != (394, 1024) or ocr_embeddings["TB"].shape != (390, 1024):
        raise RuntimeError("TEXT_A3_V2_P1E_OCR_RANK_PRE_INPUT_IDENTITY_FAIL")
    artifacts_loading_seconds = time.perf_counter() - load_started
    ram()

    # No exact persisted query embeddings/ranks existed; perform the single authorized 838-text recompute.
    query_started = time.perf_counter()
    runtime = BGERuntime("BAAI/bge-m3", "5617a9f61b028005a4858fdac845db406aefb181", use_fp16=True, local_files_only=True)
    queries = [x["question"] for x in population]
    query_embeddings = runtime.encode(queries, batch_size=12, max_length=512)
    query_encode_seconds = time.perf_counter() - query_started
    HEAVY.mkdir(parents=True, exist_ok=True)
    query_path = HEAVY / "frozen_838_query_embeddings.npy"
    np.save(query_path, query_embeddings)
    query_sha = sha(query_path)
    ram()

    from transformers import AutoTokenizer
    qtok = AutoTokenizer.from_pretrained(read(QWEN_CFG)["reader"]["snapshot_path"], local_files_only=True, use_fast=True)
    ocr_by_doc = {arm: defaultdict(list) for arm in ["PA", "TB"]}
    ocr_idx_by_doc = {arm: defaultdict(list) for arm in ["PA", "TB"]}
    for arm in ["PA", "TB"]:
        for i, c in enumerate(ocr_chunks[arm]):
            ocr_by_doc[arm][c["doc_id"]].append(c)
            ocr_idx_by_doc[arm][c["doc_id"]].append(i)

    rank_started = time.perf_counter()
    golds = [x["gold"] for x in population]
    visuals = [x["C3"] for x in population]
    visual_zero = [[p - 1 for p in sorted(x["C3"])] for x in population]
    current_preds = {arm: [] for arm in ["D0", "PA", "TB"]}
    raw20_preds = {arm: [] for arm in ["PA", "TB"]}
    candidate_memory = {arm: [] for arm in ["PA", "TB"]}
    candidate_rows = []
    top3_rows = []

    for pos, x in enumerate(population):
        doc = x["doc_id"]
        for arm in ["D0", "PA", "TB"]:
            chunks = list(native_chunks[doc])
            matrix = native_embeddings[doc]
            if arm != "D0":
                ids = ocr_idx_by_doc[arm].get(doc, [])
                if ids:
                    chunks += ocr_by_doc[arm][doc]
                    matrix = np.concatenate([matrix, ocr_embeddings[arm][ids]], axis=0)
            scores = np.asarray(matrix @ query_embeddings[pos], dtype=np.float32)
            order = sorted(range(len(chunks)), key=lambda i: (-float(scores[i]), int(chunks[i]["page_idx"]), int(chunks[i]["chunk_idx"]), str(chunks[i]["chunk_id"])))
            packed = rank_and_pack(qtok, chunks, scores.tolist(), visual_zero[pos], 3, 1024)
            accepted_pages = {int(r["page_idx"]) + 1 for r in packed["accepted"]}
            current_preds[arm].append(accepted_pages)
            if arm != "D0":
                top20 = []
                for rank, idx in enumerate(order[:20], 1):
                    c = chunks[idx]
                    source = "OCR" if c.get("source_channel") == "OCR" else "native"
                    rec = {"doc_id": doc, "chunk_id": c["chunk_id"], "page_idx": int(c["page_idx"]), "display_page": int(c["page_idx"]) + 1, "chunk_idx": int(c["chunk_idx"]), "score": float(scores[idx]), "rank": rank, "token_count": int(c.get("token_count", 0)), "source": source, "engine": c.get("ocr_engine") if source == "OCR" else None, "_chunk": c}
                    top20.append(rec)
                candidate_memory[arm].append(top20)
                raw20_preds[arm].append({c["display_page"] for c in top20})
                candidate_rows.append({"sample_id": x["sample_id"], "source_index": x["source_index"], "arm": arm, "candidate_count": len(top20), "candidates": [{k: v for k, v in c.items() if k != "_chunk"} for c in top20]})
                top3_rows.append({"sample_id": x["sample_id"], "source_index": x["source_index"], "arm": arm, "accepted_pages": sorted(accepted_pages), "accepted_chunks": [{k: r[k] for k in ["chunk_id", "page_idx", "display_page", "bge_score", "bge_rank", "retained_qwen_token_count", "truncated"]} for r in packed["accepted"]], "retained_qwen_content_tokens": packed["retained_qwen_content_tokens"]})
        if (pos + 1) % 100 == 0:
            print(json.dumps({"rank_reconstruction": f"{pos+1}/838"}), flush=True)
    rank_reconstruction_seconds = time.perf_counter() - rank_started
    ram()

    all_idx = list(range(838))
    replay = {
        "D0": public(metric(golds, [visuals[i] | current_preds["D0"][i] for i in all_idx], all_idx)),
        "PA": public(metric(golds, [visuals[i] | current_preds["PA"][i] for i in all_idx], all_idx)),
        "TB": public(metric(golds, [visuals[i] | current_preds["TB"][i] for i in all_idx], all_idx)),
        "PA20": public(metric(golds, [visuals[i] | raw20_preds["PA"][i] for i in all_idx], all_idx)),
        "TB20": public(metric(golds, [visuals[i] | raw20_preds["TB"][i] for i in all_idx], all_idx)),
    }
    exact = {}
    for name, values in EXPECTED.items():
        actual = tuple(replay[name][k] for k in ["EvidenceHit", "EvidenceRecall", "AllEvidenceRecall"])
        exact[name] = all(abs(a - b) < 1e-15 for a, b in zip(actual, values))
    baseline = {"schema_version": 1, "status": "PASS" if all(exact.values()) else "TEXT_A3_V2_P1E_OCR_RANK_PRE_BASELINE_REPLAY_FAIL", "metrics": replay, "exact": exact}
    write(OUT / "hybrid_v2_text_p1e_ocr_rank_pre_baseline_replay.json", baseline)
    if baseline["status"] != "PASS":
        raise RuntimeError("TEXT_A3_V2_P1E_OCR_RANK_PRE_BASELINE_REPLAY_FAIL")

    populations = {
        "audited838": all_idx,
        "R0": [i for i, x in enumerate(population) if x["population"] == "R0"],
        "non_R0": [i for i, x in enumerate(population) if x["population"] == "non_R0"],
        "P_C3_ZERO_HIT": [i for i, x in enumerate(population) if x["C3_zero"]],
        "P_C3_INCOMPLETE": [i for i, x in enumerate(population) if x["C3_incomplete"]],
        "P_C3_COMPLETE": [i for i, x in enumerate(population) if not x["C3_incomplete"]],
    }
    c3_metric = public(metric(golds, visuals, all_idx))
    population_artifact = read(OUT / "hybrid_v2_text_p1e_ocr_rank_pre_population_manifest.json")
    population_artifact["diagnostic_populations"] = {k: {"n": len(v), "sample_ids": [population[i]["sample_id"] for i in v]} for k, v in populations.items()}
    population_artifact["frozen_C3_metrics"] = c3_metric
    population_artifact["semantic_note"] = "The protocol's expected n=357 is reproduced by P_C3_INCOMPLETE; literal P_C3_ZERO_HIT is n=193 under frozen EvidenceHit semantics."
    write(OUT / "hybrid_v2_text_p1e_ocr_rank_pre_population_manifest.json", population_artifact)

    candidate_artifact = {"schema_version": 1, "status": "EXACT_DENSE_TOP20_RECONSTRUCTED", "query_embedding_state": "QUERY_EMBEDDING_RECOMPUTE_REQUIRED", "query_embedding_path": str(query_path), "query_embedding_sha256": query_sha, "query_embedding_shape": list(query_embeddings.shape), "candidate_depth": 20, "ranking_mutation": False, "rows": candidate_rows}
    write(OUT / "hybrid_v2_text_p1e_ocr_rank_pre_candidate_identity.json", candidate_artifact)
    write(OUT / "hybrid_v2_text_p1e_ocr_rank_pre_current_top3_replay.json", {"schema_version": 1, "status": "EXACT", "metrics": {arm: bundle(golds, visuals, current_preds[arm], all_idx) for arm in ["D0", "PA", "TB"]}, "rows": top3_rows})

    # Rank-position diagnostics before oracle.
    missing_nonempty = [bool(golds[i] - visuals[i]) for i in all_idx]
    first_raw = {arm: [] for arm in ["PA", "TB"]}
    first_excluded = {arm: [] for arm in ["PA", "TB"]}
    redundancy_rows = {arm: [] for arm in ["PA", "TB"]}
    avoidable_rows = {arm: [] for arm in ["PA", "TB"]}
    margin_rows = {arm: [] for arm in ["PA", "TB"]}
    for arm in ["PA", "TB"]:
        top3_by_sample = {r["source_index"]: r for r in top3_rows if r["arm"] == arm}
        for i, x in enumerate(population):
            missing = golds[i] - visuals[i]
            candidates = candidate_memory[arm][i]
            raw_rank = min((c["rank"] for c in candidates if c["display_page"] in missing), default=None)
            retained = [c for c in candidates if c["display_page"] not in visuals[i]]
            exclusion_rank = min((rank for rank, c in enumerate(retained, 1) if c["display_page"] in missing), default=None)
            first_raw[arm].append(raw_rank)
            first_excluded[arm].append(exclusion_rank)
            top3 = top3_by_sample[x["source_index"]]
            slots = top3["accepted_chunks"]
            slot_pages = [int(c["display_page"]) for c in slots]
            overlap_slots = sum(p in visuals[i] for p in slot_pages)
            unique_pages = set(slot_pages)
            overlap_pages = unique_pages & visuals[i]
            has_redundancy = overlap_slots > 0
            redundancy_rows[arm].append({"sample_id": x["sample_id"], "selected_chunk_count": len(slots), "selected_unique_page_count": len(unique_pages), "C3_overlap_slot_count": overlap_slots, "C3_overlap_unique_page_count": len(overlap_pages), "TOP3_HAS_C3_REDUNDANCY": has_redundancy})
            avoidable = bool(missing) and raw_rank is not None and not bool(current_preds[arm][i] & missing)
            associated = avoidable and has_redundancy
            promotable = avoidable and raw_rank is not None and 4 <= raw_rank <= 20 and exclusion_rank is not None and exclusion_rank <= 3
            avoidable_rows[arm].append({"sample_id": x["sample_id"], "AVOIDABLE_TOP20_TO_TOP3_COMPLEMENTARY_LOSS": avoidable, "C3_REDUNDANCY_ASSOCIATED_AVOIDABLE_LOSS": associated, "C3_EXCLUSION_PROMOTABLE_TO_TOP3": promotable, "raw_first_missing_gold_rank": raw_rank, "after_C3_exclusion_rank": exclusion_rank})
            if avoidable and raw_rank is not None:
                best = candidates[raw_rank - 1]
                cutoff = candidates[2]["score"] if len(candidates) >= 3 else candidates[-1]["score"]
                above = candidates[:raw_rank - 1]
                margin_rows[arm].append({"sample_id": x["sample_id"], "best_missing_gold_score": best["score"], "raw_rank": raw_rank, "rank3_cutoff_score": cutoff, "score_gap": cutoff - best["score"], "candidates_above": len(above), "above_gold_candidates_on_C3_pages": sum(c["display_page"] in visuals[i] for c in above)})

    rank_output = {"schema_version": 1, "status": "COMPLETE", "bucket_definition": ["1-3", "4-5", "6-10", "11-20", "MISS_AT20"], "arms": {arm: {name: rank_summary(first_raw[arm], idx, missing_nonempty) for name, idx in populations.items() if name in ["audited838", "R0", "P_C3_ZERO_HIT", "P_C3_INCOMPLETE"]} for arm in ["PA", "TB"]}}
    exclusion_output = {"schema_version": 1, "status": "DIAGNOSTIC_ONLY_NOT_SYSTEM_ARM", "arms": {arm: {name: rank_summary(first_excluded[arm], idx, missing_nonempty) for name, idx in populations.items() if name in ["audited838", "R0", "P_C3_ZERO_HIT", "P_C3_INCOMPLETE"]} for arm in ["PA", "TB"]}}
    write(OUT / "hybrid_v2_text_p1e_ocr_rank_pre_missing_gold_rank.json", rank_output)
    write(OUT / "hybrid_v2_text_p1e_ocr_rank_pre_c3_exclusion_rank.json", exclusion_output)

    redundancy_summary = {}
    avoidable_summary = {}
    margin_summary = {}
    for arm in ["PA", "TB"]:
        redundancy_summary[arm] = {}
        avoidable_summary[arm] = {}
        for name, idx in populations.items():
            if name not in ["audited838", "R0", "P_C3_ZERO_HIT", "P_C3_INCOMPLETE"]: continue
            rr = [redundancy_rows[arm][i] for i in idx]
            slots = sum(r["selected_chunk_count"] for r in rr)
            overlap = sum(r["C3_overlap_slot_count"] for r in rr)
            redundancy_summary[arm][name] = {"population_n": len(idx), "selected_text_chunks": slots, "selected_unique_text_pages": sum(r["selected_unique_page_count"] for r in rr), "text_slots_on_C3_pages": overlap, "unique_text_pages_on_C3_pages": sum(r["C3_overlap_unique_page_count"] for r in rr), "C3_redundant_slot_rate": overlap / slots if slots else None, "TOP3_HAS_C3_REDUNDANCY_count": sum(r["TOP3_HAS_C3_REDUNDANCY"] for r in rr), "TOP3_HAS_C3_REDUNDANCY_rate": sum(r["TOP3_HAS_C3_REDUNDANCY"] for r in rr) / len(idx) if idx else None}
            aa = [avoidable_rows[arm][i] for i in idx]
            eligible_n = sum(missing_nonempty[i] for i in idx)
            avoid = sum(r["AVOIDABLE_TOP20_TO_TOP3_COMPLEMENTARY_LOSS"] for r in aa)
            assoc = sum(r["C3_REDUNDANCY_ASSOCIATED_AVOIDABLE_LOSS"] for r in aa)
            promo = sum(r["C3_EXCLUSION_PROMOTABLE_TO_TOP3"] for r in aa)
            avoidable_summary[arm][name] = {"population_n": len(idx), "M_nonempty_n": eligible_n, "AVOIDABLE_count": avoid, "AVOIDABLE_rate_population": avoid / len(idx) if idx else None, "AVOIDABLE_rate_M_nonempty": avoid / eligible_n if eligible_n else None, "C3_REDUNDANCY_ASSOCIATED_count": assoc, "C3_REDUNDANCY_ASSOCIATED_rate_avoidable": assoc / avoid if avoid else None, "C3_EXCLUSION_PROMOTABLE_TO_TOP3_COUNT": promo, "C3_EXCLUSION_PROMOTABLE_TO_TOP3_RATE": promo / avoid if avoid else None}
        margin_summary[arm] = {"n": len(margin_rows[arm]), "score_gap": distribution([r["score_gap"] for r in margin_rows[arm]]), "best_missing_gold_score": distribution([r["best_missing_gold_score"] for r in margin_rows[arm]]), "raw_rank": distribution([r["raw_rank"] for r in margin_rows[arm]]), "candidates_above": distribution([r["candidates_above"] for r in margin_rows[arm]]), "above_gold_candidates_on_C3_pages": distribution([r["above_gold_candidates_on_C3_pages"] for r in margin_rows[arm]]), "rows": margin_rows[arm]}
    write(OUT / "hybrid_v2_text_p1e_ocr_rank_pre_top3_c3_redundancy.json", {"schema_version": 1, "status": "COMPLETE", "summary": redundancy_summary, "rows": redundancy_rows})
    write(OUT / "hybrid_v2_text_p1e_ocr_rank_pre_avoidable_loss.json", {"schema_version": 1, "status": "COMPLETE", "summary": avoidable_summary, "rows": avoidable_rows})
    write(OUT / "hybrid_v2_text_p1e_ocr_rank_pre_score_margin.json", {"schema_version": 1, "status": "COMPLETE_NO_THRESHOLD_TUNING", "arms": margin_summary})

    # Exhaustive gold-oracle enumeration, only after exact baseline replay passed.
    oracle_started = time.perf_counter()
    oracle_rows = []
    oracle_preds = {arm: {"C3_aware": [], "text_only": []} for arm in ["PA", "TB"]}
    enumeration_counts = []
    feasible_total = 0
    for i, x in enumerate(population):
        for arm in ["PA", "TB"]:
            result = oracle_for_sample(candidate_memory[arm][i], golds[i], visuals[i], qtok)
            enumeration_counts.append(result["evaluated_subsets"])
            feasible_total += result["feasible_subsets"]
            for kind in ["C3_aware", "text_only"]:
                oracle_preds[arm][kind].append(set(result[kind]["pages"]))
            oracle_rows.append({"sample_id": x["sample_id"], "source_index": x["source_index"], "arm": arm, "candidate_count": len(candidate_memory[arm][i]), **result, "label": "GOLD_ORACLE_UPPER_BOUND_NOT_DEPLOYABLE"})
        if (i + 1) % 50 == 0:
            print(json.dumps({"oracle_enumeration": f"{i+1}/838"}), flush=True)
            ram()
    oracle_seconds = time.perf_counter() - oracle_started
    write_jsonl(OUT / "hybrid_v2_text_p1e_ocr_rank_pre_oracle3_per_sample.jsonl", oracle_rows)

    oracle_metrics = {"schema_version": 1, "status": "GOLD_ORACLE_UPPER_BOUND_NOT_DEPLOYABLE", "arms": {}}
    text_only_metrics = {}
    for arm in ["PA", "TB"]:
        oracle_metrics["arms"][arm] = {name: bundle(golds, visuals, oracle_preds[arm]["C3_aware"], idx) for name, idx in populations.items() if name in ["audited838", "R0", "non_R0", "P_C3_ZERO_HIT", "P_C3_INCOMPLETE"]}
        text_only_metrics[arm] = {name: bundle(golds, visuals, oracle_preds[arm]["text_only"], idx) for name, idx in populations.items() if name in ["audited838", "R0", "non_R0", "P_C3_ZERO_HIT", "P_C3_INCOMPLETE"]}
    oracle_metrics["text_only_oracle"] = text_only_metrics
    write(OUT / "hybrid_v2_text_p1e_ocr_rank_pre_oracle3_metrics.json", oracle_metrics)

    current_bundles = {arm: bundle(golds, visuals, current_preds[arm], all_idx) for arm in ["D0", "PA", "TB"]}
    deltas = {}
    capture = {}
    for arm in ["PA", "TB"]:
        oracle_bundle = oracle_metrics["arms"][arm]["audited838"]
        deltas[arm] = {"vs_D0_union_pp": delta_pp(oracle_bundle["C3_union"], current_bundles["D0"]["C3_union"]), "vs_current_OCR_union_pp": delta_pp(oracle_bundle["C3_union"], current_bundles[arm]["C3_union"]), "ComplementaryHitRate_vs_D0_pp": (oracle_bundle["ComplementaryHitRate"] - current_bundles["D0"]["ComplementaryHitRate"]) * 100, "ComplementaryHitRate_vs_current_pp": (oracle_bundle["ComplementaryHitRate"] - current_bundles[arm]["ComplementaryHitRate"]) * 100}
        capture[arm] = {}
        for key in ["EvidenceHit", "EvidenceRecall", "AllEvidenceRecall"]:
            d0 = current_bundles["D0"]["C3_union"][key]
            cur = current_bundles[arm]["C3_union"][key]
            ora = oracle_bundle["C3_union"][key]
            capture[arm][key] = (cur - d0) / (ora - d0) if ora != d0 else None
        d0c, curc, orac = current_bundles["D0"]["ComplementaryHitRate"], current_bundles[arm]["ComplementaryHitRate"], oracle_bundle["ComplementaryHitRate"]
        capture[arm]["ComplementaryHitRate"] = (curc - d0c) / (orac - d0c) if orac != d0c else None
    write(OUT / "hybrid_v2_text_p1e_ocr_rank_pre_oracle_delta.json", {"schema_version": 1, "status": "DESCRIPTIVE", "delta": deltas, "CURRENT_CAPTURE_RATIO": capture})

    rescues = {}
    top20_capture = {}
    failure_decomp = {}
    engine_gate = {}
    for arm in ["PA", "TB"]:
        oracle = oracle_preds[arm]["C3_aware"]
        current_union = [visuals[i] | current_preds[arm][i] for i in all_idx]
        oracle_union = [visuals[i] | oracle[i] for i in all_idx]
        hit_ids, recall_ids, all_ids = [], [], []
        for i, x in enumerate(population):
            cur_cov = golds[i] & current_union[i]
            ora_cov = golds[i] & oracle_union[i]
            if not cur_cov and ora_cov: hit_ids.append(x["sample_id"])
            if len(ora_cov) > len(cur_cov): recall_ids.append(x["sample_id"])
            if not golds[i] <= current_union[i] and golds[i] <= oracle_union[i]: all_ids.append(x["sample_id"])
        rescues[arm] = {"ORACLE_SYSTEM_HIT_RESCUE_count": len(hit_ids), "ORACLE_SYSTEM_HIT_RESCUE_sample_ids": hit_ids, "ORACLE_RECALL_RESCUE_count": len(recall_ids), "ORACLE_RECALL_RESCUE_sample_ids": recall_ids, "ORACLE_ALLRECALL_RESCUE_count": len(all_ids), "ORACLE_ALLRECALL_RESCUE_sample_ids": all_ids}
        oracle_union_metric = oracle_metrics["arms"][arm]["audited838"]["C3_union"]
        raw20_metric = replay[f"{arm}20"]
        top20_capture[arm] = {"oracle3": oracle_union_metric, "raw_C3_union_Text_at20": raw20_metric, "ORACLE3_VS_TOP20_GAP_pp": delta_pp(oracle_union_metric, raw20_metric)}
        av = avoidable_summary[arm]["audited838"]
        d1 = av["C3_EXCLUSION_PROMOTABLE_TO_TOP3_COUNT"]
        d2 = av["AVOIDABLE_count"] - d1
        failure_decomp[arm] = {"AVOIDABLE_count": av["AVOIDABLE_count"], "D1_C3_REDUNDANCY_PROMOTABLE": d1, "D2_NONREDUNDANT_RANKING_LOSS": d2, "sum_exact": d1 + d2 == av["AVOIDABLE_count"]}
        vs_d0 = deltas[arm]["vs_D0_union_pp"]
        original_pass = all(vs_d0[k] >= 2.0 for k in ["EvidenceHit", "EvidenceRecall", "AllEvidenceRecall"])
        vs_current = deltas[arm]["vs_current_OCR_union_pp"]
        gate = {"A_ORIGINAL_SYSTEM_GATES_ORACLE_PASS": original_pass, "B_AVOIDABLE_count_ge_20": av["AVOIDABLE_count"] >= 20, "C_oracle_current_Union_Hit_ge_1pp": vs_current["EvidenceHit"] >= 1.0, "D_oracle_current_Recall_or_AllRecall_ge_1pp": vs_current["EvidenceRecall"] >= 1.0 or vs_current["AllEvidenceRecall"] >= 1.0, "E_C3_promotable_fraction_ge_0_50": av["C3_EXCLUSION_PROMOTABLE_TO_TOP3_RATE"] is not None and av["C3_EXCLUSION_PROMOTABLE_TO_TOP3_RATE"] >= .50, "F_integrity_firewall": True}
        engine_gate[arm] = {"ORIGINAL_SYSTEM_GATES_ORACLE_PASS": original_pass, "selector_gate_components": gate, "SELECTOR_HEADROOM_SUPPORTED": all(gate.values())}
    write(OUT / "hybrid_v2_text_p1e_ocr_rank_pre_oracle_rescues.json", {"schema_version": 1, "status": "COMPLETE", "arms": rescues})
    write(OUT / "hybrid_v2_text_p1e_ocr_rank_pre_top20_ceiling_capture.json", {"schema_version": 1, "status": "COMPLETE", "arms": top20_capture})
    write(OUT / "hybrid_v2_text_p1e_ocr_rank_pre_failure_decomposition.json", {"schema_version": 1, "status": "COMPLETE", "arms": failure_decomp})
    write(OUT / "hybrid_v2_text_p1e_ocr_rank_pre_engine_gate.json", {"schema_version": 1, "status": "COMPLETE_ORIGINAL_THRESHOLDS_UNCHANGED", "arms": engine_gate})

    supported = [arm for arm in ["PA", "TB"] if engine_gate[arm]["SELECTOR_HEADROOM_SUPPORTED"]]
    candidate = None
    if len(supported) == 1:
        candidate = supported[0]
    elif len(supported) == 2:
        promo = {a: failure_decomp[a]["D1_C3_REDUNDANCY_PROMOTABLE"] for a in supported}
        if abs(promo["PA"] - promo["TB"]) > 2:
            candidate = max(supported, key=lambda a: promo[a])
        else:
            ar = {a: oracle_metrics["arms"][a]["audited838"]["C3_union"]["AllEvidenceRecall"] for a in supported}
            if abs(ar["PA"] - ar["TB"]) >= .001:
                candidate = max(supported, key=lambda a: ar[a])
            else:
                hit = {a: oracle_metrics["arms"][a]["audited838"]["C3_union"]["EvidenceHit"] for a in supported}
                candidate = max(supported, key=lambda a: hit[a]) if abs(hit["PA"] - hit["TB"]) >= .001 else "TB"

    any_original = any(engine_gate[a]["ORIGINAL_SYSTEM_GATES_ORACLE_PASS"] for a in ["PA", "TB"])
    if not any_original:
        case, interpretation = "CASE_A", "FIXED_TOP3_ORACLE_CANNOT_MEET_SYSTEM_GATE"
    elif supported:
        case, interpretation = "CASE_C", "C3_REDUNDANCY_COMPRESSION_HEADROOM_CONFIRMED"
    else:
        semantic_only = any(engine_gate[a]["ORIGINAL_SYSTEM_GATES_ORACLE_PASS"] and engine_gate[a]["selector_gate_components"]["B_AVOIDABLE_count_ge_20"] and engine_gate[a]["selector_gate_components"]["C_oracle_current_Union_Hit_ge_1pp"] and engine_gate[a]["selector_gate_components"]["D_oracle_current_Recall_or_AllRecall_ge_1pp"] and not engine_gate[a]["selector_gate_components"]["E_C3_promotable_fraction_ge_0_50"] for a in ["PA", "TB"])
        case, interpretation = ("CASE_D", "NONREDUNDANT_SEMANTIC_RANKING_HEADROOM_ONLY") if semantic_only else ("CASE_B", "THEORETICAL_ORACLE_HEADROOM_EXISTS_BUT_NOT_PRACTICALLY_JUSTIFIED")
    decision = "TEXT_A3_V2_P1E_OCR_RANK_PRE_SELECTOR_STUDY_JUSTIFIED" if case == "CASE_C" else "TEXT_A3_V2_P1E_OCR_RANK_PRE_STOP_OCR_BRANCH"
    next_milestone = "TEXT-A3-V2-P1E-OCR-RANK-1 — FIXED-BUDGET C3-AWARE OCR COMPLEMENTARY SELECTOR" if case == "CASE_C" else "CLOSE OCR BRANCH — RETAIN CURRENT FROZEN TEXT PIPELINE"
    nomination = {"schema_version": 1, "status": "POST_SELECTION_RANK1_CANDIDATE" if candidate else "NO_RANK1_CANDIDATE", "OCR_1_deployment_winner": None, "RANK1_CANDIDATE_ENGINE": candidate, "candidate_is_OCR_deployment_winner": False, "supported_engines": supported, "case": case, "exact_interpretation": interpretation, "exact_decision": decision, "exact_next_milestone": next_milestone, "auto_launched": False}
    write(OUT / "hybrid_v2_text_p1e_ocr_rank_pre_engine_nomination.json", nomination)

    # Administrative comparison: OCR-1's committed prereg omitted final routing labels; record only, never mutate history.
    prereg_raw = subprocess.check_output(["git", "show", "0a4e8559d751a5375804a58449d542123da0cd2b:hybrid_v2_text_p1e_ocr1/HYBRID_V2_TEXT_P1E_OCR1_PREREGISTRATION.json"], cwd=ROOT)
    ocr1_prereg = json.loads(prereg_raw.decode("utf-8"))
    ocr1_lock = read(OCR / "HYBRID_V2_TEXT_P1E_OCR1_RESULT_LOCK.json")
    routing_fields_present = all(k in ocr1_prereg for k in ["interpretation", "decision", "next_milestone"])
    admin = {"schema_version": 1, "classification": "NO_ADMIN_LABEL_DEVIATION" if routing_fields_present else "ADMINISTRATIVE_LABEL_ROUTING_DEVIATION", "OCR_1_preregistration_commit": "0a4e8559d751a5375804a58449d542123da0cd2b", "preregistered_routing_fields_present": routing_fields_present, "final_result_labels": {"interpretation": ocr1_lock.get("exact_interpretation"), "decision": ocr1_lock.get("exact_final_decision"), "next_milestone": ocr1_lock.get("exact_recommended_next_milestone")}, "scientific_thresholds_changed": False, "metric_outcomes_changed": False, "OCR_rerun": False, "historical_artifact_mutated": False, "scientific_effect": False}
    write(OUT / "hybrid_v2_text_p1e_ocr_rank_pre_ocr1_admin_consistency.json", admin)

    engineering = {"schema_version": 1, "status": "COMPLETE", "artifact_loading_seconds": artifacts_loading_seconds, "query_embedding_recompute_seconds": query_encode_seconds, "rank_reconstruction_seconds": rank_reconstruction_seconds, "oracle_enumeration_seconds": oracle_seconds, "total_wall_seconds": time.perf_counter() - total_started, "peak_RSS_bytes": peak_rss, "peak_RSS_MiB": peak_rss / 1024**2 if peak_rss else None, "subsets_evaluated_total": sum(enumeration_counts), "feasible_subsets_total": feasible_total, "per_sample_engine_subset_enumeration": {"n": len(enumeration_counts), "mean": statistics.fmean(enumeration_counts), "median": statistics.median(enumeration_counts), "P95": percentile([float(x) for x in enumeration_counts], .95)}, "deployment_latency_claim": False}
    calls = {"schema_version": 1, "status": "COMPLETE", "OpenAI": 0, "GPT": 0, "Qwen": 0, "Ollama": 0, "Paddle_OCR": 0, "Tesseract_OCR": 0, "ColPali": 0, "OCR_text_generation": 0, "OCR_rerun": 0, "native_BGE_chunk_encodes": 0, "OCR_BGE_chunk_encodes": 0, "query_BGE_encodes": 838, "query_embedding_state": "QUERY_EMBEDDING_RECOMPUTE_REQUIRED", "sparse": 0, "RRF": 0, "multivector": 0, "reranker": 0, "external_inference": 0, "dataset_upload": 0}
    deviations = {"schema_version": 1, "status": "NO_SCIENTIFIC_DEVIATION", "items": [{"type": "AUTHORIZED_QUERY_RECOMPUTE", "description": "No exact persisted OCR-1 query embeddings or per-query rank lists existed; exactly 838 frozen query embeddings were recomputed once.", "scientific_effect": False}, {"type": "POPULATION_LABEL_SEMANTICS", "description": "Literal P_C3_ZERO_HIT is 193; expected n=357 is exactly P_C3_INCOMPLETE under frozen metrics.", "scientific_effect": False}, {"type": "OCR1_ADMINISTRATIVE_LABEL_ROUTING_DEVIATION", "description": "OCR-1 committed preregistration omitted explicit final interpretation/decision/next routing fields; history and scientific outcomes remain unchanged.", "scientific_effect": False}], "OCR_rerun": False, "selector_implemented": False, "manual_review": False, "ACC_F1": False}
    write(OUT / "hybrid_v2_text_p1e_ocr_rank_pre_engineering.json", engineering)
    write(OUT / "hybrid_v2_text_p1e_ocr_rank_pre_call_accounting.json", calls)
    write(OUT / "hybrid_v2_text_p1e_ocr_rank_pre_deviations.json", deviations)

    lock = {"schema_version": 1, "status": "LOCKED", "created_utc": now(), "lineage": {"starting_OCR_1_commit": "2355e71a15fe506ec953d729edd56ac3f5ca8b90", "preregistration_commit": "TO_BE_RECORDED_AT_FINALIZATION", "OCR_1_result_lock_sha256": "13816973b89705f80199d83ff5a2f4cec8576490639d72e20456f163fdd31801"}, "input_verification": read(OUT / "hybrid_v2_text_p1e_ocr_rank_pre_input_verification.json"), "population": population_artifact, "baseline_replay": baseline, "candidate_identity": {"query_embedding_sha256": query_sha, "query_embedding_shape": list(query_embeddings.shape), "candidate_rows": len(candidate_rows)}, "rank_diagnostics": rank_output, "C3_exclusion_rank": exclusion_output, "redundancy": redundancy_summary, "avoidable_loss": avoidable_summary, "score_margin": {a: {k: v for k, v in margin_summary[a].items() if k != "rows"} for a in ["PA", "TB"]}, "oracle_metrics": oracle_metrics, "oracle_delta": {"delta": deltas, "CURRENT_CAPTURE_RATIO": capture}, "oracle_rescues": rescues, "top20_ceiling_capture": top20_capture, "failure_decomposition": failure_decomp, "engine_gate": engine_gate, "nomination": nomination, "administrative_consistency": admin, "engineering": engineering, "call_accounting": calls, "deviations": deviations, "exact_interpretation": interpretation, "exact_decision": decision, "exact_next_milestone": next_milestone, "stop": True}
    write(OUT / "HYBRID_V2_TEXT_P1E_OCR_RANK_PRE_LOCK.json", lock)
    print(json.dumps({"status": "AUDIT_COMPLETE", "populations": {k: len(v) for k, v in populations.items()}, "engine_gate": engine_gate, "candidate": candidate, "interpretation": interpretation, "decision": decision, "next": next_milestone, "oracle_metrics": {a: oracle_metrics["arms"][a]["audited838"] for a in ["PA", "TB"]}}, indent=2))


if __name__ == "__main__":
    main()
