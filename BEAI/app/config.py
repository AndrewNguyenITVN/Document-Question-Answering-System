from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    ai_host: str = "0.0.0.0"
    ai_port: int = 8000
    ai_storage_dir: Path = Path("./storage")
    ai_device: str = "auto"
    embedding_model: str = "BAAI/bge-m3"
    reranker_model: str = "BAAI/bge-reranker-v2-m3"
    qdrant_url: str = "http://localhost:6333"
    qdrant_api_key: str | None = None
    qdrant_collection: str = "dqas_text_chunks"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen3.5:9b"
    ollama_translation_model: str = "translategemma:4b"
    ollama_translation_threads: int = 4
    ollama_translation_num_predict: int = 4096
    ollama_translation_num_ctx: int = 4096
    ollama_translation_keep_alive: str = "10m"
    ollama_translation_temperature: float = 0.0
    # ollama_model: str = "qwen3:4b-instruct-2507-q8_0"
    # ollama_model: str = "qwen3:8b-q4_K_M"
    ollama_native_thinking: bool = False
    ollama_num_predict: int = 4096
    ollama_num_ctx: int = 12288
    ollama_keep_alive: str = "10m"
    ollama_timeout_seconds: int = 600
    # ollama_model: str = "qwen3:8b-q4_K_M"
    default_top_k: int = 5
    retrieval_top_k: int = 15
    rerank_top_k: int = 5
    embedding_batch_size: int = 32
    reranker_batch_size: int = 16
    reranker_max_length: int = 1024
    reranker_enabled: bool = True
    rag_retrieval_device: str = "cpu"
    reranker_skip_score: float = 0.88
    reranker_skip_margin: float = 0.08
    context_chunk_max_chars: int = 1100
    warmup_on_startup: bool = True
    retrieval_score_threshold: float | None = None
    ocr_lang: str = "vi"
    ocr_device: str = "auto"
    ocr_min_text_chars: int = 20

    model_config = SettingsConfigDict(env_file=BASE_DIR / ".env", env_file_encoding="utf-8", extra="ignore")

    @field_validator("qdrant_api_key", "retrieval_score_threshold", mode="before")
    @classmethod
    def empty_string_as_none(cls, value):
        if value == "":
            return None
        return value

    @property
    def index_dir(self) -> Path:
        path = self.ai_storage_dir / "qdrant"
        path.mkdir(parents=True, exist_ok=True)
        return path


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.ai_storage_dir.mkdir(parents=True, exist_ok=True)
    return settings
