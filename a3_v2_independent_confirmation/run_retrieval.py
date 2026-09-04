from __future__ import annotations

import argparse
import gc
import hashlib
import json
import math
import os
import statistics
import subprocess
import sys
import time
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
CACHE = Path(os.environ.get("A3V2_CACHE_ROOT", r"D:\LuanVan\a3_v2_independent_confirmation_cache"))
SOURCE_CACHE = ROOT / "hybrid_p1a_sciegqa" / "cache"
SOURCE_BGE = SOURCE_CACHE / "bge_chunks" / "9bdca77be633cc3259d7e3739d35b38ab00bf5d9"
SOURCE_PAGES = SOURCE_CACHE / "native_text" / "9bdca77be633cc3259d7e3739d35b38ab00bf5d9" / "pages.jsonl"

BGE_MODEL = "BAAI/bge-m3"
BGE_REVISION = "5617a9f61b028005a4858fdac845db406aefb181"
COLPALI_BACKBONE = "vidore/colpaligemma-3b-pt-448-base"
COLPALI_BACKBONE_REVISION = "30ab955d073de4a91dc5a288e8c97226647e3e5a"
COLPALI_ADAPTER = "vidore/colpali-v1.2"
COLPALI_ADAPTER_REVISION = "6e6cf48566f6fbb8eb429a4bf90f39006d703317"
RERANKER_MODEL = "BAAI/bge-reranker-v2-m3"
RERANKER_REVISION = "953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e"
QWEN_REVISION = "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b"
HF = Path.home() / ".cache" / "huggingface" / "hub"
BGE_SNAPSHOT = HF / "models--BAAI--bge-m3" / "snapshots" / BGE_REVISION
RERANKER_SNAPSHOT = HF / "models--BAAI--bge-reranker-v2-m3" / "snapshots" / RERANKER_REVISION
QWEN_SNAPSHOT = HF / "models--Qwen--Qwen3-VL-8B-Instruct" / "snapshots" / QWEN_REVISION
BACKBONE_SNAPSHOT = HF / "models--vidore--colpaligemma-3b-pt-448-base" / "snapshots" / COLPALI_BACKBONE_REVISION
ADAPTER_SNAPSHOT = HF / "models--vidore--colpali-v1.2" / "snapshots" / COLPALI_ADAPTER_REVISION
SEED = 20260904


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def sha_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def canonical_sha(value: Any) -> str:
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return sha_text(raw)


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path):
    with path.open("r", encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8", newline="\n") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")
    os.replace(temporary, path)


def manifest(split: str) -> dict:
    value = read_json(HERE / f"{split}_manifest.json")
    expected = {"dev": (80, 16), "test": (320, 64)}[split]
    if (value["qa"], value["documents"]) != expected or value["gold_fields_present"]:
        raise RuntimeError("Manifest/gold firewall failure")
    return value


def output(split: str, name: str) -> Path:
    return HERE / f"{split}_{name}"


def source_chunk_dir(doc_id: str) -> Path:
    matches = []
    for path in SOURCE_BGE.glob(f"{doc_id}-*"):
        metadata = read_json(path / "metadata.json")
        if metadata.get("doc_id") == doc_id:
            matches.append(path)
    if len(matches) != 1:
        raise RuntimeError(f"Source BGE cache mapping failure for {doc_id}: {matches}")
    return matches[0]


def docs(split: str) -> list[dict]:
    rows = manifest(split)["samples"]
    return list({row["doc_id"]: row for row in rows}.values())


def verify_common(split: str) -> None:
    if subprocess.check_output(["git", "branch", "--show-current"], cwd=ROOT, text=True).strip() != "a3-v2-independent-confirmation":
        raise RuntimeError("Wrong branch")
    if subprocess.check_output(["git", "merge-base", "HEAD", "5ce7931da74f396ec36a2897a48d7e231f183d68"], cwd=ROOT, text=True).strip() != "5ce7931da74f396ec36a2897a48d7e231f183d68":
        raise RuntimeError("Wrong lineage")
    pop_lock = read_json(HERE / "POPULATION_LOCK.json")
    if pop_lock["independence_status"] != "PASS_GENUINELY_INDEPENDENT":
        raise RuntimeError("Independence not locked")
    if sha_file(HERE / f"{split}_manifest.json") != pop_lock[split]["sha256"]:
        raise RuntimeError("Manifest drift")
    for path in (BGE_SNAPSHOT, RERANKER_SNAPSHOT, QWEN_SNAPSHOT, BACKBONE_SNAPSHOT, ADAPTER_SNAPSHOT):
        if not path.is_dir():
            raise RuntimeError(f"Missing pinned snapshot: {path}")


