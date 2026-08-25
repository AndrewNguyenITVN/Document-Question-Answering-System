from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from huggingface_hub import snapshot_download

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from common import CACHE, DATASET_ROOT, OUTPUTS, WORKSPACE, load_population, write_json, write_jsonl

sys.path.insert(0, str(WORKSPACE / "b1_m3docrag_test" / "src"))
from b1_m3docrag.colpali_runtime import ColPaliRuntime
from b1_m3docrag.gpu import peak_vram_mb
from b1_m3docrag.pages import load_page_metadata, render_pdf

BACKBONE = "vidore/colpaligemma-3b-pt-448-base"
ADAPTER = "vidore/colpali-v1.2"
BACKBONE_REVISION = "30ab955d073de4a91dc5a288e8c97226647e3e5a"
ADAPTER_REVISION = "6e6cf48566f6fbb8eb429a4bf90f39006d703317"
PAGES = CACHE / "b1_pages"
EMBEDDINGS = CACHE / "b1_colpali"


def load_runtime() -> ColPaliRuntime:
    """Load pinned snapshots locally while preserving canonical IDs in cache metadata."""
    backbone_path = snapshot_download(BACKBONE, revision=BACKBONE_REVISION, local_files_only=True)
    adapter_path = snapshot_download(ADAPTER, revision=ADAPTER_REVISION, local_files_only=True)
    runtime = ColPaliRuntime(backbone_path, adapter_path)
    # Cache compatibility/provenance must use stable model IDs, not machine-local paths.
    runtime.backbone = BACKBONE
    runtime.adapter = ADAPTER
    return runtime


def render() -> None:
    docs = list(dict.fromkeys(row["doc_id"] for row in load_population()))
    results = []
    for number, doc_id in enumerate(docs, 1):
        metadata = render_pdf(DATASET_ROOT / "documents" / doc_id, doc_id, PAGES, 144, False)
        results.append({"doc_id": doc_id, "pages": metadata["number_of_pages"]})
        print(json.dumps({"progress": f"{number}/{len(docs)}", **results[-1]}))
    write_json(OUTPUTS / "b1_render_telemetry.json", {"documents": results})


def embed() -> None:
    docs = list(dict.fromkeys(row["doc_id"] for row in load_population()))
    runtime = load_runtime()
    results = []
    for number, doc_id in enumerate(docs, 1):
        metadata = runtime.embed_document(doc_id, PAGES, EMBEDDINGS, batch_size=1, force=False)
        results.append(metadata)
        write_json(OUTPUTS / "b1_embedding_telemetry.json", {"documents": results,
                   "peak_vram_mb": max(float(r.get("peak_vram_mb", 0)) for r in results)})
        print(json.dumps({"progress": f"{number}/{len(docs)}", "doc_id": doc_id,
                          "pages": metadata["number_of_pages"], "cache_hit": metadata.get("cache_hit", False),
                          "peak_vram_mb": metadata.get("peak_vram_mb", 0)}))


def retrieve() -> None:
    population = load_population()
    runtime = load_runtime()
    rows, times = [], []
    for number, sample in enumerate(population, 1):
        page_count = load_page_metadata(sample["doc_id"], PAGES)["number_of_pages"]
        results, elapsed = runtime.retrieve(sample["question"], sample["doc_id"], PAGES, EMBEDDINGS, page_count)
        if len(results) != page_count or sorted(r["page_idx"] for r in results) != list(range(page_count)):
            raise ValueError(f"Incomplete ColPali ranking for {sample['sample_id']}")
        row = {"sample_id": sample["sample_id"], "doc_id": sample["doc_id"], "question": sample["question"],
               "raw_gold_pages": sample["raw_evidence_pages"], "audited_gold_pages": sample["audited_evidence_pages"],
               "evidence_sources": sample["evidence_sources"], "page_count": page_count,
               "ranking": [{"page_idx": r["page_idx"], "score": r["score"], "rank": r["rank"]} for r in results],
               "retrieved_pages": [r["page_idx"] for r in results[:5]], "retrieval_ms": elapsed,
               "peak_vram_mb": peak_vram_mb()}
        rows.append(row); times.append(elapsed)
        write_jsonl(OUTPUTS / "b1_colpali_full_rankings.jsonl", rows)
        print(json.dumps({"progress": f"{number}/150", "sample_id": sample["sample_id"],
                          "top5": row["retrieved_pages"]}))
    write_json(OUTPUTS / "b1_query_telemetry.json", {"queries": len(rows),
               "average_retrieval_ms": sum(times)/len(times), "max_retrieval_ms": max(times),
               "peak_vram_mb": peak_vram_mb()})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(); parser.add_argument("command", choices=("render", "embed", "retrieve"))
    {"render": render, "embed": embed, "retrieve": retrieve}[parser.parse_args().command]()
