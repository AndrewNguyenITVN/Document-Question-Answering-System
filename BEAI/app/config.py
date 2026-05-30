from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    ai_host: str = "0.0.0.0"
    ai_port: int = 8000
    ai_storage_dir: Path = Path("./storage")
    embedding_model: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen3.5:9b"
    # ollama_model: str = "qwen3:8b"
    default_top_k: int = 5
    ocr_lang: str = "vi"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    @property
    def index_dir(self) -> Path:
        path = self.ai_storage_dir / "faiss"
        path.mkdir(parents=True, exist_ok=True)
        return path


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.ai_storage_dir.mkdir(parents=True, exist_ok=True)
    settings.index_dir.mkdir(parents=True, exist_ok=True)
    return settings
