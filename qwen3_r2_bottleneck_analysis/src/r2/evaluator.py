from __future__ import annotations

import os
import sys
import time
from datetime import datetime, timezone

from .config import ANSWER_EVAL, OUTPUTS, POPULATION, R21_PREREGISTERED, WORKSPACE
from .generation import RAW, RAW_LOCK
from .io_utils import canonical_sha, read_json, read_jsonl, sha256_file, write_jsonl
from .provenance import git, verify_provenance


EXTRACTED = OUTPUTS / "qwen3_oracle_extracted.jsonl"
EXTRACTION_PROMPT = WORKSPACE / "b1_m3docrag_test" / "eval" / "prompt_for_answer_extraction.md"
ENV_PATH = WORKSPACE / "b1_m3docrag_test" / ".env"


def _exact_r1_helpers():
    source_root = str(WORKSPACE / "qwen3_reader_upgrade" / "src")
    if source_root not in sys.path:
        sys.path.insert(0, source_root)
    from r1.evaluator import _score_answer, parse_extraction
    return _score_answer, parse_extraction


def _client():
    from dotenv import load_dotenv
    from openai import OpenAI
    load_dotenv(ENV_PATH, override=False)
    if not os.getenv("OPENAI_API_KEY"):
        raise RuntimeError("OPENAI_API_KEY missing")
    return OpenAI(max_retries=0, timeout=60.0)


def _require_raw_lock_committed() -> tuple[dict, str]:
    if not RAW_LOCK.is_file():
        raise RuntimeError("Oracle raw lock missing")
    relative = RAW_LOCK.relative_to(WORKSPACE).as_posix()
    commits = git("log", "--format=%H", "--", relative)
    if not commits:
        raise RuntimeError("Oracle raw lock must be committed before evaluator")
    lock = read_json(RAW_LOCK)
    if lock["status"] != "QWEN3_ORACLE_RAW_LOCKED_BEFORE_GOLD_EVALUATION":
        raise RuntimeError("Oracle raw lock status is invalid")
    if sha256_file(RAW) != lock["raw_sha256"]:
        raise RuntimeError("Oracle raw predictions changed after raw lock")
    return lock, commits.splitlines()[0]


def _identity(source: dict, cfg: dict) -> str:
    return canonical_sha({
        "sample_id": source["sample_id"],
        "question": source["question"],
        "raw_prediction": source["raw_prediction"],
        "requested_model": cfg["requested_model"],
        "prompt_sha256": cfg["prompt_sha256"],
        "request_config": {key: cfg[key] for key in ("temperature", "max_tokens", "top_p", "frequency_penalty", "presence_penalty")},
    })


def evaluate_oracle() -> dict:
    verify_provenance()
    raw_lock, raw_lock_commit = _require_raw_lock_committed()
    prereg = read_json(R21_PREREGISTERED)
    cfg = prereg["evaluator"]
    if sha256_file(EXTRACTION_PROMPT) != cfg["prompt_sha256"]:
        raise RuntimeError("Frozen extraction prompt drift")
    if sha256_file(ANSWER_EVAL) != cfg["scorer_sha256"]:
        raise RuntimeError("Frozen score_answer drift")
    raw = read_jsonl(RAW)
    population = read_json(POPULATION)
    if len(raw) != 150 or len(population) != 150:
        raise RuntimeError("Oracle evaluation population incomplete")
    if [row["sample_id"] for row in raw] != [row["sample_id"] for row in population]:
        raise RuntimeError("Oracle raw/final150 order mismatch")
    meta = {row["sample_id"]: row for row in population}
    existing = read_jsonl(EXTRACTED)
    by_id = {row["sample_id"]: row for row in existing}
    if len(by_id) != len(existing):
        raise RuntimeError("Duplicate evaluator checkpoint")
    for old, source in zip(existing, raw):
        if old["sample_id"] != source["sample_id"] or old["evaluation_input_identity"] != _identity(source, cfg):
            raise RuntimeError("Evaluator checkpoint identity mismatch")
        if old["status"] != "completed" or old.get("api_extraction_error") is not None:
            raise RuntimeError("Invalid evaluator checkpoint; STOP for review")
    score_answer, parse_extraction = _exact_r1_helpers()
    prompt = EXTRACTION_PROMPT.read_text(encoding="utf-8")
    api = None
    api_calls = 0
    ordered = list(existing)
    for source in raw[len(existing):]:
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
                api_calls += 1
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
            raise RuntimeError(f"GPT extraction failed closed at {source['sample_id']}: {last_error}")
        gold = meta[source["sample_id"]]
        official_score = float(score_answer(gold["answer"], fields["api_extracted_answer"], gold["answer_format"]))
        row = {
            **source,
            **fields,
            "gold_answer": gold["answer"],
            "answer_format": gold["answer_format"],
            "category_tags": gold["category_tags"],
            "official_score": official_score,
            "official_acc_positive": official_score > 0,
            "evaluation_input_identity": _identity(source, cfg),
            "raw_lock_sha256": sha256_file(RAW_LOCK),
            "raw_lock_commit": raw_lock_commit,
            "status": "completed",
            "completed_utc": datetime.now(timezone.utc).isoformat(),
        }
        ordered.append(row)
        write_jsonl(EXTRACTED, ordered)
        if len(ordered) % 10 == 0 or len(ordered) == 150:
            print({"evaluated": len(ordered), "total": 150}, flush=True)
    if len(ordered) != 150:
        raise RuntimeError("Oracle evaluation incomplete")
    if sha256_file(RAW) != raw_lock["raw_sha256"]:
        raise RuntimeError("Oracle raw predictions mutated during evaluation")
    return {"status": "COMPLETE", "rows": 150, "new_api_calls": api_calls, "extracted_sha256": sha256_file(EXTRACTED)}

