from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
BRANCH = "final-mmlongbench-a3v2-robustness-deployment"
MODEL = "gpt-4o-2024-08-06"
PROMPT_SHA = "ceff04362f04f4d79fd34df36951da22f46eff07c1caf60e3708161e3f2197b3"
SCORER_SHA = "a6bcf5d6f2a8e8ecfb6b30a0cfb15fb08d670ac0797eab304281202e9845ae5e"
RAW_SHA = "82b74150ece2cf0262fffe7fe1ed2795e65379fa5749994142cb8487f889470a"
AUTH = HERE / "EXTERNAL_EVALUATOR_AUTHORIZATION.json"
CONFIG = HERE / "EXTERNAL_EVALUATOR_CONFIG.json"
RAW_LOCK = HERE / "A3_V2_FULL1091_RAW_LOCK.json"
RAW = HERE / "A3_V2_FULL1091_QA_RAW.jsonl"
MANIFEST = HERE / "FULL1091_POPULATION_MANIFEST.json"
C3 = ROOT / "bfull_c3_full_v1" / "outputs" / "bfull_c3_page_inputs.jsonl"
PROMPT = ROOT / "b1_m3docrag_test" / "eval" / "prompt_for_answer_extraction.md"
ENV_FILE = ROOT / "b1_m3docrag_test" / ".env"
TRANSPORT = HERE / "A3_V2_EVALUATOR_TRANSPORT.jsonl"
EVALUATOR_RAW = HERE / "A3_V2_EVALUATOR_RAW.jsonl"
EVALUATOR_LOCK = HERE / "A3_V2_EVALUATOR_RAW_LOCK.json"
REQUEST_KEYS = ("temperature", "top_p", "max_tokens", "frequency_penalty", "presence_penalty")


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def require(value: bool, message: str) -> None:
    if not value:
        raise RuntimeError(message)


def sha_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def canonical_sha(value: Any) -> str:
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    with path.open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def append_jsonl(path: Path, row: dict[str, Any]) -> None:
    with path.open("a", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(row, ensure_ascii=False) + "\n")
        stream.flush()
        os.fsync(stream.fileno())


def write_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def verify_committed_json(path: Path) -> str:
    relative = path.relative_to(ROOT).as_posix()
    commit = subprocess.check_output(["git", "log", "-1", "--format=%H", "--", relative], cwd=ROOT, text=True).strip()
    require(bool(commit), f"No commit for {relative}")
    blob = subprocess.check_output(["git", "show", f"{commit}:{relative}"], cwd=ROOT)
    require(json.loads(blob.decode("utf-8")) == read_json(path), f"Committed JSON drift: {relative}")
    return commit


def messages(question: str, raw: str) -> list[dict[str, str]]:
    return [
        {"role": "user", "content": PROMPT.read_text(encoding="utf-8")},
        {"role": "assistant", "content": f"\n\nQuestion:{question}\nAnalysis:{raw}\n"},
    ]


def request_identity(source: dict[str, Any], config: dict[str, Any]) -> tuple[str, str]:
    request_config = {key: config[key] for key in REQUEST_KEYS}
    identity = canonical_sha(
        {
            "question": source["question"],
            "raw_prediction": source["raw_qwen_output"],
            "requested_model": MODEL,
            "prompt_sha256": PROMPT_SHA,
            "request_config": request_config,
        }
    )
    payload = canonical_sha(
        {"model": MODEL, "messages": messages(source["question"], source["raw_qwen_output"]), **request_config}
    )
    return identity, payload


def parse_extraction(text: str) -> tuple[str, str]:
    text = re.sub(r"</?answer>", "", text, flags=re.I).strip()
    answer_match = re.search(
        r"Extracted answer\s*:\s*(.+?)(?:\r?\nAnswer format\s*:|$)", text, re.I | re.S
    )
    format_match = re.search(r"Answer format\s*:\s*([^\r\n]+)", text, re.I)
    answer = (answer_match.group(1) if answer_match else text).strip()
    answer = re.split(r"\r?\n\s*Answer format\s*:", answer, maxsplit=1, flags=re.I)[0].strip()
    answer = re.sub(r"\r?\n\s*(Integer|Float|String|List)\s*$", "", answer, flags=re.I).strip()
    fmt = format_match.group(1).strip() if format_match else "Unknown"
    if re.fullmatch(r"Not answerable[.!]?", answer, re.I):
        answer = "Not answerable"
    elif re.fullmatch(r"Fail to answer[.!]?", answer, re.I):
        answer = "Fail to answer"
    return answer, fmt