def cache_manifest_path(split: str, channel: str) -> Path:
    return output(split, f"{channel}_cache_manifest.json")


def index_bge(split: str) -> None:
    verify_common(split)
    sys.path.insert(0, str(ROOT / "b0_bge_m3_test" / "src"))
    from b0_bge.bge_runtime import BGERuntime
    import torch

    runtime = BGERuntime(BGE_MODEL, BGE_REVISION, use_fp16=True, local_files_only=True)
    records = []
    for number, doc in enumerate(docs(split), 1):
        doc_id = doc["doc_id"]
        source = source_chunk_dir(doc_id)
        chunks_path = source / "chunks.jsonl"
        chunks = read_jsonl(chunks_path)
        target = CACHE / split / "bge" / doc_id
        embeddings_path = target / "embeddings.pt"
        metadata_path = target / "metadata.json"
        identity = {
            "doc_id": doc_id,
            "pdf_sha256": doc["pdf_sha256"],
            "source_chunks_sha256": sha_file(chunks_path),
            "model": BGE_MODEL,
            "revision": BGE_REVISION,
            "chunk_size": 512,
            "chunk_overlap": 64,
            "normalized": True,
            "dimensions": 1024,
        }
        reused = False
        if embeddings_path.is_file() and metadata_path.is_file():
            old = read_json(metadata_path)
            tensor = torch.load(embeddings_path, map_location="cpu", weights_only=True)
            reused = all(old.get(k) == v for k, v in identity.items()) and tuple(tensor.shape) == (len(chunks), 1024)
        if not reused:
            started = time.perf_counter()
            dense = runtime.encode([row["text"] for row in chunks], batch_size=4, max_length=512)
            elapsed = time.perf_counter() - started
            tensor = torch.from_numpy(dense).cpu()
            target.mkdir(parents=True, exist_ok=True)
            torch.save(tensor, embeddings_path)
            write_json(metadata_path, identity | {"created_utc": now(), "shape": list(tensor.shape), "dtype": str(tensor.dtype), "encode_seconds": elapsed})
        records.append(identity | {"chunks": len(chunks), "cache_reused": reused,
                                   "embeddings_path": str(embeddings_path), "embeddings_sha256": sha_file(embeddings_path)})
        print(json.dumps({"bge_index": number, "total": len(docs(split)), "doc": doc_id, "reused": reused}), flush=True)
    write_json(cache_manifest_path(split, "bge"), {"status": "BGE_INDEX_COMPLETE_NO_QUERIES", "split": split,
               "model_load_ms": runtime.load_ms, "documents": records, "external_calls": 0, "gold_loaded": False})


def retrieve_bge(split: str) -> None:
    verify_common(split)
    sys.path.insert(0, str(ROOT / "b0_bge_m3_test" / "src"))
    from b0_bge.bge_runtime import BGERuntime
    import torch

    runtime = BGERuntime(BGE_MODEL, BGE_REVISION, use_fp16=True, local_files_only=True)
    rows, latencies = [], []
    caches = {}
    for doc in docs(split):
        doc_id = doc["doc_id"]
        source = source_chunk_dir(doc_id)
        chunks = read_jsonl(source / "chunks.jsonl")
        target = CACHE / split / "bge" / doc_id
        metadata = read_json(target / "metadata.json")
        if metadata["source_chunks_sha256"] != sha_file(source / "chunks.jsonl"):
            raise RuntimeError("BGE chunk drift")
        embeddings = torch.load(target / "embeddings.pt", map_location="cpu", weights_only=True).float()
        if tuple(embeddings.shape) != (len(chunks), 1024):
            raise RuntimeError("BGE embedding alignment failure")
        caches[doc_id] = (chunks, embeddings)
    for number, sample in enumerate(manifest(split)["samples"], 1):
        chunks, embeddings = caches[sample["doc_id"]]
        started = time.perf_counter()
        query = runtime.encode([sample["question"]], batch_size=1, max_length=512)[0]
        scores = (embeddings @ torch.from_numpy(query).float()).tolist()
        ranking = sorted(range(len(chunks)), key=lambda i: (-float(scores[i]), int(chunks[i]["page_idx"]), int(chunks[i]["chunk_idx"]), chunks[i]["chunk_id"]))
        elapsed = (time.perf_counter() - started) * 1000
        latencies.append(elapsed)
        candidates = [{"chunk_id": chunks[i]["chunk_id"], "page_idx": int(chunks[i]["page_idx"]),
                       "chunk_idx": int(chunks[i]["chunk_idx"]), "original_dense_rank": rank,
                       "original_dense_score": float(scores[i])} for rank, i in enumerate(ranking[:20], 1)]
        rows.append({"status": "RAW_NO_GOLD", "sample_id": sample["sample_id"], "doc_id": sample["doc_id"],
                     "question_sha256": sample["question_sha256"], "candidate_count": len(candidates),
                     "candidates": candidates, "query_and_scoring_ms": elapsed})
        if number % 20 == 0 or number == manifest(split)["qa"]:
            print(json.dumps({"bge_retrieve": number, "total": manifest(split)["qa"]}), flush=True)
    write_jsonl(output(split, "bge_raw.jsonl"), rows)
    write_json(output(split, "bge_telemetry.json"), {"queries": len(rows), "model_load_ms": runtime.load_ms,
               "mean_ms": statistics.fmean(latencies), "p95_ms": sorted(latencies)[math.ceil(.95*len(latencies))-1],
               "gold_loaded": False, "external_calls": 0})


