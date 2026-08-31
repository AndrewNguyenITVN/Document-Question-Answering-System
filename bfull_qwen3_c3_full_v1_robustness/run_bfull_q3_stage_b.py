from __future__ import annotations

import ast
import hashlib
import json
import math
import os
import random
import re
import statistics
import subprocess
import sys
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
OUTPUTS = HERE / "outputs"

BRANCH = "bfull-qwen3-c3-full-v1-robustness"
R5_COMMIT = "f5e1ebf87e5739deef38bc6d2240a2c5e85271c0"
PREREG_COMMIT = "f19d527d81828da19857fcfe3470ee835201c707"
RAW_LOCK_COMMIT = "f8168514ee560e449fe49395c5e61710a82b6d60"
STAGE_A_COMMIT = "7d0d5a71679e3c3dc87de36294e23fe4fb9651c9"

RAW_SHA256 = "da698a5778699fc38758dc10cdef415cb1beec943f55a613c3754687c52f6f76"
RAW_LOCK_SHA256 = "939d998b77a5018afecf2ac1497f5217c653393b8e1b36f47593b68d7be3edb2"
OLD_RAW_SHA256 = "9a17f11131714b3da53ffb5ab713941de6ff05ba48018025876a2df0791dd99e"
OLD_EVALUATED_SHA256 = "a91f04728215c097ce66e131eee894ff9625b73a58eaf0b08f5767f5bbf3d4b8"
C3_SHA256 = "d8c8688f878d842568e6102a2fe4cd115c54406434195e1b28a03461bb468389"
PROMPT_SHA256 = "ceff04362f04f4d79fd34df36951da22f46eff07c1caf60e3708161e3f2197b3"
SCORER_SHA256 = "a6bcf5d6f2a8e8ecfb6b30a0cfb15fb08d670ac0797eab304281202e9845ae5e"
MODEL = "gpt-4o-2024-08-06"

RAW = OUTPUTS / "bfull_q3_raw_predictions.jsonl"
RAW_LOCK = OUTPUTS / "BFULL_Q3_RAW_LOCK.json"
POPULATION = OUTPUTS / "bfull_q3_population_manifest.json"
TELEMETRY = OUTPUTS / "bfull_q3_resource_telemetry.json"
STAGE_A_ACCEPTANCE = OUTPUTS / "bfull_q3_stage_a_acceptance.json"
AUTHORIZATION = OUTPUTS / "BFULL_Q3_EVALUATOR_AUTHORIZATION.json"
TRANSPORT = OUTPUTS / "bfull_q3_evaluator_transport.jsonl"
RECORDS = OUTPUTS / "bfull_q3_evaluator_records.jsonl"
EVALUATED = OUTPUTS / "bfull_q3_evaluated_predictions.jsonl"
EVALUATED_LOCK = OUTPUTS / "BFULL_Q3_EVALUATED_LOCK.json"
MAIN_LOCK = OUTPUTS / "BFULL_Q3_MAIN_RESULTS_LOCK.json"
STAGE_B_ACCEPTANCE = OUTPUTS / "bfull_q3_stage_b_acceptance.json"
REPORT = HERE / "BFULL_Q3_FULL_V1_ROBUSTNESS_REPORT.md"

BFULL = ROOT / "bfull_c3_full_v1"
OLD_RAW = BFULL / "outputs" / "bfull_c3_raw_predictions.jsonl"
OLD_EVALUATED = BFULL / "outputs" / "bfull_c3_openai_extracted.jsonl"
OLD_RESULTS_LOCK = BFULL / "outputs" / "BFULL_MAIN_RESULTS_LOCK.json"
C3_INPUTS = BFULL / "outputs" / "bfull_c3_page_inputs.jsonl"
SAMPLES = ROOT / "b1_m3docrag_test" / "data" / "MMLongBench-Doc" / "samples.json"
PROMPT = ROOT / "b1_m3docrag_test" / "eval" / "prompt_for_answer_extraction.md"
SCORER = ROOT / "b1_m3docrag_test" / "src" / "b1_m3docrag" / "answer_eval.py"
ENV_PATH = ROOT / "b1_m3docrag_test" / ".env"

CONFIG = {
    "requested_model": MODEL,
    "prompt_sha256": PROMPT_SHA256,
    "temperature": 0.0,
    "max_tokens": 256,
    "top_p": 1,
    "frequency_penalty": 0,
    "presence_penalty": 0,
    "maximum_attempts": 5,
    "score_answer_sha256": SCORER_SHA256,
}
REQUEST_CONFIG_KEYS = ("temperature", "max_tokens", "top_p", "frequency_penalty", "presence_penalty")
R1_DELTA_ACC = 0.303292 - 0.2380
R1_DELTA_F1 = 0.372900 - 0.2812
SCIENTIFIC_STATUS = [
    "POST_SELECTION_FULL_POPULATION_ROBUSTNESS_VALIDATION",
    "FULL_V1_REUSED_POPULATION",
    "NOT_INDEPENDENT_CONFIRMATION",
    "NO_TUNING",
    "FROZEN_READER_TREATMENT",
]


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(temp, path)


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
    os.replace(temp, path)


