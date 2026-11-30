from __future__ import annotations

import gc
import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from threading import Lock
from time import perf_counter
from typing import Any, Callable

import requests
import torch

from app.config import Settings


logger = logging.getLogger("dqas-ai")


class ResourceBusyError(RuntimeError):
    def __init__(self, active: dict[str, Any]):
        task = active.get("task") or "unknown"
        phase = active.get("phase") or "running"
        super().__init__(f"GPU is busy with task '{task}' (phase: {phase}). Try again after it finishes.")
        self.active = active


@dataclass
class GpuTaskLease:
    coordinator: "GpuTaskCoordinator"
    task_id: int
    released: bool = False

    def release(self) -> None:
        if not self.released:
            self.released = True
            self.coordinator.release(self.task_id)

    def __enter__(self) -> "GpuTaskLease":
        return self

    def __exit__(self, exc_type, exc, traceback) -> None:
        self.release()


class GpuTaskCoordinator:
    """Owns the single GPU-heavy task allowed by the demo deployment.

    PyTorch models are parked in system RAM between the phases that need them.
    Ollama models are unloaded when another task family needs the VRAM.
    This coordinator is process-local, so the service must run with one Uvicorn
    worker (the documented/default deployment mode).
    """

    def __init__(self) -> None:
        self._task_lock = Lock()
        self._state_lock = Lock()
        self._sequence = 0
        self._active: dict[str, Any] | None = None
        self._last: dict[str, Any] | None = None
        self._settings: Settings | None = None
        self._embedding = None
        self._reranker = None
        self._release_ocr: Callable[[], None] | None = None

    def configure(
        self,
        settings: Settings,
        embedding=None,
        reranker=None,
        release_ocr: Callable[[], None] | None = None,
    ) -> None:
        self._settings = settings
        self._embedding = embedding
        self._reranker = reranker
        self._release_ocr = release_ocr

    def park_torch_models(self) -> None:
        moved_from_cuda = any(
            str(getattr(service, "device", "cpu")).startswith("cuda")
            for service in (self._embedding, self._reranker)
            if service is not None
        )
        self._move_model(self._embedding, "cpu")
        self._move_model(self._reranker, "cpu")
        if moved_from_cuda:
            self._release_cuda_cache()

    def acquire(
        self,
        task: str,
        *,
        label: str,
        ollama_model: str | None = None,
        needs_embedding: bool = False,
        needs_reranker: bool = False,
        uses_ollama: bool = False,
    ) -> GpuTaskLease:
        if not self._task_lock.acquire(blocking=False):
            raise ResourceBusyError(self.status().get("active") or {})

        with self._state_lock:
            self._sequence += 1
            task_id = self._sequence
            self._active = {
                "id": task_id,
                "task": task,
                "label": label,
                "phase": "switching",
                "ollamaModel": ollama_model,
                "startedAt": datetime.now(timezone.utc).isoformat(),
                "startedPerf": perf_counter(),
            }

        try:
            self._prepare_task(
                task,
                ollama_model=ollama_model,
                needs_embedding=needs_embedding,
                needs_reranker=needs_reranker,
                uses_ollama=uses_ollama,
            )
            self.set_phase("running")
            logger.info("GPU_TASK_ACQUIRED id=%s task=%s label=%s model=%s", task_id, task, label, ollama_model)
            return GpuTaskLease(self, task_id)
        except Exception:
            with self._state_lock:
                self._active = None
            self._task_lock.release()
            raise

    def release(self, task_id: int) -> None:
        with self._state_lock:
            if not self._active or self._active.get("id") != task_id:
                return
            active = dict(self._active)
            elapsed_ms = int((perf_counter() - float(active.pop("startedPerf"))) * 1000)
            active["elapsedMs"] = elapsed_ms
            active["finishedAt"] = datetime.now(timezone.utc).isoformat()
            active["phase"] = "finished"
            self._last = active
            self._active = None
        self._task_lock.release()
        logger.info("GPU_TASK_RELEASED id=%s task=%s elapsedMs=%s", task_id, active.get("task"), elapsed_ms)

    def set_phase(self, phase: str) -> None:
        with self._state_lock:
            if self._active:
                self._active["phase"] = phase

    def prepare_ollama_phase(self, model: str) -> None:
        """Switch an active RAG task from retrieval models to LLM generation."""
        self.set_phase("switching_to_ollama")
        self._close_ocr_worker()
        self.park_torch_models()
        self._unload_ollama_except(model)
        self.set_phase("ollama_generation")

    def status(self) -> dict[str, Any]:
        with self._state_lock:
            active = self._public_state(self._active)
            last = dict(self._last) if self._last else None
        return {
            "exclusive": True,
            "busy": active is not None,
            "active": active,
            "last": last,
            "torch": {
                "embeddingDevice": getattr(self._embedding, "device", None),
                "rerankerDevice": getattr(self._reranker, "device", None),
            },
        }

    def _prepare_task(
        self,
        task: str,
        *,
        ollama_model: str | None,
        needs_embedding: bool,
        needs_reranker: bool,
        uses_ollama: bool,
    ) -> None:
        if task != "rag":
            release_visual = getattr(self, "visual_release", None)
            if release_visual:
                release_visual()
        if task == "translation":
            self._close_ocr_worker()
            if uses_ollama:
                self.park_torch_models()
                self._unload_ollama_except(ollama_model)
            return

        if task in {"rag", "indexing", "evaluation"}:
            # Benchmarks use the same retrieval placement policy as normal RAG.
            # This keeps BGE-M3/BGE-reranker on CPU while Ollama owns the single
            # consumer GPU, matching the documented low-VRAM deployment.
            if task in {"rag", "evaluation"} and getattr(self._settings, "rag_retrieval_device", "cpu") == "cpu":
                self.park_torch_models()
                if task == "evaluation":
                    self._unload_ollama_except(ollama_model if uses_ollama else None)
                return
            self._unload_ollama_except(None)
            if needs_embedding:
                self._move_model(self._embedding, "preferred")
            else:
                self._move_model(self._embedding, "cpu")
            if needs_reranker:
                self._move_model(self._reranker, "preferred")
            else:
                self._move_model(self._reranker, "cpu")
            self._release_cuda_cache()

    def _move_model(self, service, target: str) -> None:
        if service is None:
            return
        move_to = getattr(service, "move_to", None)
        if move_to is None:
            return
        destination = getattr(service, "preferred_device", "cpu") if target == "preferred" else target
        move_to(destination)

    def _close_ocr_worker(self) -> None:
        if self._release_ocr is None:
            return
        try:
            self._release_ocr()
        except Exception as exc:
            logger.warning("Failed to release OCR GPU worker: %s", exc)

    def _unload_ollama_except(self, keep_model: str | None) -> None:
        settings = self._settings
        if settings is None:
            return
        base_url = settings.ollama_base_url.rstrip("/")
        try:
            response = requests.get(f"{base_url}/api/ps", timeout=10)
            response.raise_for_status()
            models = response.json().get("models", [])
            for item in models:
                name = str(item.get("name") or item.get("model") or "")
                if not name or self._same_model(name, keep_model):
                    continue
                unload = requests.post(
                    f"{base_url}/api/generate",
                    json={"model": name, "prompt": "", "stream": False, "keep_alive": 0},
                    timeout=min(settings.ollama_timeout_seconds, 30),
                )
                unload.raise_for_status()
                logger.info("GPU_TASK_OLLAMA_UNLOAD model=%s keep=%s", name, keep_model)
        except requests.RequestException as exc:
            logger.warning("Unable to inspect/unload Ollama models during GPU switch: %s", exc)

    @staticmethod
    def _same_model(loaded: str, requested: str | None) -> bool:
        if not requested:
            return False
        return loaded == requested or loaded.split(":", 1)[0] == requested.split(":", 1)[0]

    @staticmethod
    def _release_cuda_cache() -> None:
        if torch.cuda.is_available():
            # ipc_collect() synchronizes with the CUDA driver and costs roughly
            # two seconds on this Windows host.  Once this process owns no CUDA
            # allocations there is nothing to collect, so keep the normal Fast
            # chat path free of that per-request synchronization.
            allocated = torch.cuda.memory_allocated()
            reserved = torch.cuda.memory_reserved()
            cleanup_threshold = 256 * 1024**2
            if allocated >= cleanup_threshold or reserved >= cleanup_threshold:
                gc.collect()
                torch.cuda.empty_cache()
                try:
                    torch.cuda.ipc_collect()
                except RuntimeError:
                    pass
            logger.info(
                "GPU_CACHE_RELEASED allocatedMiB=%.1f reservedMiB=%.1f",
                torch.cuda.memory_allocated() / 1024**2,
                torch.cuda.memory_reserved() / 1024**2,
            )

    @staticmethod
    def _public_state(state: dict[str, Any] | None) -> dict[str, Any] | None:
        if state is None:
            return None
        result = {key: value for key, value in state.items() if key != "startedPerf"}
        started = state.get("startedPerf")
        if started is not None:
            result["elapsedMs"] = int((perf_counter() - float(started)) * 1000)
        return result


gpu_task_coordinator = GpuTaskCoordinator()