def render_colpali(split: str) -> None:
    verify_common(split)
    sys.path.insert(0, str(ROOT / "b1_m3docrag_test" / "src"))
    from b1_m3docrag.pages import render_pdf

    records = []
    pages_root = CACHE / split / "pages_144dpi"
    for number, doc in enumerate(docs(split), 1):
        path = ROOT / doc["pdf_relative_path"]
        if sha_file(path) != doc["pdf_sha256"]:
            raise RuntimeError("PDF drift")
        started = time.perf_counter()
        metadata = render_pdf(path, doc["doc_id"], pages_root, dpi=144, force=False)
        records.append({"doc_id": doc["doc_id"], "pages": metadata["number_of_pages"],
                        "source_sha256": metadata["source_sha256"], "render_seconds": time.perf_counter()-started})
        print(json.dumps({"render": number, "total": len(docs(split)), "doc": doc["doc_id"]}), flush=True)
    write_json(cache_manifest_path(split, "render"), {"status": "RENDER_COMPLETE_NO_QUERIES", "split": split,
               "dpi": 144, "documents": records, "gold_loaded": False, "external_calls": 0})


def colpali_runtime():
    sys.path.insert(0, str(ROOT / "b1_m3docrag_test" / "src"))
    from b1_m3docrag.colpali_runtime import ColPaliRuntime
    runtime = ColPaliRuntime(str(BACKBONE_SNAPSHOT), str(ADAPTER_SNAPSHOT))
    runtime.backbone = COLPALI_BACKBONE
    runtime.adapter = COLPALI_ADAPTER
    return runtime


def embed_colpali(split: str) -> None:
    verify_common(split)
    import torch
    runtime = colpali_runtime()
    pages_root = CACHE / split / "pages_144dpi"
    embed_root = CACHE / split / "colpali"
    records = []
    for number, doc in enumerate(docs(split), 1):
        metadata = runtime.embed_document(doc["doc_id"], pages_root, embed_root, batch_size=1, force=False)
        metadata.update({"backbone_revision": COLPALI_BACKBONE_REVISION, "adapter_revision": COLPALI_ADAPTER_REVISION,
                         "render_dpi": 144, "pdf_sha256": doc["pdf_sha256"]})
        write_json(embed_root / doc["doc_id"] / "metadata.json", {k: v for k, v in metadata.items() if k != "cache_hit"})
        records.append({"doc_id": doc["doc_id"], "pages": metadata["number_of_pages"],
                        "cache_reused": bool(metadata.get("cache_hit", False)),
                        "embedding_sha256": sha_file(embed_root / doc["doc_id"] / "embeddings.pt")})
        print(json.dumps({"colpali_embed": number, "total": len(docs(split)), "doc": doc["doc_id"],
                          "reused": bool(metadata.get("cache_hit", False))}), flush=True)
    write_json(cache_manifest_path(split, "colpali"), {"status": "COLPALI_INDEX_COMPLETE_NO_QUERIES", "split": split,
               "documents": records, "peak_cuda_allocated_mb": torch.cuda.max_memory_allocated()/1024**2,
               "peak_cuda_reserved_mb": torch.cuda.max_memory_reserved()/1024**2, "gold_loaded": False, "external_calls": 0})


