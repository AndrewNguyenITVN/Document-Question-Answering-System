import json
import logging
from pathlib import Path

import faiss
import numpy as np

from app.schemas import ChunkMetadata

logger = logging.getLogger("dqas-ai")


class VectorStore:
    def __init__(self, index_dir: Path, dimension: int):
        self.index_dir = index_dir
        self.dimension = dimension
        self.index_path = index_dir / "chunks.index"
        self.metadata_path = index_dir / "chunks.metadata.json"
        self.index = self._load_index()
        self.metadata = self._load_metadata()

    def add_document(self, embeddings: np.ndarray, metadatas: list[ChunkMetadata]) -> None:
        if len(metadatas) == 0:
            logger.warning("FAISS_ADD skipped empty metadata")
            return
        if embeddings.shape[1] != self.dimension:
            raise ValueError(f"Embedding dimension mismatch: expected {self.dimension}, got {embeddings.shape[1]}")
        self.delete_document(metadatas[0].userId, metadatas[0].documentId, persist=False)
        self.index.add(embeddings)
        self.metadata.extend([m.model_dump() for m in metadatas])
        self.save()
        logger.info("FAISS_ADD documentId=%s userId=%s added=%s total=%s",
                    metadatas[0].documentId, metadatas[0].userId, len(metadatas), self.index.ntotal)

    def search(self, query_embedding: np.ndarray, user_id: str, document_ids: list[int], top_k: int) -> list[tuple[ChunkMetadata, float]]:
        if self.index.ntotal == 0:
            logger.warning("FAISS_SEARCH empty index userId=%s documentIds=%s", user_id, document_ids)
            return []
        requested = min(max(top_k * 10, top_k), self.index.ntotal)
        scores, ids = self.index.search(query_embedding.reshape(1, -1).astype("float32"), requested)
        allowed = set(document_ids or [])
        results: list[tuple[ChunkMetadata, float]] = []
        for score, idx in zip(scores[0], ids[0]):
            if idx < 0 or idx >= len(self.metadata):
                continue
            raw = self.metadata[idx]
            meta = ChunkMetadata.model_validate(raw)
            if meta.userId != user_id and meta.userId != "default":
                continue
            if allowed and meta.documentId not in allowed:
                continue
            results.append((meta, float(score)))
            if len(results) >= top_k:
                break
        logger.info("FAISS_SEARCH userId=%s documentIds=%s requested=%s found=%s totalVectors=%s",
                    user_id, document_ids, top_k, len(results), self.index.ntotal)
        return results

    def delete_document(self, user_id: str, document_id: int, persist: bool = True) -> int:
        keep = []
        keep_vectors = []
        deleted = 0
        for idx, item in enumerate(self.metadata):
            if str(item.get("userId")) == user_id and int(item.get("documentId")) == int(document_id):
                deleted += 1
            else:
                keep.append(item)
                keep_vectors.append(self.index.reconstruct(idx))
        if deleted == 0:
            return 0
        self._rebuild(keep, keep_vectors)
        if persist:
            self.save()
        return deleted

    def delete_documents(self, user_id: str, document_ids: list[int]) -> int:
        deleted = 0
        for document_id in document_ids:
            deleted += self.delete_document(user_id, document_id, persist=False)
        self.save()
        return deleted

    def save(self) -> None:
        faiss.write_index(self.index, str(self.index_path))
        self.metadata_path.write_text(json.dumps(self.metadata, ensure_ascii=False, indent=2), encoding="utf-8")

    def _load_index(self):
        if self.index_path.exists():
            return faiss.read_index(str(self.index_path))
        return faiss.IndexFlatIP(self.dimension)

    def _load_metadata(self) -> list[dict]:
        if self.metadata_path.exists():
            return json.loads(self.metadata_path.read_text(encoding="utf-8"))
        return []

    def _rebuild(self, keep: list[dict], vectors: list[np.ndarray]) -> None:
        # FAISS IndexFlatIP cannot delete arbitrary rows reliably across versions.
        # Rebuild a compact index with surviving rows and their original vectors.
        self.index = faiss.IndexFlatIP(self.dimension)
        if vectors:
            self.index.add(np.asarray(vectors, dtype="float32"))
        self.metadata = keep
