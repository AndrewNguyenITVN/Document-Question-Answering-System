from __future__ import annotations

import os
import re
import sys
import time

from .config import (
    ANSWER_SCORER,
    ENV_PATH,
    EVALUATED,
    EVALUATED_LOCK,
    EXTRACTION_PROMPT,
    POPULATION,
    RAW,
    RAW_LOCK,
    ROOT,
    preregistered,
)
from .io_utils import canonical_sha, now_utc, read_json, read_jsonl, sha256_file, write_json, write_jsonl
from .verify import git


def _score_answer(gold: str, prediction: str, answer_format: str) -> float:
    source_root = str(ANSWER_SCORER.parents[2])
    if source_root not in sys.path:
        sys.path.insert(0, source_root)
    from b1_m3docrag.answer_eval import score_answer

    return float(score_answer(gold, prediction, answer_format))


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


def _require_committed_raw_lock() -> tuple[dict, str]:
    if not RAW_LOCK.is_file():
        raise RuntimeError("raw lock missing")
    rel = RAW_LOCK.relative_to(ROOT).as_posix()
    commit = git("log", "-1", "--format=%H", "--", rel)
    if not commit:
        raise RuntimeError("raw lock must be committed before evaluator")
    lock = read_json(RAW_LOCK)
    if lock["status"] != "RAW_PREDICTIONS_LOCKED_BEFORE_GPT_EVALUATION" or sha256_file(RAW) != lock["raw_sha256"]:
        raise RuntimeError("raw lock/hash invalid")
    return lock, commit


def _identity(source: dict, cfg: dict) -> str:
    return canonical_sha(
        {
            "system": source["system"],
            "question": source["question"],
            "raw_prediction": source["raw_prediction"],
            "requested_model": cfg["requested_model"],
            "prompt_sha256": cfg["prompt_sha256"],
            "request_config": {
                key: cfg[key]
                for key in ("temperature", "max_tokens", "top_p", "frequency_penalty", "presence_penalty")
            },
        }
    )


def _client():
    from dotenv import load_dotenv
    from openai import OpenAI

    load_dotenv(ENV_PATH, override=False)
    if not os.getenv("OPENAI_API_KEY"):
        raise RuntimeError("OPENAI_API_KEY missing")
    return OpenAI(max_retries=0, timeout=60.0)


def evaluate() -> dict:
    raw_lock, raw_lock_commit = _require_committed_raw_lock()
    prereg = preregistered()
    cfg = prereg["evaluator"]
    if sha256_file(EXTRACTION_PROMPT) != cfg["prompt_sha256"] or sha256_file(ANSWER_SCORER) != cfg["scorer_sha256"]:
        raise RuntimeError("frozen evaluator/scorer drift")
    raw = read_jsonl(RAW)
    population = read_json(POPULATION)
    meta = {row["sample_id"]: row for row in population}
    if len(raw) != 150 or [row["sample_id"] for row in raw] != [row["sample_id"] for row in population]:
        raise RuntimeError("raw/evaluator population mismatch")
    existing = read_jsonl(EVALUATED)
    by_id = {row["sample_id"]: row for row in existing}
    if len(by_id) != len(existing):
        raise RuntimeError("duplicate evaluator checkpoint")
    api = None
    prompt = EXTRACTION_PROMPT.read_text(encoding="utf-8")
    for source in raw:
        identity = _identity(source, cfg)
        prior = by_id.get(source["sample_id"])
        if prior:
            if prior["evaluation_input_identity"] != identity or prior["status"] != "completed":
                raise RuntimeError("evaluator checkpoint mismatch")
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
                    raise RuntimeError("empty extracted answer")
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
                    "api_extraction_config": {
                        key: cfg[key]
                        for key in ("temperature", "max_tokens", "top_p", "frequency_penalty", "presence_penalty")
                    },
                    "api_extraction_error": None,
                }
                break
            except Exception as exc:
                last_error = f"{type(exc).__name__}: {exc}"
                if attempt < cfg["maximum_attempts"]:
                    time.sleep(min(2**attempt, 10))
        if fields is None:
            raise RuntimeError(f"GPT extraction failed closed at {source['sample_id']}: {last_error}")
        gold = meta[source["sample_id"]]
        score = _score_answer(gold["answer"], fields["api_extracted_answer"], gold["answer_format"])
        row = {
            **source,
            **fields,
            "gold_answer": gold["answer"],
            "answer_format": gold["answer_format"],
            "category_tags": gold["category_tags"],
            "audited_evidence_pages": gold["audited_evidence_pages"],
            "official_score": score,
            "official_acc_positive": score > 0,
            "evaluation_input_identity": identity,
            "status": "completed",
            "completed_utc": now_utc(),
        }
        by_id[source["sample_id"]] = row
        ordered = [by_id[item["sample_id"]] for item in raw if item["sample_id"] in by_id]
        write_jsonl(EVALUATED, ordered)
        if len(ordered) % 10 == 0 or len(ordered) == 150:
            print({"evaluated": len(ordered), "total": 150}, flush=True)
    ordered = [by_id[item["sample_id"]] for item in raw]
    if len(ordered) != 150 or sha256_file(RAW) != raw_lock["raw_sha256"]:
        raise RuntimeError("evaluation incomplete or raw mutated")
    return {"rows": 150, "evaluated_sha256": sha256_file(EVALUATED), "raw_lock_commit": raw_lock_commit}


def lock_evaluated() -> dict:
    if EVALUATED_LOCK.exists():
        raise RuntimeError("evaluated lock already exists")
    raw_lock, raw_lock_commit = _require_committed_raw_lock()
    rows = read_jsonl(EVALUATED)
    if len(rows) != 150 or len({row["sample_id"] for row in rows}) != 150 or any(row["status"] != "completed" for row in rows):
        raise RuntimeError("cannot lock incomplete evaluated predictions")
    cfg = preregistered()["evaluator"]
    lock = {
        "schema_version": 1,
        "status": "EVALUATED_PREDICTIONS_LOCKED",
        "created_utc": now_utc(),
        "rows": 150,
        "evaluated_sha256": sha256_file(EVALUATED),
        "raw_sha256": raw_lock["raw_sha256"],
        "raw_lock_sha256": sha256_file(RAW_LOCK),
        "raw_lock_commit": raw_lock_commit,
        "evaluator_model": cfg["requested_model"],
        "evaluator_prompt_sha256": cfg["prompt_sha256"],
        "scorer_sha256": cfg["scorer_sha256"],
        "manual_score_edits": 0,
    }
    write_json(EVALUATED_LOCK, lock)
    return lock

