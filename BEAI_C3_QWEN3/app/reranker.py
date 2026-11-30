from functools import lru_cache
import logging
from threading import RLock

import numpy as np
from sentence_transformers import CrossEncoder
import torch

from app.config import Settings, get_settings
from app.embedding import resolve_torch_device
from app.schemas import ChunkMetadata

logger = logging.getLogger("dqas-ai")


class RerankerService:
    def __init__(self, settings: Settings):
        self.model_name = settings.reranker_model
        self.batch_size = settings.reranker_batch_size
        self.max_length = settings.reranker_max_length
        self.preferred_device = resolve_torch_device(settings.ai_device)
        self.device = self.preferred_device
        self._device_lock = RLock()
        logger.info("Loading reranker model=%s device=%s", self.model_name, self.device)

        if self.device == "cuda":
            try:
                self.model = CrossEncoder(
                    self.model_name,
                    device=self.device,
                    max_length=self.max_length,
                    local_files_only=settings.hf_local_files_only,
                    model_kwargs={"torch_dtype": torch.float16},
                )
            except TypeError:
                self.model = CrossEncoder(
                    self.model_name,
                    device=self.device,
                    max_length=self.max_length,
                    local_files_only=settings.hf_local_files_only,
                )
                self.model.model.half()
        else:
            self.model = CrossEncoder(
                self.model_name,
                device=self.device,
                max_length=self.max_length,
                local_files_only=settings.hf_local_files_only,
            )

    def rerank(
        self,
        question: str,
        candidates: list[tuple[ChunkMetadata, float]],
        top_k: int,
    ) -> list[tuple[ChunkMetadata, float, float]]:
        if not candidates:
            return []

        pairs = [(question, candidate[0].content or candidate[0].excerpt) for candidate in candidates]
        with self._device_lock:
            scores = self.model.predict(
                pairs,
                batch_size=self.batch_size,
                convert_to_numpy=True,
                show_progress_bar=False,
            )
        rerank_scores = np.asarray(scores, dtype="float32").reshape(-1)
        ranked = [
            (metadata, dense_score, float(rerank_scores[index]))
            for index, (metadata, dense_score) in enumerate(candidates)
        ]
        ranked.sort(key=lambda item: item[2], reverse=True)
        return ranked[:top_k]

    def warmup(self) -> None:
        with self._device_lock:
            self.model.predict(
                [("warmup question", "warmup document chunk")],
                batch_size=1,
                convert_to_numpy=True,
                show_progress_bar=False,
            )

    def move_to(self, device: str) -> None:
        target = resolve_torch_device(device)
        with self._device_lock:
            if target == self.device:
                return
            started_device = self.device
            self.model.model.to(target)
            self.device = target
            logger.info("Reranker model moved device=%s->%s", started_device, target)


class DisabledRerankerService:
    """Lightweight placeholder when reranking is disabled by configuration."""

    def __init__(self, settings: Settings):
        self.model_name = settings.reranker_model
        self.batch_size = settings.reranker_batch_size
        self.max_length = settings.reranker_max_length
        self.preferred_device = "cpu"
        self.device = "disabled"
        logger.info("Reranker disabled; model weights will not be loaded")

    def rerank(self, question, candidates, top_k):
        del question
        return [(metadata, dense_score, dense_score) for metadata, dense_score in candidates[:top_k]]

    def warmup(self) -> None:
        return None

    def move_to(self, device: str) -> None:
        del device


@lru_cache
def get_reranker_service() -> RerankerService | DisabledRerankerService:
    settings = get_settings()
    if not settings.reranker_enabled:
        return DisabledRerankerService(settings)
    return RerankerService(settings)