def retrieve_colpali(split: str) -> None:
    verify_common(split)
    import torch
    sys.path.insert(0, str(ROOT / "b1_m3docrag_test" / "src"))
    from b1_m3docrag.pages import load_page_metadata
    runtime = colpali_runtime()
    pages_root = CACHE / split / "pages_144dpi"
    embed_root = CACHE / split / "colpali"
    rows, latencies = [], []
    for number, sample in enumerate(manifest(split)["samples"], 1):
        metadata = read_json(embed_root / sample["doc_id"] / "metadata.json")
        required = {"model_name": COLPALI_BACKBONE, "adapter_name": COLPALI_ADAPTER,
                    "backbone_revision": COLPALI_BACKBONE_REVISION, "adapter_revision": COLPALI_ADAPTER_REVISION,
                    "render_dpi": 144, "pdf_sha256": sample["pdf_sha256"]}
        if any(metadata.get(k) != v for k, v in required.items()):
            raise RuntimeError("ColPali identity failure")
        page_meta = load_page_metadata(sample["doc_id"], pages_root)
        embeddings = torch.load(embed_root / sample["doc_id"] / "embeddings.pt", map_location="cpu", weights_only=True)
        started = time.perf_counter()
        query = runtime.retriever.encode_queries([sample["question"]], batch_size=1, to_cpu=True)
        scores = runtime.retriever.processor.score_multi_vector(query, [embeddings[i] for i in range(len(embeddings))])[0].float().cpu()
        ordered = sorted(range(len(scores)), key=lambda page: (-float(scores[page]), page))
        elapsed = (time.perf_counter()-started)*1000
        latencies.append(elapsed)
        top3 = ordered[:3]
        image_paths = [str((pages_root / sample["doc_id"] / page_meta["pages"][p]["image_path"]).resolve()) for p in top3]
        rows.append({"status": "RAW_NO_GOLD", "sample_id": sample["sample_id"], "doc_id": sample["doc_id"],
                     "question_sha256": sample["question_sha256"], "page_count": len(ordered), "ordered_pages": ordered,
                     "scores": [float(scores[p]) for p in ordered], "c3_pages": top3, "c3_image_paths": image_paths,
                     "c3_image_sha256": [sha_file(Path(p)) for p in image_paths], "query_and_scoring_ms": elapsed})
        if number % 20 == 0 or number == manifest(split)["qa"]:
            print(json.dumps({"colpali_retrieve": number, "total": manifest(split)["qa"]}), flush=True)
    write_jsonl(output(split, "colpali_raw.jsonl"), rows)
    write_json(output(split, "colpali_telemetry.json"), {"queries": len(rows), "mean_ms": statistics.fmean(latencies),
               "p95_ms": sorted(latencies)[math.ceil(.95*len(latencies))-1],
               "peak_cuda_allocated_mb": torch.cuda.max_memory_allocated()/1024**2,
               "peak_cuda_reserved_mb": torch.cuda.max_memory_reserved()/1024**2,
               "gold_loaded": False, "external_calls": 0})


def flat_span(candidate: dict, chunk: dict) -> dict:
    raw = str(chunk["text"]).strip()
    return {"doc_id": chunk["doc_id"], "page_idx": int(chunk["page_idx"]), "display_page": int(chunk["page_idx"])+1,
            "source_chunk_ids": [chunk["chunk_id"]], "source_bge_ranks": [candidate["original_dense_rank"]],
            "source_bge_scores": [candidate["original_dense_score"]], "best_bge_rank": candidate["original_dense_rank"],
            "best_bge_score": candidate["original_dense_score"], "span_id": "flat-"+sha_text(chunk["chunk_id"]+raw)[:20],
            "char_start": None, "char_end": None, "span_type": "flat_chunk", "raw_source_text": raw,
            "raw_source_text_sha256": sha_text(raw), "normalized_text_sha256": sha_text(" ".join(raw.casefold().split())),
            "candidate_overlap_chars": None, "attached_heading": False, "attached_caption_neighbor": False,
            "offset_fallback": True}


