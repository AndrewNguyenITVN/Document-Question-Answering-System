import base64
import logging
import os
import uuid
import requests
from enum import Enum
from pathlib import Path
from typing import Any

from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse

from app.config import get_settings
from assets.assets import get_doclayout_onnx_model_path
from services.translator import (
    BaseTranslator,
    BingTranslator,
    GeminiTranslator,
    GoogleTranslator,
    OllamaTranslator,
    OpenAITranslator,
)
from utils.doclayout import OnnxModel
from utils.high_level import translate_stream

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/ai/pdf", tags=["pdf-translation"])

TRANSLATION_SERVICES: dict[str, dict[str, Any]] = {
    "google": {
        "name": "Google Translate",
        "models": ["default"],
        "requires_api_key": False,
        "description": "Free web translation service.",
    },
    "bing": {
        "name": "Bing Translator",
        "models": ["default"],
        "requires_api_key": False,
        "description": "Free web translation service.",
    },
    "chatgpt": {
        "name": "OpenAI ChatGPT",
        "models": ["gpt-4o-mini", "gpt-4o", "gpt-4-turbo", "gpt-3.5-turbo"],
        "requires_api_key": True,
        "description": "OpenAI translation with stronger quality on long technical text.",
    },
    "gemini": {
        "name": "Google Gemini",
        "models": ["gemini-1.5-flash", "gemini-1.5-pro", "gemini-pro"],
        "requires_api_key": True,
        "description": "Gemini translation service.",
    },
    "ollama": {
        "name": "Ollama",
        # "models": ["llama3.1:8b", "llama3.1:70b", "llama3.2:3b", "mistral:7b", "qwen2:7b", "codellama:7b"],
        "models": ["qwen3.5:9b"],
        "requires_api_key": False,
        "description": "Local Ollama model.",
    },
}


class OutputFormat(str, Enum):
    MONO = "mono"
    DUAL = "dual"
    BOTH = "both"


_layout_model: OnnxModel | None = None
_output_dir = Path(os.environ.get("PDF_TRANSLATION_OUTPUT_DIR", "./storage/translations"))


def get_layout_model() -> OnnxModel:
    global _layout_model
    if _layout_model is None:
        model_path = get_doclayout_onnx_model_path()
        _layout_model = OnnxModel(model_path)
        logger.info("PDF_LAYOUT_MODEL_LOADED path=%s", model_path)
    return _layout_model


def build_translator(
    service: str,
    lang_in: str,
    lang_out: str,
    model: str | None,
    api_key: str | None,
) -> BaseTranslator:
    service = service.lower()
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
            model=model or settings.ollama_model,
            envs={
                "OLLAMA_HOST": settings.ollama_base_url,
                "OLLAMA_MODEL": settings.ollama_model,
            },
            ignore_cache=False,
        )
        if not translator.check_availability():
            raise HTTPException(status_code=400, detail=f"Ollama model '{translator.model}' is not available.")
        return translator
    raise HTTPException(status_code=400, detail=f"Unsupported translation service: {service}")


def get_ollama_models() -> list[str]:
    settings = get_settings()
    try:
        response = requests.get(f"{settings.ollama_base_url.rstrip('/')}/api/tags", timeout=10)
        response.raise_for_status()
        models = response.json().get("models", [])
        names = [item.get("name") or item.get("model") for item in models]
        names = [name for name in names if name]
        if names:
            return names
    except Exception as exc:
        logger.warning("Failed to load Ollama models: %s", exc)
    return [settings.ollama_model]


@router.get("/translation-services")
async def translation_services():
    services = {key: dict(value) for key, value in TRANSLATION_SERVICES.items()}
    services["ollama"]["models"] = get_ollama_models()
    return {"services": services, "default_service": "google"}


@router.get("/translation-services/{service}/models")
async def translation_service_models(service: str):
    service_info = TRANSLATION_SERVICES.get(service.lower())
    if not service_info:
        raise HTTPException(status_code=404, detail=f"Translation service '{service}' was not found.")
    if service.lower() == "ollama":
        models = get_ollama_models()
        default_model = get_settings().ollama_model if get_settings().ollama_model in models else models[0]
    else:
        models = service_info["models"]
        default_model = models[0] if models else None
    return {"service": service, "models": models, "default": default_model}


@router.get("/download/{filename}")
async def download_translation(filename: str):
    if Path(filename).name != filename:
        raise HTTPException(status_code=400, detail="Invalid file name.")
    path = _output_dir / filename
    if not path.exists():
        raise HTTPException(status_code=404, detail="Translated file was not found.")
    return FileResponse(path, media_type="application/pdf", filename=filename)


@router.post("/translate")
async def translate_pdf(
    request: Request,
    file: UploadFile = File(...),
    lang_in: str = Form("en"),
    lang_out: str = Form("vi"),
    service: str = Form("google"),
    model: str | None = Form(None),
    api_key: str | None = Form(None),
    thread: int = Form(4),
    output_format: OutputFormat = Form(OutputFormat.BOTH),
    skip_subset_fonts: bool = Form(False),
    return_type: str = Form("base64"),
):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")
    contents = await file.read()
    if not contents:
        raise HTTPException(status_code=400, detail="Empty file provided.")
    if return_type not in {"base64", "url"}:
        raise HTTPException(status_code=400, detail="return_type must be 'base64' or 'url'.")

    started_name = file.filename
    logger.info(
        "PDF_TRANSLATE_START filename=%s service=%s model=%s lang=%s->%s output=%s",
        started_name,
        service,
        model,
        lang_in,
        lang_out,
        output_format,
    )

    try:
        translator = build_translator(service, lang_in, lang_out, model, api_key)
        effective_thread = 1 if service.lower() == "ollama" else thread
        doc_mono_bytes, doc_dual_bytes = translate_stream(
            stream=contents,
            translator=translator,
            thread=effective_thread,
            model=get_layout_model(),
            skip_subset_fonts=skip_subset_fonts,
        )
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("PDF_TRANSLATE_FAILED filename=%s", started_name)
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    session_id = str(uuid.uuid4())
    base_filename = Path(started_name).stem or "translated"
    base_url = str(request.base_url).rstrip("/")

    result: dict[str, str] = {}
    outputs = {
        OutputFormat.MONO: {"mono": doc_mono_bytes},
        OutputFormat.DUAL: {"dual": doc_dual_bytes},
        OutputFormat.BOTH: {"mono": doc_mono_bytes, "dual": doc_dual_bytes},
    }[output_format]

    if return_type == "url":
        _output_dir.mkdir(parents=True, exist_ok=True)

    for kind, data in outputs.items():
        filename = f"{base_filename}-{session_id}-{kind}.pdf"
        if return_type == "url":
            path = _output_dir / filename
            path.write_bytes(data)
            result[kind] = f"{base_url}/ai/pdf/download/{filename}"
        else:
            result[kind] = base64.b64encode(data).decode("utf-8")

    logger.info("PDF_TRANSLATE_DONE filename=%s outputs=%s", started_name, list(result))
    return JSONResponse(content=result)
