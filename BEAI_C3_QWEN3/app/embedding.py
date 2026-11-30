from functools import lru_cache
import logging
from threading import RLock

import numpy as np
from sentence_transformers import SentenceTransformer
import torch

from app.config import Settings, get_settings

logger = logging.getLogger("dqas-ai")


def resolve_torch_device(requested_device: str) -> str:
    normalized = (requested_device or "auto").strip().lower()
    if normalized == "auto":
        return "cuda" if torch.cuda.is_available() else "cpu"
    if normalized.startswith("cuda") and not torch.cuda.is_available():
        logger.warning("Requested torch device=%s but CUDA is not available; falling back to cpu", requested_device)
        return "cpu"
    return normalized


class EmbeddingService:
    def __init__(self, settings: Settings):
        self.model_name = settings.embedding_model
        self.batch_size = settings.embedding_batch_size
        self.preferred_device = resolve_torch_device(settings.ai_device)
        self.device = self.preferred_device
        self._device_lock = RLock()
        logger.info("Loading embedding model=%s device=%s", self.model_name, self.device)
        self.model = SentenceTransformer(
            self.model_name,
            device=self.device,
            local_files_only=settings.hf_local_files_only,
        )
        if hasattr(self.model, "get_embedding_dimension"):
            self.dimension = self.model.get_embedding_dimension()
        else:
            self.dimension = self.model.get_sentence_embedding_dimension()

    def encode(self, texts: list[str]) -> np.ndarray:
        if not texts:
            return np.empty((0, self.dimension), dtype="float32")
        with self._device_lock:
            vectors = self.model.encode(
                texts,
                batch_size=self.batch_size,
                normalize_embeddings=True,
                convert_to_numpy=True,
                show_progress_bar=False,
            )
        return vectors.astype("float32")

    def move_to(self, device: str) -> None:
        target = resolve_torch_device(device)
        with self._device_lock:
            if target == self.device:
                return
            started_device = self.device
            self.model.to(target)
            self.device = target
            logger.info("Embedding model moved device=%s->%s", started_device, target)


@lru_cache
def get_embedding_service() -> EmbeddingService:
    return EmbeddingService(get_settings())
