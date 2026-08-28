from __future__ import annotations

import os
import re
import time
from datetime import datetime, timezone

from .config import ANSWER_EVAL, ENV_PATH, EXTRACTED, EXTRACTION_PROMPT, POPULATION, PREREGISTERED, raw_lock_path, raw_path, preregistered
from .frozen import git, verify_frozen
from .io_utils import canonical_sha, read_json, read_jsonl, sha256_file, write_jsonl


def _score_answer(gold: str, prediction: str, answer_format: str) -> float:
    import importlib.util
    spec = importlib.util.spec_from_file_location("r1_frozen_answer_eval", ANSWER_EVAL)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return float(module.score_answer(gold, prediction, answer_format))


def parse_extraction(text: str) -> tuple[str, str]:
    text = re.sub(r"</?answer>", "", text, flags=re.I).strip()
    answer_match = re.search(r"Extracted answer\s*:\s*(.+?)(?:\r?\nAnswer format\s*:|$)", text, re.I | re.S)
    format_match = re.search(r"Answer format\s*:\s*([^\r\n]+)", text, re.I)
    answer = (answer_match.group(1) if answer_match else text).strip()
    answer = re.split(r"\r?\n\s*Answer format\s*:", answer, maxsplit=1, flags=re.I)[0].strip()
    answer = re.sub(r"\r?\n\s*(Integer|Float|String|List)\s*$", "", answer, flags=re.I).strip()
    answer_format = format_match.group(1).strip() if format_match else "Unknown"
    if re.fullmatch(r"Not answerable[.!]?", answer, re.I):
        answer = "Not answerable"
    elif re.fullmatch(r"Fail to answer[.!]?", answer, re.I):
        answer = "Fail to answer"
    return answer, answer_format


def _verify_lock(system: str) -> dict:
    path = raw_lock_path(system)
    if not path.is_file():
        raise RuntimeError(f"{system} raw lock missing")
    rel = str(path.relative_to(path.parent.parent.parent)).replace("\\", "/")
    if not git("log", "--format=%H", "--", rel):
        raise RuntimeError(f"{system} raw lock not committed")
    lock = read_json(path)
    if lock["status"] == "RAW_PREDICTIONS_LOCKED_BEFORE_GPT_EVALUATION" and sha256_file(raw_path(system)) != lock["raw_sha256"]:
        raise RuntimeError(f"{system} raw predictions changed after lock")
    return lock


def _identity(row: dict, cfg: dict) -> str:
    return canonical_sha({
        "system": row["system"],
        "question": row["question"],
        "raw_prediction": row["raw_prediction"],
        "requested_model": cfg["requested_model"],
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


def extract() -> dict:
    verify_frozen()
    cfg = preregistered()["evaluator"]
    if sha256_file(EXTRACTION_PROMPT) != cfg["prompt_sha256"]:
        raise RuntimeError("Frozen evaluator prompt drift")
    locks = {system: _verify_lock(system) for system in ("C3", "C4")}
    systems = [system for system, lock in locks.items() if lock["status"] == "RAW_PREDICTIONS_LOCKED_BEFORE_GPT_EVALUATION"]
    raw = [row for system in systems for row in read_jsonl(raw_path(system))]
    population = read_json(POPULATION)
    meta = {row["sample_id"]: row for row in population}
    existing = read_jsonl(EXTRACTED)
    by_key = {(row["system"], row["sample_id"]): row for row in existing}
    if len(by_key) != len(existing):
        raise RuntimeError("Duplicate extraction checkpoint")
    api = None
    prompt = EXTRACTION_PROMPT.read_text(encoding="utf-8")
    for source in raw:
        key = (source["system"], source["sample_id"])
        identity = _identity(source, cfg)
        prior = by_key.get(key)
        if prior:
            if prior["evaluation_input_identity"] != identity or prior["status"] != "completed":
                raise RuntimeError("Extraction checkpoint mismatch")
            continue
        if api is None:
            api = _client()
        fields = None
        last_error = None
        started = time.perf_counter()
        for attempt in range(1, cfg["maximum_attempts"] + 1):
            try:
                completion = api.chat.completions.create(
                    model=cfg["requested_model"],
                    messages=[
                        {"role": "user", "content": prompt},
                        {"role": "assistant", "content": f"\n\nQuestion:{source['question']}\nAnalysis:{source['raw_prediction']}\n"},
                    ],
                    temperature=cfg["temperature"],
                    max_tokens=cfg["max_tokens"],
                    top_p=cfg["top_p"],
                    frequency_penalty=cfg["frequency_penalty"],
                    presence_penalty=cfg["presence_penalty"],
                )
                extraction_raw = (completion.choices[0].message.content or "").strip()
                answer, extracted_format = parse_extraction(extraction_raw)
                if not answer:
                    raise RuntimeError("Empty extracted answer")
                fields = {
                    "api_extracted_answer": answer,
                    "api_extracted_format": extracted_format,
                    "api_extraction_raw": extraction_raw,
                    "api_extraction_requested_model": cfg["requested_model"],
                    "api_extraction_model": completion.model or cfg["requested_model"],
                    "api_extraction_request_id": completion.id,
                    "api_extraction_usage": completion.usage.model_dump() if completion.usage else None,
                    "api_extraction_attempts": attempt,
                    "api_extraction_ms": round((time.perf_counter() - started) * 1000, 2),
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
            raise RuntimeError(f"GPT extraction failed closed at {key}: {last_error}")
        gold = meta[source["sample_id"]]
        score = _score_answer(gold["answer"], fields["api_extracted_answer"], gold["answer_format"])
        row = {
            **source,
            **fields,
            "gold_answer": gold["answer"],
            "answer_format": gold["answer_format"],
            "category_tags": gold["category_tags"],
            "official_score": score,
            "official_acc_positive": score > 0,
            "evaluation_input_identity": identity,
            "status": "completed",
            "completed_utc": datetime.now(timezone.utc).isoformat(),
        }
        by_key[key] = row
        ordered = [by_key[(item["system"], item["sample_id"])] for item in raw if (item["system"], item["sample_id"]) in by_key]
        write_jsonl(EXTRACTED, ordered)
        if len(ordered) % 50 == 0 or len(ordered) == len(raw):
            print({"completed": len(ordered), "total": len(raw)}, flush=True)
    ordered = [by_key[(item["system"], item["sample_id"])] for item in raw]
    if len(ordered) != len(raw):
        raise RuntimeError("Extraction incomplete")
    for system in systems:
        if sha256_file(raw_path(system)) != locks[system]["raw_sha256"]:
            raise RuntimeError(f"{system} raw file mutated during GPT extraction")
    return {"systems": systems, "rows": len(ordered), "api_calls": len(ordered), "sha256": sha256_file(EXTRACTED)}

