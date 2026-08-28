from __future__ import annotations

import os
import sys
import time
from datetime import datetime, timezone

from .config import ENV_PATH, EXTRACTION_PROMPT, F12_ROOT, ORACLE_EXTRACTED, ORACLE_RAW, OUTPUTS, config
from .frozen import git, verify_frozen
from .io_utils import canonical_sha, read_json, read_jsonl, sha256_file, write_jsonl

F12_SOURCE = F12_ROOT / "src"
if str(F12_SOURCE) not in sys.path:
    sys.path.insert(0, str(F12_SOURCE))


def _parse(text: str) -> tuple[str, str]:
    from f12.evaluator import parse_extraction
    return parse_extraction(text)


def _identity(row: dict, cfg: dict) -> str:
    return canonical_sha({
        "question": row["question"], "raw_prediction": row["raw_prediction"], "requested_model": cfg["requested_model"],
        "prompt_sha256": cfg["prompt_sha256"],
        "request_config": {key: cfg[key] for key in ("temperature", "max_tokens", "top_p", "frequency_penalty", "presence_penalty")},
    })


def _client():
    from dotenv import load_dotenv
    from openai import OpenAI
    load_dotenv(ENV_PATH, override=False)
    if not os.getenv("OPENAI_API_KEY"):
        raise RuntimeError("OPENAI_API_KEY missing")
    return OpenAI(max_retries=0, timeout=60.0)


def _verify_lock() -> dict:
    path = OUTPUTS / "F13_ORACLE_RAW_LOCK.json"
    if not path.is_file():
        raise RuntimeError("Oracle raw lock missing")
    relative = str(path.relative_to(OUTPUTS.parent.parent)).replace("\\", "/")
    if not git("log", "--format=%H", "--", relative):
        raise RuntimeError("Oracle raw lock has not been committed")
    lock = read_json(path)
    if sha256_file(ORACLE_RAW) != lock["oracle_raw_sha256"]:
        raise RuntimeError("Oracle raw changed after lock")
    return lock


def extract() -> dict:
    verify_frozen()
    lock = _verify_lock()
    cfg = config()["evaluator"]
    prompt = EXTRACTION_PROMPT.read_text(encoding="utf-8")
    if sha256_file(EXTRACTION_PROMPT) != cfg["prompt_sha256"]:
        raise RuntimeError("Evaluator prompt drift")
    raw_rows = read_jsonl(ORACLE_RAW)
    existing = read_jsonl(ORACLE_EXTRACTED)
    raw_by_id = {row["sample_id"]: row for row in raw_rows}
    existing_by_id = {}
    for old in existing:
        source = raw_by_id.get(old["sample_id"])
        if source is None or old["sample_id"] in existing_by_id or old["evaluation_input_identity"] != _identity(source, cfg):
            raise RuntimeError("Oracle extraction checkpoint mismatch")
        existing_by_id[old["sample_id"]] = old
    client = None
    completed = [row for row in existing if row.get("status") in ("completed", "runtime_failure")]
    for index, source in enumerate(raw_rows):
        checkpoint = existing_by_id.get(source["sample_id"])
        if checkpoint and checkpoint.get("status") in ("completed", "runtime_failure"):
            continue
        identity = _identity(source, cfg)
        if source["status"] == "ORACLE_RUNTIME_FAILURE":
            row = {**source, "evaluation_input_identity": identity, "evaluation_reused": False, "api_extracted_answer": "Fail to answer", "api_extracted_format": "String", "api_extraction_requested_model": cfg["requested_model"], "api_extraction_model": None, "api_extraction_request_id": None, "api_extraction_usage": None, "api_extraction_attempts": 0, "api_extraction_error": "Skipped because Oracle Reader64 runtime failed", "status": "runtime_failure"}
        else:
            if client is None:
                client = _client()
            fields, last_error, started = None, None, time.perf_counter()
            for attempt in range(1, cfg["maximum_attempts"] + 1):
                try:
                    completion = client.chat.completions.create(
                        model=cfg["requested_model"],
                        messages=[{"role": "user", "content": prompt}, {"role": "assistant", "content": f"\n\nQuestion:{source['question']}\nAnalysis:{source['raw_prediction']}\n"}],
                        temperature=cfg["temperature"], max_tokens=cfg["max_tokens"], top_p=cfg["top_p"],
                        frequency_penalty=cfg["frequency_penalty"], presence_penalty=cfg["presence_penalty"],
                    )
                    raw_text = (completion.choices[0].message.content or "").strip()
                    answer, answer_format = _parse(raw_text)
                    if not answer:
                        raise RuntimeError("Empty extracted answer")
                    fields = {
                        "api_extracted_answer": answer, "api_extracted_format": answer_format, "api_extraction_raw": raw_text,
                        "api_extraction_requested_model": cfg["requested_model"], "api_extraction_model": completion.model or cfg["requested_model"],
                        "api_extraction_request_id": completion.id, "api_extraction_usage": completion.usage.model_dump() if completion.usage else None,
                        "api_extraction_attempts": attempt, "api_extraction_ms": round((time.perf_counter() - started) * 1000, 2),
                        "api_extraction_prompt_sha256": cfg["prompt_sha256"],
                        "api_extraction_config": {key: cfg[key] for key in ("temperature", "max_tokens", "top_p", "frequency_penalty", "presence_penalty")},
                        "api_extraction_error": None,
                    }
                    break
                except Exception as exc:
                    last_error = f"{type(exc).__name__}: {exc}"
                    if attempt < cfg["maximum_attempts"]:
                        time.sleep(min(2**attempt, 10))
            if fields is None:
                row = {**source, "evaluation_input_identity": identity, "evaluation_reused": False, "api_extraction_requested_model": cfg["requested_model"], "api_extraction_attempts": cfg["maximum_attempts"], "api_extraction_error": last_error, "status": "failed", "completed_utc": datetime.now(timezone.utc).isoformat()}
                existing_by_id[source["sample_id"]] = row
                write_jsonl(ORACLE_EXTRACTED, [existing_by_id[item["sample_id"]] for item in raw_rows if item["sample_id"] in existing_by_id])
                raise RuntimeError(f"GPT extraction failed closed at {source['sample_id']}: {last_error}")
            row = {**source, **fields, "evaluation_input_identity": identity, "evaluation_reused": False, "status": "completed"}
        row["completed_utc"] = datetime.now(timezone.utc).isoformat()
        existing_by_id[source["sample_id"]] = row
        write_jsonl(ORACLE_EXTRACTED, [existing_by_id[item["sample_id"]] for item in raw_rows if item["sample_id"] in existing_by_id])
        completed.append(row)
        if len(completed) % 20 == 0 or len(completed) == 150:
            print({"system": "ORACLE", "completed": len(completed), "api_calls": sum(row.get("api_extraction_request_id") is not None for row in completed)}, flush=True)
    ordered = [existing_by_id[row["sample_id"]] for row in raw_rows]
    if len(ordered) != 150 or any(row["status"] not in ("completed", "runtime_failure") for row in ordered):
        raise RuntimeError("Oracle extraction incomplete")
    if sha256_file(ORACLE_RAW) != lock["oracle_raw_sha256"]:
        raise RuntimeError("Oracle raw mutated during extraction")
    return {"rows": 150, "api_calls": sum(row.get("api_extraction_request_id") is not None for row in ordered), "runtime_failures": sum(row["status"] == "runtime_failure" for row in ordered), "sha256": sha256_file(ORACLE_EXTRACTED)}
