from functools import lru_cache
import logging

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
        self.device = resolve_torch_device(settings.ai_device)
        logger.info("Loading embedding model=%s device=%s", self.model_name, self.device)
        self.model = SentenceTransformer(self.model_name, device=self.device)
        if hasattr(self.model, "get_embedding_dimension"):
            self.dimension = self.model.get_embedding_dimension()
        else:
            self.dimension = self.model.get_sentence_embedding_dimension()

    def encode(self, texts: list[str]) -> np.ndarray:
        if not texts:
            return np.empty((0, self.dimension), dtype="float32")
        vectors = self.model.encode(
            texts,
            batch_size=self.batch_size,
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        )
        return vectors.astype("float32")


@lru_cache
def get_embedding_service() -> EmbeddingService:
    return EmbeddingService(get_settings())
