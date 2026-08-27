from __future__ import annotations

import argparse
import gc
import json
import statistics
import sys
import time
from importlib.metadata import version
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
WORKSPACE = ROOT.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(WORKSPACE / "b1_m3docrag_test" / "src"))

import torch
from huggingface_hub import snapshot_download

from b1_m3docrag.colpali_runtime import ColPaliRuntime
from b1_m3docrag.pages import load_page_metadata, render_pdf
from f11.config import BLIND_POPULATION, CACHE, COLPALI, OUTPUTS, PDFS
from f11.io_utils import (canonical_sha, question_hash, ranking_hash, read_json,
                          write_json, write_jsonl)

PAGES = CACHE / "pages_144dpi"
EMBEDDINGS = CACHE / "colpali"


def blind_rows() -> list[dict]:
    payload = read_json(BLIND_POPULATION)
    allowed = {"sample_id", "doc_id", "question"}
    if payload["phase"] != "A_BLIND_RETRIEVAL_INPUT" or any(set(row) != allowed for row in payload["rows"]):
        raise RuntimeError("ColPali received a non-blind input")
    return payload["rows"]


def cuda() -> dict:
    if not torch.cuda.is_available():
        return {"gpu_name": "cpu", "peak_cuda_allocated_mb": 0.0, "peak_cuda_reserved_mb": 0.0}
    return {"gpu_name": torch.cuda.get_device_name(0),
            "peak_cuda_allocated_mb": torch.cuda.max_memory_allocated() / 1024**2,
            "peak_cuda_reserved_mb": torch.cuda.max_memory_reserved() / 1024**2}


def runtime() -> ColPaliRuntime:
    backbone = snapshot_download(COLPALI["backbone"], revision=COLPALI["backbone_revision"], local_files_only=True)
    adapter = snapshot_download(COLPALI["adapter"], revision=COLPALI["adapter_revision"], local_files_only=True)
    instance = ColPaliRuntime(backbone, adapter)
    instance.backbone = COLPALI["backbone"]
    instance.adapter = COLPALI["adapter"]
    return instance


def render() -> None:
    docs = list(dict.fromkeys(row["doc_id"] for row in blind_rows()))
    results = []
    for number, doc_id in enumerate(docs, 1):
        started = time.perf_counter()
        metadata = render_pdf(PDFS / doc_id, doc_id, PAGES, dpi=COLPALI["dpi"], force=False)
        results.append({"doc_id": doc_id, "page_count": metadata["number_of_pages"],
                        "render_seconds": time.perf_counter() - started,
                        "source_sha256": metadata["source_sha256"], "dpi": metadata["dpi"]})
        if number % 20 == 0 or number == len(docs):
            write_json(OUTPUTS / "f11_colpali_render_telemetry.json", {"documents": results})
            print(json.dumps({"progress": f"{number}/{len(docs)}"}))


def embed() -> None:
    docs = list(dict.fromkeys(row["doc_id"] for row in blind_rows()))
    model = runtime()
    results = []
    for number, doc_id in enumerate(docs, 1):
        metadata = model.embed_document(doc_id, PAGES, EMBEDDINGS, batch_size=COLPALI["batch_size"], force=False)
        metadata.update({"backbone_revision": COLPALI["backbone_revision"],
                         "adapter_revision": COLPALI["adapter_revision"], "render_dpi": COLPALI["dpi"]})
        write_json(EMBEDDINGS / doc_id / "metadata.json", {key: value for key, value in metadata.items() if key != "cache_hit"})
        embedding_path = EMBEDDINGS / doc_id / "embeddings.pt"
        results.append({"doc_id": doc_id, "page_count": metadata["number_of_pages"],
                        "embedding_seconds": float(metadata["elapsed_ms"]) / 1000,
                        "embedding_bytes": embedding_path.stat().st_size,
                        "cache_hit": metadata.get("cache_hit", False),
                        "peak_vram_mb": metadata.get("peak_vram_mb", 0.0)})
        if number % 20 == 0 or number == len(docs):
            write_json(OUTPUTS / "f11_colpali_embedding_telemetry.json", {"documents": results,
                       "total_embedding_bytes": sum(row["embedding_bytes"] for row in results), **cuda()})
            print(json.dumps({"progress": f"{number}/{len(docs)}"}))
    del model
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()


def retrieve() -> None:
    samples = blind_rows()
    model = runtime()
    rows, latencies = [], []
    config_hash = canonical_sha(COLPALI)
    for number, sample in enumerate(samples, 1):
        metadata = read_json(EMBEDDINGS / sample["doc_id"] / "metadata.json")
        expected = {"model_name": COLPALI["backbone"], "adapter_name": COLPALI["adapter"],
                    "backbone_revision": COLPALI["backbone_revision"],
                    "adapter_revision": COLPALI["adapter_revision"], "render_dpi": COLPALI["dpi"]}
        if any(metadata.get(key) != value for key, value in expected.items()):
            raise RuntimeError(f"ColPali cache identity mismatch for {sample['doc_id']}: {metadata}")
        page_metadata = load_page_metadata(sample["doc_id"], PAGES)
        embeddings = torch.load(EMBEDDINGS / sample["doc_id"] / "embeddings.pt",
                                map_location="cpu", weights_only=True)
        if embeddings.shape[0] != page_metadata["number_of_pages"]:
            raise RuntimeError("ColPali embedding/page mismatch")
        started = time.perf_counter()
        query = model.retriever.encode_queries([sample["question"]], batch_size=1, to_cpu=True)
        score_tensor = model.retriever.processor.score_multi_vector(
            query, [embeddings[index] for index in range(embeddings.shape[0])]
        )[0].float().cpu()
        ordered = sorted(range(len(score_tensor)), key=lambda page: (-float(score_tensor[page]), page))
        scores = [float(score_tensor[page]) for page in ordered]
        elapsed = (time.perf_counter() - started) * 1000
        latencies.append(elapsed)
        rows.append({"sample_id": sample["sample_id"], "doc_id": sample["doc_id"],
                     "question_hash": question_hash(sample["question"]), "page_count": len(ordered),
                     "ordered_pages": ordered, "scores": scores, "model_config_sha256": config_hash,
                     "ranking_sha256": ranking_hash(sample["sample_id"], sample["doc_id"], ordered, scores),
                     "query_and_scoring_ms": round(elapsed, 3)})
        if number % 20 == 0 or number == len(samples):
            write_jsonl(OUTPUTS / "f11_colpali_full_rankings.jsonl", rows)
            print(json.dumps({"progress": f"{number}/{len(samples)}"}))
    write_json(OUTPUTS / "f11_colpali_query_telemetry.json", {"queries": len(rows),
               "average_query_ms": statistics.fmean(latencies), "max_query_ms": max(latencies),
               "torch": torch.__version__, "cuda": torch.version.cuda,
               "transformers": version("transformers"), "colpali_engine": version("colpali-engine"), **cuda()})
    del model
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=("render", "embed", "retrieve"))
    {"render": render, "embed": embed, "retrieve": retrieve}[parser.parse_args().command]()
