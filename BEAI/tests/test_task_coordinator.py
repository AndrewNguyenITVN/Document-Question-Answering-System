import unittest
from types import SimpleNamespace
from unittest.mock import patch

from app.task_coordinator import GpuTaskCoordinator, ResourceBusyError


class FakeModelService:
    def __init__(self):
        self.preferred_device = "cuda"
        self.device = "cuda"
        self.moves: list[str] = []

    def move_to(self, device: str) -> None:
        self.device = device
        self.moves.append(device)


class TaskCoordinatorTest(unittest.TestCase):
    def setUp(self):
        self.embedding = FakeModelService()
        self.reranker = FakeModelService()
        self.coordinator = GpuTaskCoordinator()
        settings = SimpleNamespace(
            ollama_base_url="http://localhost:11434",
            ollama_timeout_seconds=30,
            rag_retrieval_device="gpu",
        )
        self.coordinator.configure(settings, self.embedding, self.reranker)

    @patch.object(GpuTaskCoordinator, "_release_cuda_cache")
    @patch.object(GpuTaskCoordinator, "_unload_ollama_except")
    def test_translation_parks_torch_and_rejects_rag(self, unload, _cache):
        lease = self.coordinator.acquire(
            "translation",
            label="paper.pdf",
            ollama_model="translategemma:4b",
            uses_ollama=True,
        )

        self.assertEqual(self.embedding.device, "cpu")
        self.assertEqual(self.reranker.device, "cpu")
        unload.assert_called_once_with("translategemma:4b")
        with self.assertRaises(ResourceBusyError):
            self.coordinator.acquire("rag", label="question")

        lease.release()
        self.assertFalse(self.coordinator.status()["busy"])

    @patch.object(GpuTaskCoordinator, "_release_cuda_cache")
    @patch.object(GpuTaskCoordinator, "_unload_ollama_except")
    def test_rag_switches_retrieval_models_then_parks_for_llm(self, unload, _cache):
        self.embedding.device = "cpu"
        self.reranker.device = "cpu"
        with self.coordinator.acquire(
            "rag",
            label="question",
            ollama_model="qwen3.5:9b",
            needs_embedding=True,
            needs_reranker=True,
            uses_ollama=True,
        ):
            self.assertEqual(self.embedding.device, "cuda")
            self.assertEqual(self.reranker.device, "cuda")
            self.coordinator.prepare_ollama_phase("qwen3.5:9b")
            self.assertEqual(self.embedding.device, "cpu")
            self.assertEqual(self.reranker.device, "cpu")
            self.assertEqual(self.coordinator.status()["active"]["phase"], "ollama_generation")

        self.assertEqual(unload.call_args_list[-1].args, ("qwen3.5:9b",))

    @patch.object(GpuTaskCoordinator, "_release_cuda_cache")
    @patch.object(GpuTaskCoordinator, "_unload_ollama_except")
    def test_evaluation_honors_cpu_retrieval_profile(self, unload, _cache):
        self.coordinator._settings.rag_retrieval_device = "cpu"
        with self.coordinator.acquire(
            "evaluation",
            label="benchmark",
            ollama_model="qwen3.5:9b",
            needs_embedding=True,
            needs_reranker=True,
            uses_ollama=True,
        ):
            self.assertEqual(self.embedding.device, "cpu")
            self.assertEqual(self.reranker.device, "cpu")
        unload.assert_called_once_with("qwen3.5:9b")


if __name__ == "__main__":
    unittest.main()
