from fastapi import HTTPException

from app.config import get_settings
from services.translator import (
    BaseTranslator,
    BingTranslator,
    GeminiTranslator,
    GoogleTranslator,
    OllamaTranslator,
    OpenAITranslator,
)


def resolve_translation_model(service: str, model: str | None) -> str | None:
    """Resolve UI model sentinels before acquiring GPU resources or building a translator."""
    normalized = (model or "").strip()
    if service.lower() == "ollama" and normalized.lower() in {"", "default"}:
        return get_settings().ollama_translation_model
    return normalized or None


def build_translator(
    service: str,
    lang_in: str,
    lang_out: str,
    model: str | None,
    api_key: str | None,
) -> BaseTranslator:
    service = service.lower()
    model = resolve_translation_model(service, model)
    if service == "google":
        return GoogleTranslator(lang_in=lang_in, lang_out=lang_out, model="default", ignore_cache=False)
    if service == "bing":
        return BingTranslator(lang_in=lang_in, lang_out=lang_out, model="default", ignore_cache=False)
    if service == "chatgpt":
        if not api_key:
            raise HTTPException(status_code=400, detail="OpenAI API key is required for ChatGPT translation.")
        return OpenAITranslator(
            lang_in=lang_in,
            lang_out=lang_out,
            model=model or "gpt-4o-mini",
            api_key=api_key,
            ignore_cache=False,
        )
    if service == "gemini":
        if not api_key:
            raise HTTPException(status_code=400, detail="Gemini API key is required for Gemini translation.")
        return GeminiTranslator(
            lang_in=lang_in,
            lang_out=lang_out,
            model=model or "gemini-1.5-flash",
            envs={"GEMINI_API_KEY": api_key},
            api_key=api_key,
            ignore_cache=False,
        )
    if service == "ollama":
        settings = get_settings()
        translator = OllamaTranslator(
            lang_in=lang_in,
            lang_out=lang_out,
            model=model,
            envs={
                "OLLAMA_HOST": settings.ollama_base_url,
                "OLLAMA_MODEL": settings.ollama_translation_model,
            },
            num_ctx=settings.ollama_translation_num_ctx,
            num_predict=settings.ollama_translation_num_predict,
            keep_alive=settings.ollama_translation_keep_alive,
            temperature=settings.ollama_translation_temperature,
            ignore_cache=False,
        )
        if not translator.check_availability():
            raise HTTPException(status_code=400, detail=f"Ollama model '{translator.model}' is not available.")
        return translator
    raise HTTPException(status_code=400, detail=f"Unsupported translation service: {service}")