def score_spans(question: str, spans: list[dict], tokenizer, model, device, torch) -> list[dict]:
    scores = []
    with torch.inference_mode():
        for start in range(0, len(spans), 8):
            batch = spans[start:start+8]
            encoded = tokenizer([question]*len(batch), [x["raw_source_text"] for x in batch], padding=True,
                                truncation=True, max_length=512, return_tensors="pt")
            logits = model(**{k: v.to(device) for k, v in encoded.items()}, return_dict=True).logits.view(-1).float().cpu().tolist()
            scores.extend(float(x) for x in logits)
    if device.type == "cuda":
        torch.cuda.synchronize()
    ranked = [{**span, "reranker_score": score} for span, score in zip(spans, scores)]
    ranked.sort(key=lambda x: (-x["reranker_score"], -x["best_bge_score"], x["best_bge_rank"], x["display_page"],
                               -1 if x["char_start"] is None else x["char_start"], x["span_id"]))
    return ranked


def compact_packed(packed: dict) -> dict:
    return {"accepted": packed["accepted"], "accepted_pages": sorted({int(x["page_idx"]) for x in packed["accepted"]}),
            "accepted_count": len(packed["accepted"]), "retained_qwen_content_tokens": packed["retained_qwen_content_tokens"],
            "packed_content_sha256": canonical_sha([{"page": x["page_idx"], "text": x["text"]} for x in packed["accepted"]]),
            "records": packed["records"]}


