from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import torch
from PIL import Image

# Import the pinned clone directly without installing into or writing egg-info
# inside upstream/. This keeps the upstream checkout byte-for-byte clean.
UPSTREAM_SRC = Path(__file__).resolve().parents[2] / "upstream" / "src"
if str(UPSTREAM_SRC) not in sys.path:
    sys.path.insert(0, str(UPSTREAM_SRC))

_previous_dont_write_bytecode = sys.dont_write_bytecode
sys.dont_write_bytecode = True
from m3docrag.retrieval.colpali import ColPaliRetrievalModel
sys.dont_write_bytecode = _previous_dont_write_bytecode

from .gpu import peak_vram_mb, reset_peak_vram
from .pages import load_page_metadata


class ColPaliRuntime:
    """Thin wrapper around Bloomberg M3DocRAG's ColPali implementation."""

    def __init__(self, backbone: str, adapter: str):
        reset_peak_vram()
        self.backbone = backbone
        self.adapter = adapter
        self.retriever = ColPaliRetrievalModel(
            backbone_name_or_path=backbone,
            adapter_name_or_path=adapter,
            dtype=torch.bfloat16,
        )
        self.retriever.model.eval()
        if torch.cuda.is_available():
            self.retriever.model.to("cuda")

    def embed_document(self, doc_id: str, pages_root: Path, embeddings_root: Path, batch_size: int = 1, force: bool = False) -> dict:
        page_meta = load_page_metadata(doc_id, pages_root)
        out_dir = embeddings_root / doc_id
        metadata_path = out_dir / "metadata.json"
        embedding_path = out_dir / "embeddings.pt"
        if metadata_path.exists() and embedding_path.exists() and not force:
            cached = json.loads(metadata_path.read_text(encoding="utf-8"))
            if (
                cached.get("model_name") == self.backbone
                and cached.get("adapter_name") == self.adapter
                and cached.get("number_of_pages") == page_meta["number_of_pages"]
            ):
                return {**cached, "cache_hit": True}
        images = [Image.open(pages_root / doc_id / p["image_path"]).convert("RGB") for p in page_meta["pages"]]
        started = time.perf_counter()
        embeddings = self.retriever.encode_images(
            images, batch_size=batch_size, to_cpu=True, use_tqdm=True
        )
        tensor = torch.stack([embedding.detach().cpu() for embedding in embeddings])
        out_dir.mkdir(parents=True, exist_ok=True)
        torch.save(tensor, embedding_path)
        metadata = {
            "doc_id": doc_id,
            "model_name": self.backbone,
            "adapter_name": self.adapter,
            "number_of_pages": tensor.shape[0],
            "page_indices": list(range(tensor.shape[0])),
            "embedding_shape": list(tensor.shape),
            "dtype": str(tensor.dtype).replace("torch.", ""),
            "storage_device": "cpu",
            "batch_size": batch_size,
            "elapsed_ms": round((time.perf_counter() - started) * 1000, 2),
            "peak_vram_mb": peak_vram_mb(),
            "scoring": "M3DocRAG ColPali processor.score_multi_vector (MaxSim)",
        }
        metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
        return metadata

    def retrieve(self, question: str, doc_id: str, pages_root: Path, embeddings_root: Path, top_k: int) -> tuple[list[dict], float]:
        embed_path = embeddings_root / doc_id / "embeddings.pt"
        page_embeddings = torch.load(embed_path, map_location="cpu", weights_only=True)
        page_meta = load_page_metadata(doc_id, pages_root)
        if page_embeddings.shape[0] != page_meta["number_of_pages"]:
            raise ValueError(f"Embedding/page count mismatch for {doc_id}")
        started = time.perf_counter()
        query_embeddings = self.retriever.encode_queries([question], batch_size=1, to_cpu=True)
        # This is the exact ColPali late-interaction scorer used by M3DocRAG.
        scores = self.retriever.processor.score_multi_vector(
            query_embeddings,
            [page_embeddings[i] for i in range(page_embeddings.shape[0])],
        )[0]
        values, indices = torch.topk(scores, k=min(top_k, len(scores)))
        elapsed_ms = (time.perf_counter() - started) * 1000
        results = []
        for rank, (page_idx, score) in enumerate(zip(indices.tolist(), values.tolist()), start=1):
            mapping = page_meta["pages"][page_idx]
            results.append({
                "doc_id": doc_id,
                "page_idx": page_idx,
                "score": float(score),
                "rank": rank,
                "image_path": str((pages_root / doc_id / mapping["image_path"]).resolve()),
            })
        return results, round(elapsed_ms, 2)