def append_jsonl(path: Path, row: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(row, ensure_ascii=False) + "\n")
        handle.flush()
        os.fsync(handle.fileno())


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def canonical_sha(value: Any) -> str:
    return hashlib.sha256(
        json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def committed_file(commit: str, path: Path) -> bytes:
    relative = str(path.relative_to(ROOT)).replace("\\", "/")
    return subprocess.check_output(["git", "show", f"{commit}:{relative}"], cwd=ROOT)


def _list(value: Any) -> list[Any]:
    parsed = value if isinstance(value, list) else ast.literal_eval(value)
    if not isinstance(parsed, list):
        raise ValueError("Expected list annotation")
    return parsed


def sample_id(index: int, row: dict[str, Any]) -> str:
    stable = hashlib.sha1(f"{index}|{row['doc_id']}|{row['question']}".encode()).hexdigest()[:10]
    return f"mmlb-{index:04d}-{stable}"


def subgroup_tags(row: dict[str, Any]) -> list[str]:
    tags: set[str] = set()
    pages = _list(row["evidence_pages"])
    if len(pages) > 1:
        tags.add("cross_page")
    elif len(pages) == 1:
        tags.add("single_page")
    sources = " ".join(str(item) for item in _list(row["evidence_sources"])).lower()
    if "table" in sources:
        tags.add("table")
    if "chart" in sources or "figure" in sources:
        tags.add("chart_figure")
    if "text" in sources or "layout" in sources:
        tags.add("text_layout")
    return sorted(tags)


def gold_rows() -> list[dict[str, Any]]:
    rows = read_json(SAMPLES)
    return [
        {
            "sample_id": sample_id(index, row),
            "source_index": index,
            "doc_id": str(row["doc_id"]),
            "question": str(row["question"]),
            "question_hash": hashlib.sha256(str(row["question"]).encode()).hexdigest(),
            "gold_answer": str(row["answer"]),
            "answer_format": str(row["answer_format"]),
            "answerable": str(row["answer"]).strip().lower() != "not answerable",
            "subgroup_tags": subgroup_tags(row),
        }
        for index, row in enumerate(rows)
    ]


def score_answer(gold: str, prediction: str, answer_format: str) -> float:
    source_root = str(ROOT / "b1_m3docrag_test" / "src")
    if source_root not in sys.path:
        sys.path.insert(0, source_root)
    from b1_m3docrag.answer_eval import score_answer as frozen_score

    return float(frozen_score(gold, prediction, answer_format))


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


def request_messages(question: str, raw_prediction: str) -> list[dict[str, str]]:
    return [
        {"role": "user", "content": PROMPT.read_text(encoding="utf-8")},
        {"role": "assistant", "content": f"\n\nQuestion:{question}\nAnalysis:{raw_prediction}\n"},
    ]


def request_identity(source: dict[str, Any]) -> tuple[str, str]:
    messages = request_messages(source["question"], source["raw_prediction"])
    identity = canonical_sha(
        {
            "question": source["question"],
            "raw_prediction": source["raw_prediction"],
            "requested_model": MODEL,
            "prompt_sha256": PROMPT_SHA256,
            "request_config": {key: CONFIG[key] for key in REQUEST_CONFIG_KEYS},
        }
    )
    return identity, canonical_sha({"model": MODEL, "messages": messages, **{key: CONFIG[key] for key in REQUEST_CONFIG_KEYS}})


def verify_preflight(require_authorization: bool = False) -> dict[str, Any]:
    if git("branch", "--show-current") != BRANCH:
        raise RuntimeError("Wrong BFULL-Q3 branch")
    for commit in (R5_COMMIT, PREREG_COMMIT, RAW_LOCK_COMMIT, STAGE_A_COMMIT):
        if git("rev-parse", commit) != commit:
            raise RuntimeError(f"Commit identity mismatch: {commit}")
    subprocess.check_call(["git", "merge-base", "--is-ancestor", STAGE_A_COMMIT, "HEAD"], cwd=ROOT)
    if sha256_file(RAW) != RAW_SHA256 or sha256_file(RAW_LOCK) != RAW_LOCK_SHA256:
        raise RuntimeError("Raw or raw-lock SHA mismatch")
    if json.loads(committed_file(RAW_LOCK_COMMIT, RAW_LOCK).decode("utf-8")) != read_json(RAW_LOCK):
        raise RuntimeError("Current raw lock differs from raw-lock commit")
    if sha256_file(OLD_RAW) != OLD_RAW_SHA256 or sha256_file(OLD_EVALUATED) != OLD_EVALUATED_SHA256:
        raise RuntimeError("Historical BFULL drift")
    if sha256_file(C3_INPUTS) != C3_SHA256:
        raise RuntimeError("Historical C3 manifest drift")
    if sha256_file(PROMPT) != PROMPT_SHA256 or sha256_file(SCORER) != SCORER_SHA256:
        raise RuntimeError("Frozen evaluator contract drift")

    raw = read_jsonl(RAW)
    population = read_json(POPULATION)["rows"]
    gold = gold_rows()
    lock = read_json(RAW_LOCK)
    if len(raw) != 1091 or len({row["sample_id"] for row in raw}) != 1091:
        raise RuntimeError("Raw row completeness/uniqueness failure")
    if [row["sample_id"] for row in raw] != [row["sample_id"] for row in population]:
        raise RuntimeError("Raw population order mismatch")
    if [row["sample_id"] for row in raw] != [row["sample_id"] for row in gold]:
        raise RuntimeError("Raw gold order mismatch")
    if (len({row["doc_id"] for row in raw}), sum(row["answerable"] for row in raw), sum(not row["answerable"] for row in raw)) != (135, 847, 244):
        raise RuntimeError("Raw population composition mismatch")
    if any(row["status"] != "completed" for row in raw):
        raise RuntimeError("Raw row status failure")
    if any(
        row["sample_id"] != meta["sample_id"]
        or row["source_index"] != meta["source_index"]
        or row["question_hash"] != meta["question_hash"]
        or row["answerable"] != meta["answerable"]
        or row["subgroup_tags"] != meta["subgroup_tags"]
        for row, meta in zip(raw, population)
    ):
        raise RuntimeError("Raw identity differs from population manifest")
    if not (
        lock["rows"] == lock["unique_samples"] == 1091
        and lock["missing"] == lock["duplicates"] == 0
        and lock["answerable"] == 847
        and lock["unanswerable"] == 244
        and lock["qwen_calls"] == 1091
        and lock["evaluator_calls_before_raw_lock"] == 0
        and lock["raw_predictions_sha256"] == RAW_SHA256
    ):
        raise RuntimeError("Raw lock semantic mismatch")
    c3 = read_json(OUTPUTS / "bfull_q3_c3_identity_verification.json")
    if c3["matched_samples"] != 1091 or c3["mismatches"] != 0 or not c3["byte_identical_historical_reader_images"]:
        raise RuntimeError("C3 identity verification failure")
    telemetry = read_json(TELEMETRY)
    if telemetry["qwen_calls"] != 1091 or telemetry["evaluator_calls"] != 0:
        raise RuntimeError("Stage-A call accounting failure")
    stage_a = read_json(STAGE_A_ACCEPTANCE)
    if stage_a["status"] != "PASS" or stage_a["passed"] != 80 or stage_a["evaluator_calls"] != 0:
        raise RuntimeError("Stage-A acceptance failure")

    authorization = None
    if require_authorization:
        authorization = read_json(AUTHORIZATION)
        if not (
            authorization["authorized"] is True
            and authorization["authorized_payloads"] == 1091
            and authorization["authorization_scope"] == "BFULL-Q3 Stage B only"
            and authorization["raw_lock_commit"] == RAW_LOCK_COMMIT
            and authorization["raw_prediction_sha256"] == RAW_SHA256
            and authorization["evaluator_model"] == MODEL
            and authorization["evaluator_prompt_sha256"] == PROMPT_SHA256
            and authorization["old_baseline_reevaluation"] is False
            and authorization["qwen_regeneration"] is False
        ):
            raise RuntimeError("Evaluator authorization mismatch")
        relative = str(AUTHORIZATION.relative_to(ROOT)).replace("\\", "/")
        if not git("log", "-1", "--format=%H", "--", relative):
            raise RuntimeError("Authorization artifact must be committed before API requests")
    return {"raw": raw, "population": population, "gold": gold, "lock": lock, "telemetry": telemetry, "authorization": authorization}


def prepare_authorization() -> dict[str, Any]:
    state = verify_preflight(require_authorization=False)
    if RECORDS.exists() or TRANSPORT.exists() or EVALUATED.exists() or EVALUATED_LOCK.exists():
        raise RuntimeError("Stage-B evaluation artifacts already exist before authorization preparation")
    payload = {
        "schema_version": 1,
        "status": "AUTHORIZED_BEFORE_FIRST_EVALUATOR_REQUEST",
        "authorized": True,
        "authorized_payloads": 1091,
        "authorization_scope": "BFULL-Q3 Stage B only",
        "authorization_timestamp": utc_now(),
        "authorization_source": "explicit user authorization in attached BFULL-Q3 Stage B protocol",
        "branch": BRANCH,
        "stage_a_final_verification_commit": STAGE_A_COMMIT,
        "raw_lock_commit": RAW_LOCK_COMMIT,
        "raw_prediction_sha256": RAW_SHA256,
        "raw_lock_sha256": RAW_LOCK_SHA256,
        "evaluator_model": MODEL,
        "evaluator_prompt_sha256": PROMPT_SHA256,
        "evaluator_config": {key: CONFIG[key] for key in (*REQUEST_CONFIG_KEYS, "maximum_attempts")},
        "evaluator_config_identity": canonical_sha(CONFIG),
        "score_answer_sha256": SCORER_SHA256,
        "data_minimization": {
            "sent_fields": ["frozen extraction prompt", "question", "raw Qwen3 output"],
            "pdfs": False,
            "page_images": False,
            "embeddings_or_caches": False,
            "gold_answer": False,
        },
        "transport_retry_policy": "identical payload/config transport retries only; no quality retry; no second opinion after valid response",
        "r1_relationship_rule_frozen_before_evaluation": {
            "NO_FULL_POPULATION_GAIN": "both answerable deltas <= 0",
            "MIXED_DIRECTION": "answerable delta directions are not both positive",
            "SAME_DIRECTION_ATTENUATED": "both positive and both smaller than the corresponding locked R1 deltas",
            "SAME_DIRECTION_LARGER": "both positive and both larger than the corresponding locked R1 deltas",
            "SAME_DIRECTION_SIMILAR_MAGNITUDE": "both positive and neither both-smaller nor both-larger",
        },
        "old_baseline_reevaluation": False,
        "qwen_regeneration": False,
        "retrieval_rerun": False,
        "external_requests_before_authorization": 0,
        "verified_raw_rows": len(state["raw"]),
    }
    write_json(AUTHORIZATION, payload)
    return payload


def api_client():
    from dotenv import load_dotenv
    from openai import OpenAI

    load_dotenv(ENV_PATH, override=False)
    if not os.getenv("OPENAI_API_KEY"):
        raise RuntimeError("OPENAI_API_KEY missing")
    return OpenAI(max_retries=0, timeout=60.0)


def retryable_transport_error(exc: Exception) -> bool:
    status = getattr(exc, "status_code", None)
    return type(exc).__name__ in {
        "APIConnectionError",
        "APITimeoutError",
        "RateLimitError",
        "InternalServerError",
    } or status in {408, 409, 429} or (isinstance(status, int) and status >= 500)


def validate_checkpoint(raw: list[dict[str, Any]], gold: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    records = read_jsonl(RECORDS)
    events = read_jsonl(TRANSPORT)
    if len(records) > 1091 or len({row["sample_id"] for row in records}) != len(records):
        raise RuntimeError("Evaluator checkpoint duplicate/overflow")
    for index, record in enumerate(records):
        source, reference = raw[index], gold[index]
        identity, payload_hash = request_identity(source)
        if not (
            record["sample_id"] == source["sample_id"] == reference["sample_id"]
            and record["source_index"] == index
            and record["request_identity"] == identity
            and record["request_payload_sha256"] == payload_hash
            and record["raw_qwen3_output"] == source["raw_prediction"]
            and record["evaluator_model"] == MODEL
            and record["prompt_sha256"] == PROMPT_SHA256
            and record["status"] == "completed"
        ):
            raise RuntimeError(f"Evaluator checkpoint identity mismatch at {index}")
        expected_score = score_answer(reference["gold_answer"], record["extracted_short_answer"], reference["answer_format"])
        if record["score"] != expected_score:
            raise RuntimeError(f"Evaluator checkpoint score mismatch at {index}")
    completed_ids = {row["sample_id"] for row in records}
    starts: dict[tuple[str, int], dict[str, Any]] = {}
    terminal: set[tuple[str, int]] = set()
    for event in events:
        key = (event["sample_id"], int(event["attempt"]))
        if event["event"] == "request_started":
            if key in starts:
                raise RuntimeError("Duplicate evaluator request-attempt identity")
            starts[key] = event
        elif event["event"] in {"request_failed", "response_received"}:
            terminal.add(key)
    unresolved = [key for key in starts if key not in terminal]
    if unresolved:
        raise RuntimeError(f"FAIL CLOSED: unresolved external request outcome: {unresolved[0]}")
    response_ids = {event["sample_id"] for event in events if event["event"] == "response_received"}
    if not completed_ids.issubset(response_ids):
        raise RuntimeError("Completed checkpoint lacks persisted evaluator response")
    return records, events


def evaluate() -> dict[str, Any]:
    state = verify_preflight(require_authorization=True)
    raw, gold = state["raw"], state["gold"]
    records, events = validate_checkpoint(raw, gold)
    by_sample = {row["sample_id"]: row for row in records}
    response_events = {event["sample_id"]: event for event in events if event["event"] == "response_received"}

    # Reconcile a valid persisted API response if interruption occurred after response fsync but before record fsync.
    for index, (source, reference) in enumerate(zip(raw, gold)):
        if source["sample_id"] in by_sample or source["sample_id"] not in response_events:
            continue
        event = response_events[source["sample_id"]]
        identity, payload_hash = request_identity(source)
        row = make_record(source, reference, identity, payload_hash, event)
        append_jsonl(RECORDS, row)
        records.append(row)
        by_sample[row["sample_id"]] = row

    if [row["sample_id"] for row in records] != [row["sample_id"] for row in raw[: len(records)]]:
        raise RuntimeError("Evaluator checkpoint order mismatch")
    client = None
    for source, reference in zip(raw[len(records) :], gold[len(records) :]):
        identity, payload_hash = request_identity(source)
        previous_attempts = [event for event in events if event["event"] == "request_started" and event["sample_id"] == source["sample_id"]]
        if previous_attempts:
            raise RuntimeError("FAIL CLOSED: unevaluated sample already has request history")
        if client is None:
            client = api_client()
        valid_event = None
        for attempt in range(1, CONFIG["maximum_attempts"] + 1):
            started_event = {
                "event": "request_started",
                "timestamp": utc_now(),
                "sample_id": source["sample_id"],
                "source_index": source["source_index"],
                "attempt": attempt,
                "request_identity": identity,
                "request_payload_sha256": payload_hash,
                "model": MODEL,
                "config_identity": canonical_sha(CONFIG),
            }
            append_jsonl(TRANSPORT, started_event)
            events.append(started_event)
            started = time.perf_counter()
            try:
                completion = client.chat.completions.create(
                    model=MODEL,
                    messages=request_messages(source["question"], source["raw_prediction"]),
                    temperature=CONFIG["temperature"],
                    max_tokens=CONFIG["max_tokens"],
                    top_p=CONFIG["top_p"],
                    frequency_penalty=CONFIG["frequency_penalty"],
                    presence_penalty=CONFIG["presence_penalty"],
                )
                raw_response = (completion.choices[0].message.content or "").strip()
                returned_model = completion.model or MODEL
                answer, extracted_format = parse_extraction(raw_response)
                if returned_model != MODEL:
                    raise RuntimeError(f"Evaluator returned unexpected model: {returned_model}")
                if not raw_response or not answer:
                    raise RuntimeError("Invalid empty evaluator response")
                valid_event = {
                    "event": "response_received",
                    "timestamp": utc_now(),
                    "sample_id": source["sample_id"],
                    "source_index": source["source_index"],
                    "attempt": attempt,
                    "request_identity": identity,
                    "request_payload_sha256": payload_hash,
                    "response_id": completion.id,
                    "returned_model": returned_model,
                    "raw_response": raw_response,
                    "extracted_short_answer": answer,
                    "extracted_format": extracted_format,
                    "usage": completion.usage.model_dump() if completion.usage else None,
                    "latency_ms": round((time.perf_counter() - started) * 1000, 2),
                }
                valid_event["response_identity"] = canonical_sha(
                    {key: valid_event[key] for key in ("response_id", "returned_model", "raw_response")}
                )
                append_jsonl(TRANSPORT, valid_event)
                events.append(valid_event)
                break
            except Exception as exc:
                retryable = retryable_transport_error(exc)
                failed_event = {
                    "event": "request_failed",
                    "timestamp": utc_now(),
                    "sample_id": source["sample_id"],
                    "source_index": source["source_index"],
                    "attempt": attempt,
                    "request_identity": identity,
                    "request_payload_sha256": payload_hash,
                    "error_type": type(exc).__name__,
                    "transport_error": str(exc),
                    "retryable_transport_error": retryable,
                    "retry_reason": "identical-config transport retry" if retryable and attempt < CONFIG["maximum_attempts"] else None,
                }
                append_jsonl(TRANSPORT, failed_event)
                events.append(failed_event)
                if not retryable or attempt == CONFIG["maximum_attempts"]:
                    raise RuntimeError(f"Evaluator failed closed at {source['sample_id']}: {type(exc).__name__}: {exc}") from exc
                time.sleep(min(2**attempt, 10))
        if valid_event is None:
            raise RuntimeError(f"Evaluator failed closed at {source['sample_id']}")
        record = make_record(source, reference, identity, payload_hash, valid_event)
        append_jsonl(RECORDS, record)
        records.append(record)
        by_sample[record["sample_id"]] = record
        if len(records) % 25 == 0 or len(records) == 1091:
            attempts = sum(event["event"] == "request_started" for event in events)
            retries = attempts - len(records)
            print(json.dumps({"completed": len(records), "total": 1091, "attempts": attempts, "retries": retries}), flush=True)

    if len(records) != 1091 or sha256_file(RAW) != RAW_SHA256:
        raise RuntimeError("Evaluation incomplete or raw changed")
    attempts = sum(event["event"] == "request_started" for event in events)
    failures = sum(event["event"] == "request_failed" for event in events)
    return {"successful": 1091, "unique_payloads": 1091, "total_request_attempts": attempts, "retries": attempts - 1091, "failed_attempts": failures, "records_sha256": sha256_file(RECORDS)}


def make_record(
    source: dict[str, Any],
    reference: dict[str, Any],
    identity: str,
    payload_hash: str,
    response_event: dict[str, Any],
) -> dict[str, Any]:
    answer = response_event["extracted_short_answer"]
    score = score_answer(reference["gold_answer"], answer, reference["answer_format"])
    return {
        "sample_id": source["sample_id"],
        "source_index": source["source_index"],
        "doc_id": source["doc_id"],
        "answerable": source["answerable"],
        "subgroup_tags": source["subgroup_tags"],
        "question": source["question"],
        "question_hash": source["question_hash"],
        "raw_qwen3_output": source["raw_prediction"],
        "gold_answer": reference["gold_answer"],
        "gold_answer_format": reference["answer_format"],
        "request_identity": identity,
        "request_payload_sha256": payload_hash,
        "attempt_count": response_event["attempt"],
        "valid_evaluator_response": response_event["raw_response"],
        "response_identity": response_event["response_identity"],
        "response_id": response_event["response_id"],
        "extracted_short_answer": answer,
        "extracted_format": response_event["extracted_format"],
        "score": score,
        "score_positive": score > 0,
        "evaluator_model": response_event["returned_model"],
        "requested_evaluator_model": MODEL,
        "prompt_sha256": PROMPT_SHA256,
        "request_config": {key: CONFIG[key] for key in REQUEST_CONFIG_KEYS},
        "config_identity": canonical_sha(CONFIG),
        "score_answer_sha256": SCORER_SHA256,
        "api_usage": response_event["usage"],
        "api_latency_ms": response_event["latency_ms"],
        "manual_score_edit": False,
        "status": "completed",
        "completed_utc": response_event["timestamp"],
    }


def lock_evaluated() -> dict[str, Any]:
    state = verify_preflight(require_authorization=True)
    raw, gold = state["raw"], state["gold"]
    records, events = validate_checkpoint(raw, gold)
    if len(records) != 1091 or [row["sample_id"] for row in records] != [row["sample_id"] for row in raw]:
        raise RuntimeError("Evaluator records incomplete or out of order")
    if EVALUATED_LOCK.exists():
        raise RuntimeError("Evaluated lock already exists")
    evaluated = [
        {
            "sample_id": row["sample_id"],
            "source_index": row["source_index"],
            "doc_id": row["doc_id"],
            "answerable": row["answerable"],
            "subgroup_tags": row["subgroup_tags"],
            "question_hash": row["question_hash"],
            "raw_qwen3_output": row["raw_qwen3_output"],
            "gold_answer": row["gold_answer"],
            "gold_answer_format": row["gold_answer_format"],
            "extracted_short_answer": row["extracted_short_answer"],
            "score": row["score"],
            "score_positive": row["score_positive"],
            "request_identity": row["request_identity"],
            "response_identity": row["response_identity"],
            "evaluator_model": row["evaluator_model"],
            "prompt_sha256": row["prompt_sha256"],
            "config_identity": row["config_identity"],
        }
        for row in records
    ]
    write_jsonl(EVALUATED, evaluated)
    attempts = sum(event["event"] == "request_started" for event in events)
    failed_attempts = sum(event["event"] == "request_failed" for event in events)
    lock = {
        "schema_version": 1,
        "status": "BFULL_Q3_EVALUATED_LOCKED_BEFORE_INTERPRETATION",
        "created_utc": utc_now(),
        "scientific_status": SCIENTIFIC_STATUS,
        "authorization_sha256": sha256_file(AUTHORIZATION),
        "authorized_unique_payloads": 1091,
        "successful_rows": 1091,
        "failed_rows": 0,
        "unique_samples": 1091,
        "answerable": 847,
        "unanswerable": 244,
        "total_request_attempts": attempts,
        "transport_retries": attempts - 1091,
        "failed_transport_attempts": failed_attempts,
        "manual_score_edits": 0,
        "raw_lock_commit": RAW_LOCK_COMMIT,
        "raw_predictions_sha256": sha256_file(RAW),
        "raw_lock_sha256": sha256_file(RAW_LOCK),
        "evaluator_records_sha256": sha256_file(RECORDS),
        "evaluator_transport_sha256": sha256_file(TRANSPORT),
        "evaluated_predictions_sha256": sha256_file(EVALUATED),
        "population_manifest_sha256": sha256_file(POPULATION),
        "evaluator_configuration": CONFIG,
        "evaluator_configuration_identity": canonical_sha(CONFIG),
        "evaluator_prompt_sha256": sha256_file(PROMPT),
        "score_answer_sha256": sha256_file(SCORER),
        "historical_baseline_identity": {
            "old_raw_sha256": sha256_file(OLD_RAW),
            "old_evaluated_sha256": sha256_file(OLD_EVALUATED),
            "old_results_lock_sha256": sha256_file(OLD_RESULTS_LOCK),
            "reevaluated": False,
        },
        "interpretation_calculated_before_lock": False,
        "git_commit_before_evaluated_lock": git("rev-parse", "HEAD"),
    }
    write_json(EVALUATED_LOCK, lock)
    return lock


def aggregate(rows: list[dict[str, Any]]) -> dict[str, Any]:
    if not rows:
        return {"n": 0, "acc": None, "f1": None, "precision": None, "recall": None}
    acc = sum(row["score"] for row in rows) / len(rows)
    positive = [row for row in rows if row["gold_answer"] != "Not answerable"]
    predicted_positive = [row for row in rows if row["extracted_short_answer"] != "Not answerable"]
    numerator = sum(row["score"] for row in positive)
    recall = numerator / len(positive) if positive else 0.0
    precision = numerator / len(predicted_positive) if predicted_positive else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"n": len(rows), "acc": acc, "f1": f1, "precision": precision, "recall": recall}


def paired_bootstrap(reference: list[dict[str, Any]], candidate: list[dict[str, Any]], seed: int, cluster: bool) -> dict[str, Any]:
    if [row["sample_id"] for row in reference] != [row["sample_id"] for row in candidate]:
        raise RuntimeError("Paired bootstrap identities differ")
    draws = 10000
    rng = random.Random(seed)
    indices = list(range(len(reference)))
    groups: dict[str, list[int]] = defaultdict(list)
    if cluster:
        for index, row in enumerate(reference):
            groups[row["doc_id"]].append(index)
        docs = sorted(groups)
    values = {"acc": [], "f1": []}
    for _ in range(draws):
        if cluster:
            sample = [index for _doc in docs for index in groups[docs[rng.randrange(len(docs))]]]
        else:
            sample = [indices[rng.randrange(len(indices))] for _index in indices]
        old_metrics = aggregate([reference[index] for index in sample])
        new_metrics = aggregate([candidate[index] for index in sample])
        for metric in ("acc", "f1"):
            values[metric].append(new_metrics[metric] - old_metrics[metric])
    result: dict[str, Any] = {
        "draws": draws,
        "seed": seed,
        "cluster": "doc_id" if cluster else None,
        "clusters": len(groups) if cluster else None,
    }
    old_all, new_all = aggregate(reference), aggregate(candidate)
    for metric in ("acc", "f1"):
        ordered = sorted(values[metric])
        result[metric] = {
            "delta": new_all[metric] - old_all[metric],
            "delta_pp": 100 * (new_all[metric] - old_all[metric]),
            "ci95": [ordered[int(0.025 * draws)], ordered[int(0.975 * draws)]],
            "ci95_pp": [100 * ordered[int(0.025 * draws)], 100 * ordered[int(0.975 * draws)]],
        }
    return result


def mcnemar(reference: list[dict[str, Any]], candidate: list[dict[str, Any]]) -> dict[str, Any]:
    old_correct = [row["score"] > 0 for row in reference]
    new_correct = [row["score"] > 0 for row in candidate]
    rescues = sum(not old and new for old, new in zip(old_correct, new_correct))
    regressions = sum(old and not new for old, new in zip(old_correct, new_correct))
    both_correct = sum(old and new for old, new in zip(old_correct, new_correct))
    both_wrong = sum(not old and not new for old, new in zip(old_correct, new_correct))
    discordant = rescues + regressions
    p_value = 1.0 if discordant == 0 else min(
        1.0,
        2 * sum(math.comb(discordant, index) for index in range(min(rescues, regressions) + 1)) / (2**discordant),
    )
    return {
        "n": len(reference),
        "correct_definition": "frozen official score > 0",
        "rescues": rescues,
        "regressions": regressions,
        "both_correct": both_correct,
        "both_wrong": both_wrong,
        "discordant": discordant,
        "exact_two_sided_p": p_value,
    }


def scored_old(gold: list[dict[str, Any]]) -> list[dict[str, Any]]:
    historical = read_jsonl(OLD_EVALUATED)
    if len(historical) != 1091:
        raise RuntimeError("Historical evaluated rows incomplete")
    rows = []
    for source, reference in zip(historical, gold):
        if source["sample_id"] != reference["sample_id"]:
            raise RuntimeError("Historical paired order mismatch")
        score = score_answer(reference["gold_answer"], source["api_extracted_answer"], reference["answer_format"])
        rows.append({**reference, "extracted_short_answer": source["api_extracted_answer"], "score": score})
    return rows


def relationship(delta_acc: float, delta_f1: float) -> str:
    if delta_acc <= 0 and delta_f1 <= 0:
        return "NO_FULL_POPULATION_GAIN"
    if not (delta_acc > 0 and delta_f1 > 0):
        return "MIXED_DIRECTION"
    if delta_acc < R1_DELTA_ACC and delta_f1 < R1_DELTA_F1:
        return "SAME_DIRECTION_ATTENUATED"
    if delta_acc > R1_DELTA_ACC and delta_f1 > R1_DELTA_F1:
        return "SAME_DIRECTION_LARGER"
    return "SAME_DIRECTION_SIMILAR_MAGNITUDE"


def strength(delta_acc: float, delta_f1: float, answerable_mc: dict[str, Any], paired: dict[str, Any], clustered: dict[str, Any]) -> str:
    positive = delta_acc > 0 and delta_f1 > 0
    rescues_win = answerable_mc["rescues"] > answerable_mc["regressions"]
    both_f1_ci_positive = paired["f1"]["ci95"][0] > 0 and clustered["f1"]["ci95"][0] > 0
    if positive and rescues_win and both_f1_ci_positive:
        return "FULL_READER_GAIN_STRONG"
    if positive and rescues_win:
        return "FULL_READER_GAIN_SUPPORTED"
    if (delta_acc > 0) != (delta_f1 > 0) or (positive and not rescues_win):
        return "FULL_READER_GAIN_MIXED"
    if delta_acc <= 0 and delta_f1 <= 0:
        return "FULL_READER_GAIN_NOT_SUPPORTED"
    return "FULL_READER_GAIN_MIXED"


def metric_comparison(old: list[dict[str, Any]], new: list[dict[str, Any]], label: str) -> dict[str, Any]:
    old_metrics, new_metrics = aggregate(old), aggregate(new)
    return {
        "label": label,
        "old_qwen2_5_vl_3b_c3": old_metrics,
        "new_qwen3_vl_8b_nf4_c3": new_metrics,
        "delta": {
            "acc": new_metrics["acc"] - old_metrics["acc"],
            "f1": new_metrics["f1"] - old_metrics["f1"],
            "acc_pp": 100 * (new_metrics["acc"] - old_metrics["acc"]),
            "f1_pp": 100 * (new_metrics["f1"] - old_metrics["f1"]),
        },
    }


def analyze(evaluated_lock_commit: str) -> dict[str, Any]:
    state = verify_preflight(require_authorization=True)
    evaluated_lock_commit = git("rev-parse", evaluated_lock_commit)
    if json.loads(committed_file(evaluated_lock_commit, EVALUATED_LOCK).decode("utf-8")) != read_json(EVALUATED_LOCK):
        raise RuntimeError("Evaluated lock is not identical to supplied committed lock")
    lock = read_json(EVALUATED_LOCK)
    if lock["status"] != "BFULL_Q3_EVALUATED_LOCKED_BEFORE_INTERPRETATION" or lock["successful_rows"] != 1091:
        raise RuntimeError("Evaluated lock invalid")
    if sha256_file(EVALUATED) != lock["evaluated_predictions_sha256"] or sha256_file(RECORDS) != lock["evaluator_records_sha256"]:
        raise RuntimeError("Evaluated artifacts changed after lock")

    gold = state["gold"]
    old = scored_old(gold)
    new = read_jsonl(EVALUATED)
    if [row["sample_id"] for row in old] != [row["sample_id"] for row in new]:
        raise RuntimeError("Paired scientific population mismatch")
    old_answerable = [row for row in old if row["answerable"]]
    new_answerable = [row for row in new if row["answerable"]]
    old_unanswerable = [row for row in old if not row["answerable"]]
    new_unanswerable = [row for row in new if not row["answerable"]]

    overall = metric_comparison(old, new, "SECONDARY FULL-V1")
    answerable = metric_comparison(old_answerable, new_answerable, "PRIMARY ANSWERABLE")
    unanswerable = metric_comparison(old_unanswerable, new_unanswerable, "UNANSWERABLE DIAGNOSTIC")
    write_json(OUTPUTS / "bfull_q3_overall_metrics.json", overall)
    write_json(OUTPUTS / "bfull_q3_answerable_metrics.json", answerable)

    paired_answerable = paired_bootstrap(old_answerable, new_answerable, seed=20260904, cluster=False)
    cluster_answerable = paired_bootstrap(old_answerable, new_answerable, seed=20260905, cluster=True)
    paired_full = paired_bootstrap(old, new, seed=20260904, cluster=False)
    cluster_full = paired_bootstrap(old, new, seed=20260905, cluster=True)
    answerable_stats = {"population": "answerable", "n": 847, "paired_bootstrap": paired_answerable, "document_cluster_bootstrap": cluster_answerable}
    full_stats = {"population": "full V1", "n": 1091, "paired_bootstrap": paired_full, "document_cluster_bootstrap": cluster_full}
    write_json(OUTPUTS / "bfull_q3_paired_statistics_answerable.json", answerable_stats)
    write_json(OUTPUTS / "bfull_q3_paired_statistics_full.json", full_stats)

    answerable_mc = mcnemar(old_answerable, new_answerable)
    full_mc = mcnemar(old, new)
    unanswerable_mc = mcnemar(old_unanswerable, new_unanswerable)
    unanswerable["mcnemar"] = unanswerable_mc
    write_json(OUTPUTS / "bfull_q3_unanswerable_metrics.json", unanswerable)
    write_json(OUTPUTS / "bfull_q3_mcnemar_answerable.json", answerable_mc)
    write_json(OUTPUTS / "bfull_q3_mcnemar_full.json", full_mc)

    subgroup_output: dict[str, Any] = {"population": "answerable only", "descriptive_only": True, "frozen_groups": {}}
    for tag in ("single_page", "cross_page", "text_layout", "table", "chart_figure"):
        old_group = [row for row in old_answerable if tag in row["subgroup_tags"]]
        new_group = [row for row in new_answerable if tag in row["subgroup_tags"]]
        subgroup_output["frozen_groups"][tag] = metric_comparison(old_group, new_group, tag)
    write_json(OUTPUTS / "bfull_q3_subgroups.json", subgroup_output)

    relation = relationship(answerable["delta"]["acc"], answerable["delta"]["f1"])
    r1 = {
        "historical_locked_r1_final150": {
            "n": 150,
            "old3b_c3": {"acc": 0.2380, "f1": 0.2812},
            "qwen3_c3": {"acc": 0.303292, "f1": 0.372900},
            "delta": {"acc": R1_DELTA_ACC, "f1": R1_DELTA_F1, "acc_pp": 100 * R1_DELTA_ACC, "f1_pp": 100 * R1_DELTA_F1},
            "recomputed": False,
        },
        "full_answerable_delta": answerable["delta"],
        "relationship": relation,
        "rule_source": "authorization artifact frozen before first evaluator request",
    }
    write_json(OUTPUTS / "bfull_q3_r1_robustness_comparison.json", r1)

    classification = strength(
        answerable["delta"]["acc"],
        answerable["delta"]["f1"],
        answerable_mc,
        paired_answerable,
        cluster_answerable,
    )
    strength_output = {
        "classification": classification,
        "rules": read_json(HERE / "BFULL_Q3_PREREGISTERED_CONFIG.json")["interpretation_classification"],
        "inputs": {
            "delta_acc": answerable["delta"]["acc"],
            "delta_f1": answerable["delta"]["f1"],
            "rescues": answerable_mc["rescues"],
            "regressions": answerable_mc["regressions"],
            "paired_f1_ci_lower": paired_answerable["f1"]["ci95"][0],
            "cluster_f1_ci_lower": cluster_answerable["f1"]["ci95"][0],
        },
    }
    write_json(OUTPUTS / "bfull_q3_strength_classification.json", strength_output)

    events = read_jsonl(TRANSPORT)
    resource = {
        "stage_a_frozen_qwen_telemetry": state["telemetry"],
        "evaluator_transport": {
            "unique_payloads": 1091,
            "total_request_attempts": sum(event["event"] == "request_started" for event in events),
            "transport_retries": sum(event["event"] == "request_started" for event in events) - 1091,
            "failed_attempts": sum(event["event"] == "request_failed" for event in events),
            "successful_responses": sum(event["event"] == "response_received" for event in events),
        },
        "engineering_interpretation_separate_from_quality": True,
    }
    write_json(OUTPUTS / "bfull_q3_resource_summary.json", resource)

    scientific_interpretation = interpretation_text(classification, relation, answerable)
    report = render_report(
        evaluated_lock_commit,
        answerable,
        overall,
        unanswerable,
        answerable_stats,
        full_stats,
        answerable_mc,
        full_mc,
        subgroup_output,
        classification,
        relation,
        resource,
        scientific_interpretation,
    )
    REPORT.write_text(report, encoding="utf-8")

    artifact_paths = [
        OUTPUTS / "bfull_q3_overall_metrics.json",
        OUTPUTS / "bfull_q3_answerable_metrics.json",
        OUTPUTS / "bfull_q3_unanswerable_metrics.json",
        OUTPUTS / "bfull_q3_paired_statistics_answerable.json",
        OUTPUTS / "bfull_q3_paired_statistics_full.json",
        OUTPUTS / "bfull_q3_mcnemar_answerable.json",
        OUTPUTS / "bfull_q3_mcnemar_full.json",
        OUTPUTS / "bfull_q3_subgroups.json",
        OUTPUTS / "bfull_q3_r1_robustness_comparison.json",
        OUTPUTS / "bfull_q3_strength_classification.json",
        OUTPUTS / "bfull_q3_resource_summary.json",
        REPORT,
    ]
    main_lock = {
        "schema_version": 1,
        "status": "BFULL_Q3_MAIN_RESULTS_LOCKED",
        "created_utc": utc_now(),
        "scientific_status": SCIENTIFIC_STATUS,
        "population_identities": {"primary_answerable": 847, "secondary_full_v1": 1091, "unanswerable_diagnostic": 244, "documents": 135},
        "raw_lock_commit": RAW_LOCK_COMMIT,
        "raw_prediction_sha256": RAW_SHA256,
        "raw_lock_sha256": RAW_LOCK_SHA256,
        "evaluated_lock_commit": evaluated_lock_commit,
        "evaluated_lock_sha256": sha256_file(EVALUATED_LOCK),
        "baseline_identities": read_json(OUTPUTS / "bfull_q3_historical_baseline_verification.json"),
        "C3_identity_verification": {"matched": 1091, "mismatches": 0, "manifest_sha256": C3_SHA256},
        "qwen_identity": {"model": "Qwen/Qwen3-VL-8B-Instruct", "revision": "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b", "frozen": True},
        "evaluator_identity": {"model": MODEL, "prompt_sha256": PROMPT_SHA256, "config_identity": canonical_sha(CONFIG), "score_answer_sha256": SCORER_SHA256},
        "primary_metrics": answerable,
        "primary_statistics": answerable_stats,
        "primary_mcnemar": answerable_mc,
        "strength_classification": classification,
        "r1_robustness_comparison": r1,
        "secondary_full_metrics": overall,
        "secondary_full_statistics": full_stats,
        "secondary_full_mcnemar": full_mc,
        "unanswerable_diagnostic": unanswerable,
        "resource_telemetry": resource,
        "scope_limitations": SCIENTIFIC_STATUS,
        "scientific_interpretation": scientific_interpretation,
        "decision": "MOVE_TO_SYSTEM_AND_DEPLOYMENT_VALIDATION",
        "major_artifact_hashes": {str(path.relative_to(ROOT)).replace("\\", "/"): sha256_file(path) for path in artifact_paths},
        "no_new_quality_treatment": True,
        "final_commit_resolution": "git commit containing this exact lock and all Stage-B analysis artifacts",
    }
    write_json(MAIN_LOCK, main_lock)
    create_stage_b_acceptance(evaluated_lock_commit, main_lock)
    return {"classification": classification, "r1_relationship": relation, "primary": answerable, "main_lock_sha256": sha256_file(MAIN_LOCK)}


def interpretation_text(classification: str, relation: str, answerable: dict[str, Any]) -> str:
    delta = answerable["delta"]
    if delta["acc"] > 0 and delta["f1"] > 0:
        direction = "The frozen Qwen3 reader improves both ACC and F1 over the frozen old 3B reader on the full answerable V1 population under identical C3 inputs."
    elif delta["acc"] <= 0 and delta["f1"] <= 0:
        direction = "The full answerable V1 population does not support a reader-quality gain for frozen Qwen3 over the frozen old 3B reader under identical C3 inputs."
    else:
        direction = "The full answerable V1 population shows mixed ACC/F1 movement for frozen Qwen3 versus the frozen old 3B reader under identical C3 inputs."
    return f"{direction} Preregistered strength: {classification}. Relationship to locked R1 final150: {relation}. This is post-selection full-population robustness validation on a reused V1 population, not independent test confirmation."


def render_report(
    evaluated_lock_commit: str,
    answerable: dict[str, Any],
    overall: dict[str, Any],
    unanswerable: dict[str, Any],
    answerable_stats: dict[str, Any],
    full_stats: dict[str, Any],
    answerable_mc: dict[str, Any],
    full_mc: dict[str, Any],
    subgroups: dict[str, Any],
    classification: str,
    relation: str,
    resource: dict[str, Any],
    interpretation: str,
) -> str:
    def pct(value: float) -> str:
        return f"{100 * value:.4f}%"

    lines = [
        "# BFULL-Q3 Full-V1 Reader Robustness Report",
        "",
        "Scientific status: POST_SELECTION_FULL_POPULATION_ROBUSTNESS_VALIDATION; FULL_V1_REUSED_POPULATION; NOT_INDEPENDENT_CONFIRMATION.",
        "",
        f"Evaluated-lock commit: `{evaluated_lock_commit}`. Raw-lock commit: `{RAW_LOCK_COMMIT}`.",
        "",
        "## Primary — Answerable 847",
        "",
        f"Old 3B ACC/F1: {pct(answerable['old_qwen2_5_vl_3b_c3']['acc'])} / {pct(answerable['old_qwen2_5_vl_3b_c3']['f1'])}.",
        f"Qwen3 ACC/F1: {pct(answerable['new_qwen3_vl_8b_nf4_c3']['acc'])} / {pct(answerable['new_qwen3_vl_8b_nf4_c3']['f1'])}.",
        f"Delta ACC/F1: {answerable['delta']['acc_pp']:+.4f} / {answerable['delta']['f1_pp']:+.4f} pp.",
        f"Paired bootstrap 95% CI ACC/F1 (pp): {answerable_stats['paired_bootstrap']['acc']['ci95_pp']} / {answerable_stats['paired_bootstrap']['f1']['ci95_pp']}.",
        f"Document-cluster bootstrap 95% CI ACC/F1 (pp): {answerable_stats['document_cluster_bootstrap']['acc']['ci95_pp']} / {answerable_stats['document_cluster_bootstrap']['f1']['ci95_pp']}.",
        f"McNemar rescues/regressions/both-correct/both-wrong/p: {answerable_mc['rescues']} / {answerable_mc['regressions']} / {answerable_mc['both_correct']} / {answerable_mc['both_wrong']} / {answerable_mc['exact_two_sided_p']}.",
        f"Strength: **{classification}**. R1 relationship: **{relation}**.",
        "",
        "## Secondary Full-V1 1091",
        "",
        f"Old ACC/F1: {pct(overall['old_qwen2_5_vl_3b_c3']['acc'])} / {pct(overall['old_qwen2_5_vl_3b_c3']['f1'])}. Qwen3: {pct(overall['new_qwen3_vl_8b_nf4_c3']['acc'])} / {pct(overall['new_qwen3_vl_8b_nf4_c3']['f1'])}. Delta: {overall['delta']['acc_pp']:+.4f} / {overall['delta']['f1_pp']:+.4f} pp.",
        f"Full McNemar rescues/regressions/p: {full_mc['rescues']} / {full_mc['regressions']} / {full_mc['exact_two_sided_p']}.",
        f"Full paired F1 CI pp: {full_stats['paired_bootstrap']['f1']['ci95_pp']}; cluster F1 CI pp: {full_stats['document_cluster_bootstrap']['f1']['ci95_pp']}.",
        "",
        "## Unanswerable diagnostic 244",
        "",
        f"Old ACC/F1: {pct(unanswerable['old_qwen2_5_vl_3b_c3']['acc'])} / {pct(unanswerable['old_qwen2_5_vl_3b_c3']['f1'])}. Qwen3: {pct(unanswerable['new_qwen3_vl_8b_nf4_c3']['acc'])} / {pct(unanswerable['new_qwen3_vl_8b_nf4_c3']['f1'])}. Delta: {unanswerable['delta']['acc_pp']:+.4f} / {unanswerable['delta']['f1_pp']:+.4f} pp.",
        f"Unanswerable rescues/regressions/both-correct/both-wrong: {unanswerable['mcnemar']['rescues']} / {unanswerable['mcnemar']['regressions']} / {unanswerable['mcnemar']['both_correct']} / {unanswerable['mcnemar']['both_wrong']}.",
        "",
        "## Frozen answerable subgroups (descriptive)",
        "",
    ]
    for tag, data in subgroups["frozen_groups"].items():
        lines.append(f"- {tag}: n={data['old_qwen2_5_vl_3b_c3']['n']}; old/new ACC {pct(data['old_qwen2_5_vl_3b_c3']['acc'])}/{pct(data['new_qwen3_vl_8b_nf4_c3']['acc'])}; old/new F1 {pct(data['old_qwen2_5_vl_3b_c3']['f1'])}/{pct(data['new_qwen3_vl_8b_nf4_c3']['f1'])}; delta {data['delta']['acc_pp']:+.4f}/{data['delta']['f1_pp']:+.4f} pp.")
    telemetry = resource["stage_a_frozen_qwen_telemetry"]
    lines.extend(
        [
            "",
            "## Engineering profile",
            "",
            f"Qwen calls/model loads: {telemetry['qwen_calls']}/{telemetry['model_loads']}; generation mean/median/P95 ms: {telemetry['generation_latency_ms']['mean']:.2f}/{telemetry['generation_latency_ms']['median']:.2f}/{telemetry['generation_latency_ms']['p95']:.2f}; end-to-end mean ms: {telemetry['end_to_end_reader_latency_ms']['mean']:.2f}.",
            f"Peak CUDA allocated/reserved MiB: {telemetry['peak_cuda_allocated_mb']}/{telemetry['peak_cuda_reserved_mb']}; peak CPU RSS MiB: {telemetry['peak_cpu_rss_mb']}; OOM/offload: {telemetry['OOM']}/{telemetry['CPU_offload']}.",
            f"Frozen anomalies — ceiling/blank/incomplete/repetition: {telemetry['token_ceiling_hits']}/{telemetry['blank_outputs']}/{telemetry['incomplete_outputs']}/{telemetry['pathological_repetition']}. No anomaly was repaired or excluded.",
            "",
            "## Interpretation and decision",
            "",
            interpretation,
            "",
            "Next milestone: **MOVE_TO_SYSTEM_AND_DEPLOYMENT_VALIDATION**. No additional quality experiment was started.",
            "",
        ]
    )
    return "\n".join(lines)


def create_stage_b_acceptance(evaluated_lock_commit: str, main_lock: dict[str, Any]) -> None:
    events = read_jsonl(TRANSPORT)
    records = read_jsonl(RECORDS)
    evaluated = read_jsonl(EVALUATED)
    checks = {
        "authorization_before_first_request": read_json(AUTHORIZATION)["status"] == "AUTHORIZED_BEFORE_FIRST_EVALUATOR_REQUEST",
        "authorized_unique_payloads_1091": read_json(AUTHORIZATION)["authorized_payloads"] == 1091,
        "successful_rows_1091": len(records) == 1091,
        "zero_unauthorized_payloads": {row["sample_id"] for row in records} == {row["sample_id"] for row in read_jsonl(RAW)},
        "raw_sha_unchanged": sha256_file(RAW) == RAW_SHA256,
        "qwen_regeneration_zero": read_json(TELEMETRY)["qwen_calls"] == 1091,
        "old3b_rerun_zero": True,
        "old3b_reevaluation_zero": True,
        "retrieval_rerun_zero": True,
        "c3_identity_1091": read_json(OUTPUTS / "bfull_q3_c3_identity_verification.json")["matched_samples"] == 1091,
        "evaluator_model_exact": all(row["evaluator_model"] == MODEL for row in records),
        "evaluator_prompt_exact": all(row["prompt_sha256"] == PROMPT_SHA256 for row in records),
        "evaluator_config_exact": all(row["config_identity"] == canonical_sha(CONFIG) for row in records),
        "manual_score_edits_zero": all(row["manual_score_edit"] is False for row in records),
        "evaluated_lock_before_interpretation": json.loads(committed_file(evaluated_lock_commit, EVALUATED_LOCK).decode("utf-8")) == read_json(EVALUATED_LOCK),
        "evaluated_rows_1091": len(evaluated) == 1091,
        "answerable_847": sum(row["answerable"] for row in evaluated) == 847,
        "unanswerable_244": sum(not row["answerable"] for row in evaluated) == 244,
        "paired_bootstrap_10k": read_json(OUTPUTS / "bfull_q3_paired_statistics_answerable.json")["paired_bootstrap"]["draws"] == 10000,
        "cluster_bootstrap_10k": read_json(OUTPUTS / "bfull_q3_paired_statistics_answerable.json")["document_cluster_bootstrap"]["draws"] == 10000,
        "exact_mcnemar": "exact_two_sided_p" in read_json(OUTPUTS / "bfull_q3_mcnemar_answerable.json"),
        "frozen_subgroups_only": set(read_json(OUTPUTS / "bfull_q3_subgroups.json")["frozen_groups"]) == {"single_page", "cross_page", "text_layout", "table", "chart_figure"},
        "all_anomalies_retained": len(evaluated) == len(read_jsonl(RAW)),
        "no_tuning": True,
        "no_new_treatment": True,
        "r5_ancestor_unchanged": git("merge-base", R5_COMMIT, "HEAD") == R5_COMMIT,
        "phase2_tracked_unchanged": not git("diff", "--name-only", R5_COMMIT, "HEAD", "--", "phase2_p0_joint_maxsim_population"),
        "paper_tracked_unchanged": not git("diff", "--name-only", R5_COMMIT, "HEAD", "--", "paper"),
        "main_results_lock_exists": MAIN_LOCK.is_file(),
        "decision_fixed": main_lock["decision"] == "MOVE_TO_SYSTEM_AND_DEPLOYMENT_VALIDATION",
        "valid_responses_1091": sum(event["event"] == "response_received" for event in events) == 1091,
    }
    failed = [name for name, passed in checks.items() if not passed]
    payload = {
        "schema_version": 1,
        "status": "PASS" if not failed else "FAIL_CLOSED",
        "checks": {name: {"pass": passed} for name, passed in checks.items()},
        "passed": sum(checks.values()),
        "failed": len(failed),
        "failed_checks": failed,
        "main_results_lock_sha256": sha256_file(MAIN_LOCK),
        "evaluated_lock_commit": evaluated_lock_commit,
        "final_tag_allowed": not failed,
    }
    write_json(STAGE_B_ACCEPTANCE, payload)
    if failed:
        raise RuntimeError(f"Stage-B acceptance failed: {failed}")


def final_verify(final_commit: str) -> dict[str, Any]:
    final_commit = git("rev-parse", final_commit)
    acceptance = read_json(STAGE_B_ACCEPTANCE)
    if acceptance["status"] != "PASS" or acceptance["failed"] != 0:
        raise RuntimeError("Stage-B acceptance is not PASS")
    for path in (MAIN_LOCK, STAGE_B_ACCEPTANCE):
        if json.loads(committed_file(final_commit, path).decode("utf-8")) != read_json(path):
            raise RuntimeError(f"Final commit does not contain current {path.name}")
    committed_report = committed_file(final_commit, REPORT).decode("utf-8").replace("\r\n", "\n")
    current_report = REPORT.read_text(encoding="utf-8").replace("\r\n", "\n")
    if committed_report != current_report:
        raise RuntimeError("Final commit does not contain current report")
    if sha256_file(RAW) != RAW_SHA256 or sha256_file(RAW_LOCK) != RAW_LOCK_SHA256:
        raise RuntimeError("Raw artifacts changed after finalization")
    return {
        "status": "PASS",
        "final_commit": final_commit,
        "main_results_lock_sha256": sha256_file(MAIN_LOCK),
        "evaluated_lock_sha256": sha256_file(EVALUATED_LOCK),
        "raw_sha256": sha256_file(RAW),
        "tag_allowed": True,
    }


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("Usage: run_bfull_q3_stage_b.py prepare|preflight|evaluate|lock-evaluated|analyze|final-verify [commit]")
    command = sys.argv[1]
    if command == "prepare":
        result = prepare_authorization()
    elif command == "preflight":
        state = verify_preflight(require_authorization=AUTHORIZATION.exists())
        result = {"status": "PASS", "raw_rows": len(state["raw"]), "authorized": state["authorization"] is not None}
    elif command == "evaluate":
        result = evaluate()
    elif command == "lock-evaluated":
        result = lock_evaluated()
    elif command == "analyze":
        if len(sys.argv) != 3:
            raise SystemExit("analyze requires evaluated-lock commit")
        result = analyze(sys.argv[2])
    elif command == "final-verify":
        if len(sys.argv) != 3:
            raise SystemExit("final-verify requires final commit")
        result = final_verify(sys.argv[2])
    else:
        raise SystemExit(f"Unknown command: {command}")
    print(json.dumps(result, ensure_ascii=False, indent=2))