def rerank(split: str) -> None:
    verify_common(split)
    bge_rows = read_jsonl(output(split, "bge_raw.jsonl"))
    cp_rows = read_jsonl(output(split, "colpali_raw.jsonl"))
    samples = manifest(split)["samples"]
    if not (len(samples) == len(bge_rows) == len(cp_rows)):
        raise RuntimeError("Raw input count mismatch")

    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer
    sys.path.insert(0, str(ROOT / "a3_v2_structure_rerank_smoke"))
    import run_smoke as smoke
    sys.path.insert(0, str(ROOT / "hybrid_v1_p1"))
    from core import rank_and_pack

    torch.manual_seed(SEED)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(SEED)
        torch.cuda.empty_cache()
        torch.cuda.reset_peak_memory_stats()
    torch.backends.cuda.matmul.allow_tf32 = False
    bge_tokenizer = AutoTokenizer.from_pretrained(str(BGE_SNAPSHOT), local_files_only=True, use_fast=True)
    qwen_tokenizer = AutoTokenizer.from_pretrained(str(QWEN_SNAPSHOT), local_files_only=True, use_fast=True)
    ce_tokenizer = AutoTokenizer.from_pretrained(str(RERANKER_SNAPSHOT), local_files_only=True, use_fast=True)
    device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
    dtype = torch.float16 if device.type == "cuda" else torch.float32
    load_started = time.perf_counter()
    model = AutoModelForSequenceClassification.from_pretrained(str(RERANKER_SNAPSHOT), local_files_only=True,
                                                               dtype=dtype, trust_remote_code=False).to(device).eval()
    model_load_ms = (time.perf_counter()-load_started)*1000
    pages = {(row["doc_id"], int(row["page_idx"])): row["text"] for row in read_jsonl(SOURCE_PAGES)}
    chunk_cache = {doc["doc_id"]: {x["chunk_id"]: x for x in read_jsonl(source_chunk_dir(doc["doc_id"])/"chunks.jsonl")}
                   for doc in docs(split)}
    results, total_times, ce_times = [], [], []
    for number, (sample, bge, cp) in enumerate(zip(samples, bge_rows, cp_rows), 1):
        if not (sample["sample_id"] == bge["sample_id"] == cp["sample_id"]):
            raise RuntimeError("Sample alignment failure")
        started = time.perf_counter()
        candidates = bge["candidates"]
        chunks = [chunk_cache[sample["doc_id"]][x["chunk_id"]] for x in candidates]
        dense_scores = [x["original_dense_score"] for x in candidates]
        d0 = compact_packed(rank_and_pack(qwen_tokenizer, chunks, dense_scores, cp["c3_pages"], 3, 1024))
        constructed = []
        for candidate, chunk in zip(candidates, chunks):
            constructed.extend(smoke.build_spans_for_candidate(candidate, chunk,
                               pages[(sample["doc_id"], int(chunk["page_idx"]))], bge_tokenizer))
        spans = smoke.merge_exact_spans(constructed)
        d1_ranked = sorted(spans, key=lambda x: (-x["best_bge_score"], x["best_bge_rank"], x["display_page"],
                                                 -1 if x["char_start"] is None else x["char_start"], x["span_id"]))
        d1 = compact_packed(smoke.pack_spans(d1_ranked, qwen_tokenizer)) if split == "dev" else None
        ce_started = time.perf_counter()
        d3_ranked = score_spans(sample["question"], spans, ce_tokenizer, model, device, torch)
        d3 = compact_packed(smoke.pack_spans(d3_ranked, qwen_tokenizer))
        d2 = None
        if split == "dev":
            flats = [flat_span(candidate, chunk) for candidate, chunk in zip(candidates, chunks)]
            d2_ranked = score_spans(sample["question"], flats, ce_tokenizer, model, device, torch)
            d2 = compact_packed(smoke.pack_spans(d2_ranked, qwen_tokenizer))
        ce_ms = (time.perf_counter()-ce_started)*1000
        total_ms = (time.perf_counter()-started)*1000
        ce_times.append(ce_ms); total_times.append(total_ms)
        arms = {"D0_A3_FROZEN": d0, "D3_SPAN_CE": d3}
        if split == "dev":
            arms.update({"D1_SPAN_BGE": d1, "D2_FLAT_CE": d2})
        results.append({"status": "RAW_RETRIEVAL_NO_GOLD", "sample_id": sample["sample_id"], "doc_id": sample["doc_id"],
                        "question_sha256": sample["question_sha256"], "c3_pages": cp["c3_pages"],
                        "candidate_count": len(candidates), "constructed_spans": len(constructed), "merged_spans": len(spans),
                        "arms": arms, "latency_ms": {"cross_encoder_all_required_arms": ce_ms, "total_rerank_pack": total_ms}})
        if number % 10 == 0 or number == len(samples):
            print(json.dumps({"rerank": number, "total": len(samples), "split": split, "last_ms": round(total_ms, 2)}), flush=True)
    raw = output(split, "retrieval_raw.jsonl")
    write_jsonl(raw, results)
    lock = {"schema_version": 1, "status": f"{split.upper()}_RETRIEVAL_RAW_LOCKED_NO_GOLD", "created_utc": now(),
            "split_manifest_sha256": sha_file(HERE/f"{split}_manifest.json"), "bge_raw_sha256": sha_file(output(split,"bge_raw.jsonl")),
            "colpali_raw_sha256": sha_file(output(split,"colpali_raw.jsonl")), "raw_sha256": sha_file(raw),
            "rows": len(results), "documents": len({x["doc_id"] for x in results}), "gold_loaded": False,
            "Qwen_calls": 0, "external_calls": 0, "reranker": {"model": RERANKER_MODEL, "revision": RERANKER_REVISION,
            "device": str(device), "dtype": str(dtype), "load_ms": model_load_ms},
            "latency_ms": {"mean": statistics.fmean(total_times), "p95": sorted(total_times)[math.ceil(.95*len(total_times))-1],
                           "ce_mean": statistics.fmean(ce_times), "ce_p95": sorted(ce_times)[math.ceil(.95*len(ce_times))-1]},
            "memory": {"peak_cuda_allocated_mb": torch.cuda.max_memory_allocated()/1024**2 if device.type=="cuda" else 0,
                       "peak_cuda_reserved_mb": torch.cuda.max_memory_reserved()/1024**2 if device.type=="cuda" else 0,
                       "OOM": 0, "CPU_offload": device.type != "cuda"},
            "token_cap_pass": all(arm["retained_qwen_content_tokens"] <= 1024 for row in results for arm in row["arms"].values())}
    write_json(output(split, "RETRIEVAL_RAW_LOCK.json"), lock)
    print(json.dumps({"status": lock["status"], "raw_sha256": lock["raw_sha256"], "mean_ms": lock["latency_ms"]["mean"]}, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["bge-index", "bge-retrieve", "render", "colpali-embed", "colpali-retrieve", "rerank"])
    parser.add_argument("split", choices=["dev", "test"])
    args = parser.parse_args()
    commands = {"bge-index": index_bge, "bge-retrieve": retrieve_bge, "render": render_colpali,
                "colpali-embed": embed_colpali, "colpali-retrieve": retrieve_colpali, "rerank": rerank}
    commands[args.command](args.split)


if __name__ == "__main__":
    main()
