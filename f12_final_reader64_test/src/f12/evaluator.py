from __future__ import annotations

import json
import os
import re
import time
from datetime import datetime, timezone

from .config import ENV_PATH, EXTRACTION_PROMPT, OUTPUTS, config, extracted_predictions, raw_predictions
from .frozen import git, verify_frozen
from .io_utils import append_jsonl, canonical_sha, read_json, read_jsonl, sha256_file, write_jsonl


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


def evaluation_identity(row: dict, cfg: dict) -> str:
    return canonical_sha(
        {
            "question": row["question"],
            "raw_prediction": row["raw_prediction"],
            "requested_model": cfg["requested_model"],
            "prompt_sha256": cfg["prompt_sha256"],
            "request_config": {key: cfg[key] for key in ("temperature", "max_tokens", "top_p", "frequency_penalty", "presence_penalty")},
        }
    )


def _client():
    from dotenv import load_dotenv
    from openai import OpenAI

    load_dotenv(ENV_PATH, override=False)
    if not os.getenv("OPENAI_API_KEY"):
        raise RuntimeError("OPENAI_API_KEY missing")
    return OpenAI(max_retries=0, timeout=60.0)


def _verify_raw_lock_committed() -> dict:
    lock_path = OUTPUTS / "F12_RAW_PREDICTIONS_LOCK.json"
    if not lock_path.is_file():
        raise RuntimeError("Raw prediction lock missing")
    commits = git("log", "--format=%H", "--", str(lock_path.relative_to(OUTPUTS.parent.parent))).splitlines()
    if not commits:
        raise RuntimeError("Raw prediction lock has not been committed")
    lock = read_json(lock_path)
    for system, values in lock["systems"].items():
        if sha256_file(raw_predictions(system)) != values["raw_sha256"]:
            raise RuntimeError(f"Raw {system} changed after lock")
    return lock


def extract(system: str) -> dict:
    system = system.upper()
    verify_frozen()
    lock = _verify_raw_lock_committed()
    cfg = config()["evaluator"]
    prompt = EXTRACTION_PROMPT.read_text(encoding="utf-8")
    if sha256_file(EXTRACTION_PROMPT) != cfg["prompt_sha256"]:
        raise RuntimeError("Evaluator prompt drift")
    raw_path = raw_predictions(system)
    before = sha256_file(raw_path)
    raw_rows = read_jsonl(raw_path)
    output = extracted_predictions(system)
    existing = read_jsonl(output)
    if len(existing) > len(raw_rows):
        raise RuntimeError("Extraction checkpoint has too many rows")
    raw_by_id = {row["sample_id"]: row for row in raw_rows}
    existing_by_id = {}
    for old in existing:
        sample_id = old["sample_id"]
        source = raw_by_id.get(sample_id)
        if source is None or sample_id in existing_by_id or old["evaluation_input_identity"] != evaluation_identity(source, cfg):
            raise RuntimeError("Extraction checkpoint mismatch")
        existing_by_id[sample_id] = old
    c5_extracted = {row["sample_id"]: row for row in read_jsonl(extracted_predictions("C5"))} if system == "S3" else {}
    client = None
    completed = [row for row in existing if row.get("status") == "completed"]
    for source_index, source in enumerate(raw_rows):
        checkpoint = existing_by_id.get(source["sample_id"])
        if checkpoint is not None and checkpoint.get("status") == "completed":
            continue
        identity = evaluation_identity(source, cfg)
        prior = c5_extracted.get(source["sample_id"])
        if source.get("prediction_reuse_source") == "C5" and prior and prior["evaluation_input_identity"] == identity:
            api_fields = {key: value for key, value in prior.items() if key.startswith("api_")}
            row = {**source, **api_fields, "evaluation_input_identity": identity, "evaluation_reused": True, "evaluation_reuse_source": "C5", "status": "completed"}
        else:
            if client is None:
                client = _client()
            started = time.perf_counter()
            last_error = None
            fields = None
            for attempt in range(1, cfg["maximum_attempts"] + 1):
                try:
                    completion = client.chat.completions.create(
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
                    raw_text = (completion.choices[0].message.content or "").strip()
                    answer, answer_format = parse_extraction(raw_text)
                    if not answer:
                        raise RuntimeError("Empty extracted answer")
                    fields = {
                        "api_extracted_answer": answer,
                        "api_extracted_format": answer_format,
                        "api_extraction_raw": raw_text,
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
                row = {
                    **source,
                    "evaluation_input_identity": identity,
                    "evaluation_reused": False,
                    "evaluation_reuse_source": None,
                    "api_extraction_requested_model": cfg["requested_model"],
                    "api_extraction_attempts": cfg["maximum_attempts"],
                    "api_extraction_error": last_error,
                    "status": "failed",
                    "completed_utc": datetime.now(timezone.utc).isoformat(),
                }
                existing_by_id[source["sample_id"]] = row
                write_jsonl(output, [existing_by_id[item["sample_id"]] for item in raw_rows if item["sample_id"] in existing_by_id])
                raise RuntimeError(f"GPT extraction failed closed at {source['sample_id']}: {last_error}")
            row = {**source, **fields, "evaluation_input_identity": identity, "evaluation_reused": False, "evaluation_reuse_source": None, "status": "completed"}
        row["completed_utc"] = datetime.now(timezone.utc).isoformat()
        append_is_safe = source["sample_id"] not in existing_by_id and len(existing_by_id) == source_index
        existing_by_id[source["sample_id"]] = row
        if append_is_safe:
            append_jsonl(output, row)
        else:
            write_jsonl(output, [existing_by_id[item["sample_id"]] for item in raw_rows if item["sample_id"] in existing_by_id])
        completed.append(row)
        if len(completed) % 20 == 0 or len(completed) == 150:
            print(json.dumps({"system": system, "completed": len(completed), "api_calls": sum(not x["evaluation_reused"] for x in completed), "reused": sum(x["evaluation_reused"] for x in completed)}), flush=True)
    if sha256_file(raw_path) != before or before != lock["systems"][system]["raw_sha256"]:
        raise RuntimeError("Raw predictions mutated during evaluation")
    completed = [existing_by_id[row["sample_id"]] for row in raw_rows if existing_by_id.get(row["sample_id"], {}).get("status") == "completed"]
    if len(completed) != 150:
        raise RuntimeError(f"{system} extraction incomplete")
    return {"system": system, "rows": 150, "api_calls": sum(not row["evaluation_reused"] for row in completed), "reused": sum(row["evaluation_reused"] for row in completed), "output_sha256": sha256_file(output)}
