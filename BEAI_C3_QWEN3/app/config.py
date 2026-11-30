from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    rag_engine: str = "colpali_c3_qwen3"
    visual_python: str = str(BASE_DIR / ".venv_reader" / "Scripts" / "python.exe")
    visual_retriever_python: str = str(BASE_DIR / ".venv_retriever" / "Scripts" / "python.exe")
    visual_timeout_seconds: int = 600
    visual_storage_dir: Path | None = None
    # Chatbot mode keeps normal uploads and Fast questions on the proven text
    # pipeline.  ColPali page embeddings are built lazily for an explicit Deep
    # question so ordinary users do not pay the visual benchmark cost.
    visual_index_on_upload: bool = False
    visual_fast_mode_text_rag: bool = True
    visual_max_new_tokens: int = 1024
    visual_history_messages: int = 12
    visual_reader_model_path: Path | None = None
    visual_retriever_backbone_path: Path | None = None
    visual_retriever_adapter_path: Path | None = None
    ai_host: str = "0.0.0.0"
    ai_port: int = 8000
    ai_storage_dir: Path = Path("./storage")
    ai_device: str = "auto"
    hf_local_files_only: bool = False
    embedding_model: str = "BAAI/bge-m3"
    reranker_model: str = "BAAI/bge-reranker-v2-m3"
    qdrant_url: str = "http://localhost:6333"
    qdrant_api_key: str | None = None
    qdrant_collection: str = "dqas_text_chunks"
    # The generator is independently selectable. Retrieval, reranking and
    # citations remain local regardless of this value.
    llm_provider: str = "ollama"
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
    # Benchmark streams have a stricter per-call deadline so one pathological
    # prompt cannot block an otherwise reproducible full-dataset evaluation.
    ollama_benchmark_timeout_seconds: int = 90
    ollama_benchmark_short_max_output_tokens: int = 64
    ollama_benchmark_max_output_tokens: int = 192
    ollama_benchmark_list_max_output_tokens: int = 384
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-3.6-flash"
    gemini_base_url: str = "https://generativelanguage.googleapis.com/v1beta"
    gemini_timeout_seconds: int = 120
    gemini_benchmark_timeout_seconds: int = 90
    gemini_max_output_tokens: int = 1024
    gemini_benchmark_max_output_tokens: int = 128
    gemini_max_retries: int = 3
    # Gemini 3.6 Flash Free Tier currently permits five generate requests/minute.
    # Paid projects can set this to 0 (or a smaller value) in .env.
    gemini_min_request_interval_seconds: float = 15.0
    # ollama_model: str = "qwen3:8b-q4_K_M"
    default_top_k: int = 5
    retrieval_top_k: int = 15
    rerank_top_k: int = 5
    embedding_batch_size: int = 32
    reranker_batch_size: int = 16
    reranker_max_length: int = 1024
    reranker_enabled: bool = True
    hybrid_retrieval_enabled: bool = True
    adaptive_query_routing_enabled: bool = True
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

    @field_validator("qdrant_api_key", "gemini_api_key", "retrieval_score_threshold", mode="before")
    @classmethod
    def empty_string_as_none(cls, value):
        if value == "":
            return None
        return value

    @field_validator("llm_provider", mode="before")
    @classmethod
    def validate_llm_provider(cls, value):
        provider = str(value or "ollama").strip().lower()
        if provider not in {"ollama", "gemini"}:
            raise ValueError("LLM_PROVIDER must be either 'ollama' or 'gemini'")
        return provider

    @property
    def llm_model(self) -> str:
        return self.gemini_model if self.llm_provider == "gemini" else self.ollama_model

    @property
    def llm_uses_ollama(self) -> bool:
        return self.llm_provider == "ollama"

    @property
    def llm_benchmark_thinking_mode(self) -> str:
        if self.llm_provider != "gemini":
            return "off"
        if self.gemini_model.startswith("gemini-2.5"):
            return "off"
        if self.gemini_model.startswith("gemini-3.7"):
            return "low"
        return "minimal"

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


def configured_llm_provider(settings) -> str:
    return str(getattr(settings, "llm_provider", "ollama") or "ollama").lower()


def configured_llm_model(settings) -> str:
    value = getattr(settings, "llm_model", None)
    if value:
        return str(value)
    if configured_llm_provider(settings) == "gemini":
        return str(getattr(settings, "gemini_model", "gemini-3.6-flash"))
    return str(getattr(settings, "ollama_model", ""))


def configured_llm_uses_ollama(settings) -> bool:
    value = getattr(settings, "llm_uses_ollama", None)
    if value is not None:
        return bool(value)
    return configured_llm_provider(settings) == "ollama"


def configured_llm_benchmark_thinking_mode(settings) -> str:
    value = getattr(settings, "llm_benchmark_thinking_mode", None)
    if value:
        return str(value)
    provider = configured_llm_provider(settings)
    model = configured_llm_model(settings)
    if provider != "gemini" or model.startswith("gemini-2.5"):
        return "off"
    return "low" if model.startswith("gemini-3.7") else "minimal"
