import base64
import logging
import os
import uuid
from pathlib import Path

from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from starlette.concurrency import run_in_threadpool

from app.config import get_settings
from app.markdown_processor import translate_markdown
from app.task_coordinator import ResourceBusyError, gpu_task_coordinator
from app.translation_factory import build_translator, resolve_translation_model


logger = logging.getLogger(__name__)
router = APIRouter(prefix="/ai/markdown", tags=["markdown-translation"])

_MAX_MARKDOWN_BYTES = 5 * 1024 * 1024
_output_dir = Path(
    os.environ.get(
        "MARKDOWN_TRANSLATION_OUTPUT_DIR",
        os.environ.get("PDF_TRANSLATION_OUTPUT_DIR", "./storage/translations"),
    )
)


@router.get("/download/{filename}")
async def download_translation(filename: str):
    if Path(filename).name != filename or not filename.lower().endswith(".md"):
        raise HTTPException(status_code=400, detail="Invalid file name.")
    path = _output_dir / filename
    if not path.exists():
        raise HTTPException(status_code=404, detail="Translated file was not found.")
    return FileResponse(path, media_type="text/markdown; charset=utf-8", filename=filename)


@router.post("/translate")
async def translate_markdown_file(
    request: Request,
    file: UploadFile = File(...),
    lang_in: str = Form("en"),
    lang_out: str = Form("vi"),
    service: str = Form("google"),
    model: str | None = Form(None),
    api_key: str | None = Form(None),
    thread: int = Form(4),
    return_type: str = Form("base64"),
):
    if not file.filename or not file.filename.lower().endswith(".md"):
        raise HTTPException(status_code=400, detail="Only Markdown (.md) files are supported.")
    contents = await file.read()
    if not contents:
        raise HTTPException(status_code=400, detail="Empty file provided.")
    if len(contents) > _MAX_MARKDOWN_BYTES:
        raise HTTPException(status_code=413, detail="Markdown files must not exceed 5 MB.")
    if b"\x00" in contents:
        raise HTTPException(status_code=400, detail="The uploaded Markdown file appears to be binary.")
    if return_type not in {"base64", "url"}:
        raise HTTPException(status_code=400, detail="return_type must be 'base64' or 'url'.")
    if not 1 <= thread <= 8:
        raise HTTPException(status_code=400, detail="thread must be between 1 and 8.")

    try:
        source = contents.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise HTTPException(status_code=400, detail="Markdown files must use UTF-8 encoding.") from exc

    target_model = resolve_translation_model(service, model)
    logger.info(
        "MARKDOWN_TRANSLATE_START filename=%s service=%s model=%s lang=%s->%s",
        file.filename,
        service,
        target_model,
        lang_in,
        lang_out,
    )

    try:
        settings = get_settings()
        def run_translation():
            with gpu_task_coordinator.acquire(
                "translation",
                label=f"Markdown {file.filename}",
                ollama_model=target_model,
                uses_ollama=service.lower() == "ollama",
            ):
                translator = build_translator(service, lang_in, lang_out, target_model, api_key)
                effective_thread = (
                    min(thread, settings.ollama_translation_threads)
                    if service.lower() == "ollama"
                    else thread
                )
                max_fragment_chars = 900 if service.lower() == "bing" else 4500
                return translate_markdown(
                    source,
                    translator.translate,
                    effective_thread,
                    max_fragment_chars=max_fragment_chars,
                )

        translated, stats = await run_in_threadpool(run_translation)
    except ResourceBusyError as exc:
        raise HTTPException(
            status_code=409,
            detail={"code": "GPU_TASK_BUSY", "message": str(exc), "active": exc.active},
        ) from exc
    except HTTPException as exc:
        logger.warning(
            "MARKDOWN_TRANSLATE_REJECTED filename=%s status=%s detail=%s",
            file.filename,
            exc.status_code,
            exc.detail,
        )
        raise
    except Exception as exc:
        logger.exception("MARKDOWN_TRANSLATE_FAILED filename=%s", file.filename)
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    data = translated.encode("utf-8")
    session_id = str(uuid.uuid4())
    base_filename = Path(file.filename).stem or "translated"
    output_filename = f"{base_filename}-{session_id}-translated.md"

    if return_type == "url":
        _output_dir.mkdir(parents=True, exist_ok=True)
        path = _output_dir / output_filename
        path.write_bytes(data)
        base_url = str(request.base_url).rstrip("/")
        result = {"translated": f"{base_url}/ai/markdown/download/{output_filename}"}
    else:
        result = {"translated": base64.b64encode(data).decode("ascii")}

    logger.info(
        "MARKDOWN_TRANSLATE_DONE filename=%s sections=%s tables=%s fragments=%s",
        file.filename,
        stats.sections,
        stats.tables,
        stats.translated_fragments,
    )
    return JSONResponse(content=result)