def retryable(exc: Exception) -> bool:
    status = getattr(exc, "status_code", None)
    return (
        type(exc).__name__
        in {"APIConnectionError", "APITimeoutError", "RateLimitError", "InternalServerError"}
        or status in {408, 409, 429}
        or (isinstance(status, int) and status >= 500)
    )


def api_client():
    from dotenv import load_dotenv
    from openai import OpenAI

    load_dotenv(ENV_FILE, override=False)
    require(bool(os.getenv("OPENAI_API_KEY")), "OPENAI_API_KEY missing")
    return OpenAI(max_retries=0, timeout=60.0)


def sources() -> list[dict[str, Any]]:
    population = read_json(MANIFEST)["rows"]
    c3_rows = read_jsonl(C3)
    raw_rows = read_jsonl(RAW)
    require(len(population) == len(c3_rows) == len(raw_rows) == 1091, "Source population mismatch")
    result = []
    for index, (pop, c3, raw) in enumerate(zip(population, c3_rows, raw_rows)):
        require(pop["sample_id"] == c3["sample_id"] == raw["sample_id"], f"Source alignment {index}")
        require(pop["source_index"] == c3["source_index"] == raw["source_index"] == index, f"Source index {index}")
        require(hashlib.sha256(c3["question"].encode()).hexdigest() == pop["question_sha256"], f"Question hash {index}")
        result.append(
            {
                "sample_id": pop["sample_id"],
                "source_index": index,
                "doc_id": pop["doc_id"],
                "answerable": pop["answerable"],
                "subgroup_tags": pop["subgroup_tags"],
                "question": c3["question"],
                "question_sha256": pop["question_sha256"],
                "raw_qwen_output": raw["raw_qwen_output"],
                "raw_qwen_output_sha256": hashlib.sha256(raw["raw_qwen_output"].encode()).hexdigest(),
            }
        )
    return result


def make_record(source: dict[str, Any], identity: str, payload: str, event: dict[str, Any]) -> dict[str, Any]:
    return {
        "schema_version": 1,
        "status": "completed",
        "sample_id": source["sample_id"],
        "source_index": source["source_index"],
        "doc_id": source["doc_id"],
        "answerable": source["answerable"],
        "subgroup_tags": source["subgroup_tags"],
        "question_sha256": source["question_sha256"],
        "raw_qwen_output_sha256": source["raw_qwen_output_sha256"],
        "request_identity": identity,
        "evaluator_payload_sha256": payload,
        "attempt_count": event["attempt"],
        "returned_model": event["returned_model"],
        "evaluator_response": event["raw_response"],
        "extracted_answer": event["extracted_answer"],
        "extracted_format": event["extracted_format"],
        "parser_status": "PASS",
        "response_id": event["response_id"],
        "response_identity": event["response_identity"],
        "usage": event["usage"],
        "latency_ms": event["latency_ms"],
        "prompt_sha256": PROMPT_SHA,
        "manual_edit": False,
        "quality_retry": False,
        "gold_loaded": False,
        "completed_utc": event["timestamp"],
    }


def validate_existing(source_rows: list[dict[str, Any]], config: dict[str, Any]) -> tuple[list[dict], list[dict]]:
    records = read_jsonl(EVALUATOR_RAW)
    events = read_jsonl(TRANSPORT)
    require(len(records) <= 1091, "Evaluator checkpoint overflow")
    require(len({row["sample_id"] for row in records}) == len(records), "Evaluator checkpoint duplicate")
    for index, record in enumerate(records):
        source = source_rows[index]
        identity, payload = request_identity(source, config)
        require(record["sample_id"] == source["sample_id"], f"Evaluator checkpoint order {index}")
        require(record["request_identity"] == identity and record["evaluator_payload_sha256"] == payload, f"Evaluator identity {index}")
        require(record["status"] == "completed" and not record["manual_edit"] and not record["quality_retry"], f"Evaluator status {index}")
        require(not record["gold_loaded"], f"Gold firewall {index}")
    return records, events


def main() -> None:
    require(subprocess.check_output(["git", "branch", "--show-current"], cwd=ROOT, text=True).strip() == BRANCH, "Wrong branch")
    require(not EVALUATOR_LOCK.exists(), "Evaluator raw is already locked")
    auth_commit = verify_committed_json(AUTH)
    config_commit = verify_committed_json(CONFIG)
    auth = read_json(AUTH)
    config = read_json(CONFIG)
    require(auth["authorized"] is True and auth["authorized_unique_payloads"] == 1091, "Authorization invalid")
    require(auth["model"] == config["model"] == MODEL, "Authorized model mismatch")
    require(auth["prompt_sha256"] == config["prompt_sha256"] == sha_file(PROMPT) == PROMPT_SHA, "Prompt drift")
    require(auth["score_answer_sha256"] == config["score_answer_sha256"] == SCORER_SHA, "Scorer identity drift")
    require(config["runner_sha256"] == sha_file(Path(__file__)), "Evaluator runner drift")
    require(sha_file(RAW) == RAW_SHA == read_json(RAW_LOCK)["raw_sha256"], "Raw prediction drift")
    require(read_json(RAW_LOCK)["external_calls"] == 0, "Raw lock external-call firewall failure")

    source_rows = sources()
    records, events = validate_existing(source_rows, config)
    response_by_sample = {
        event["sample_id"]: event for event in events if event.get("event") == "response_received"
    }
    while len(records) < len(source_rows) and source_rows[len(records)]["sample_id"] in response_by_sample:
        source = source_rows[len(records)]
        identity, payload = request_identity(source, config)
        record = make_record(source, identity, payload, response_by_sample[source["sample_id"]])
        append_jsonl(EVALUATOR_RAW, record)
        records.append(record)

    client = None
    for source in source_rows[len(records) :]:
        identity, payload = request_identity(source, config)
        prior_starts = [
            event
            for event in events
            if event.get("event") == "request_started" and event.get("sample_id") == source["sample_id"]
        ]
        terminal_attempts = {
            int(event["attempt"])
            for event in events
            if event.get("sample_id") == source["sample_id"]
            and event.get("event") in {"request_failed", "response_received", "request_abandoned_process_recovery"}
        }
        for start in prior_starts:
            if int(start["attempt"]) not in terminal_attempts:
                abandoned = {
                    "event": "request_abandoned_process_recovery",
                    "timestamp": now(),
                    "sample_id": source["sample_id"],
                    "source_index": source["source_index"],
                    "attempt": int(start["attempt"]),
                    "request_identity": identity,
                    "evaluator_payload_sha256": payload,
                    "reason": "Prior process ended without a persisted terminal transport event.",
                }
                append_jsonl(TRANSPORT, abandoned)
                events.append(abandoned)
        first_attempt = 1 + max([int(event["attempt"]) for event in prior_starts] or [0])
        require(first_attempt <= config["maximum_attempts"], f"Attempt budget exhausted: {source['sample_id']}")
        if client is None:
            client = api_client()
        response_event = None
        for attempt in range(first_attempt, config["maximum_attempts"] + 1):
            start_event = {
                "event": "request_started",
                "timestamp": now(),
                "sample_id": source["sample_id"],
                "source_index": source["source_index"],
                "attempt": attempt,
                "request_identity": identity,
                "evaluator_payload_sha256": payload,
                "model": MODEL,
            }
            append_jsonl(TRANSPORT, start_event)
            events.append(start_event)
            started = time.perf_counter()
            try:
                completion = client.chat.completions.create(
                    model=MODEL,
                    messages=messages(source["question"], source["raw_qwen_output"]),
                    temperature=config["temperature"],
                    top_p=config["top_p"],
                    max_tokens=config["max_tokens"],
                    frequency_penalty=config["frequency_penalty"],
                    presence_penalty=config["presence_penalty"],
                )
                response = (completion.choices[0].message.content or "").strip()
                returned_model = completion.model or MODEL
                answer, answer_format = parse_extraction(response)
                require(returned_model == MODEL, f"Unexpected returned evaluator model: {returned_model}")
                require(bool(response and answer), "Invalid empty evaluator response")
                response_event = {
                    "event": "response_received",
                    "timestamp": now(),
                    "sample_id": source["sample_id"],
                    "source_index": source["source_index"],
                    "attempt": attempt,
                    "request_identity": identity,
                    "evaluator_payload_sha256": payload,
                    "response_id": completion.id,
                    "returned_model": returned_model,
                    "raw_response": response,
                    "extracted_answer": answer,
                    "extracted_format": answer_format,
                    "usage": completion.usage.model_dump() if completion.usage else None,
                    "latency_ms": round((time.perf_counter() - started) * 1000, 2),
                }
                response_event["response_identity"] = canonical_sha(
                    {
                        key: response_event[key]
                        for key in ("response_id", "returned_model", "raw_response")
                    }
                )
                append_jsonl(TRANSPORT, response_event)
                events.append(response_event)
                break
            except Exception as exc:
                can_retry = retryable(exc)
                failure = {
                    "event": "request_failed",
                    "timestamp": now(),
                    "sample_id": source["sample_id"],
                    "source_index": source["source_index"],
                    "attempt": attempt,
                    "request_identity": identity,
                    "evaluator_payload_sha256": payload,
                    "error_type": type(exc).__name__,
                    "error": str(exc),
                    "retryable_transport": can_retry,
                }
                append_jsonl(TRANSPORT, failure)
                events.append(failure)
                if not can_retry or attempt == config["maximum_attempts"]:
                    raise RuntimeError(
                        f"EXTERNAL_EVALUATION_INCOMPLETE at {source['sample_id']}: {type(exc).__name__}"
                    ) from exc
                time.sleep(min(2**attempt, 10))
        require(response_event is not None, "External evaluator response missing")
        record = make_record(source, identity, payload, response_event)
        append_jsonl(EVALUATOR_RAW, record)
        records.append(record)
        if len(records) % 10 == 0 or len(records) == 1091:
            attempts = sum(event.get("event") == "request_started" for event in events)
            print(
                json.dumps(
                    {
                        "evaluator_completed": len(records),
                        "total": 1091,
                        "attempts": attempts,
                        "transport_retries": attempts - len(records),
                    }
                ),
                flush=True,
            )

    records, events = validate_existing(source_rows, config)
    require(len(records) == 1091 and len({row["sample_id"] for row in records}) == 1091, "Evaluator completeness failure")
    starts = sum(event.get("event") == "request_started" for event in events)
    failures = sum(event.get("event") == "request_failed" for event in events)
    responses = sum(event.get("event") == "response_received" for event in events)
    abandoned = sum(event.get("event") == "request_abandoned_process_recovery" for event in events)
    require(responses == 1091, "Evaluator response count failure")
    lock = {
        "schema_version": 1,
        "status": "A3_V2_EXTERNAL_EXTRACTION_RAW_LOCKED_BEFORE_LOCAL_GOLD_SCORING",
        "created_utc": now(),
        "rows": 1091,
        "unique_samples": 1091,
        "unique_payloads": 1091,
        "total_attempts": starts,
        "successful_responses": responses,
        "transport_failures": failures,
        "transport_retries": starts - 1091,
        "abandoned_process_recovery_attempts": abandoned,
        "manual_edits": 0,
        "quality_retries": 0,
        "model": MODEL,
        "prompt_sha256": PROMPT_SHA,
        "score_answer_sha256": SCORER_SHA,
        "request_config": {key: config[key] for key in REQUEST_KEYS},
        "maximum_attempts": config["maximum_attempts"],
        "raw_prediction_sha256": sha_file(RAW),
        "evaluator_raw_sha256": sha_file(EVALUATOR_RAW),
        "transport_sha256": sha_file(TRANSPORT),
        "authorization_commit": auth_commit,
        "config_commit": config_commit,
        "runner_sha256": sha_file(Path(__file__)),
        "gold_loaded": False,
        "reference_sent": False,
        "pdf_sent": False,
        "images_sent": False,
        "document_text_sent": False,
        "evidence_sent": False,
        "protocol_violation": False,
    }
    write_json(EVALUATOR_LOCK, lock)
    print(json.dumps(lock, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    main()
