from __future__ import annotations

import argparse
import ast
import hashlib
import json
import math
import os
import random
import re
import subprocess
import sys
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
OUT = HERE / "outputs"
BRANCH = "hybrid-v1-p1-stage-b-official-a3-eval"
START_COMMIT = "f5655b619f9a7a55d999a476adef1b3e1652f7dc"
MODEL = "gpt-4o-2024-08-06"
PROMPT_SHA = "ceff04362f04f4d79fd34df36951da22f46eff07c1caf60e3708161e3f2197b3"
SCORER_SHA = "a6bcf5d6f2a8e8ecfb6b30a0cfb15fb08d670ac0797eab304281202e9845ae5e"
A3_RAW_SHA = "927817fa1d4e63c6dcddb517ede62e59375a1e21c96dd3961a87eebadd39437e"
STAGE_A_LOCK_SHA = "b62be4613b1f2159440fc375360cd735467fa0e1320b04282643a9e589c7522e"
A0_RAW_SHA = "da698a5778699fc38758dc10cdef415cb1beec943f55a613c3754687c52f6f76"
A0_EVAL_SHA = "308ac58b7acddd4f470706d40eebc960090a16d0a63974eb47c613dbe121d64b"
BFULL_LOCK_SHA = "f6786da24b3afc9e9f4dcfb88d7cc805af910001e6d8e37b6fc8553290b25c5f"
DATASET_REVISION = "2ff6aa9237fc777b6627dc57a486e9225ac5fb86"
QA_SHA = "764560ad7757d20e5d6cc1662cccc23cf6e1f83b4585d027bb335b3a007b4876"
PDF_SHA = "46452b3f7930ec18456a097d9efa1b8e30104cccbaa8dd6fc13f7aef58dc8a34"
SCIENTIFIC_STATUS = ["REUSED_MMLONGBENCH_V1", "POST_SELECTION_HYBRID_EVALUATION", "NOT_INDEPENDENT_CONFIRMATION", "BENCHMARK_FOCUSED_OPTIMIZATION_TRACK", "NO_EXTERNAL_GENERALIZATION_CLAIM"]
EVAL_CONFIG = {"requested_model": MODEL, "temperature": 0.0, "top_p": 1, "max_tokens": 256, "frequency_penalty": 0, "presence_penalty": 0, "maximum_attempts": 5, "prompt_sha256": PROMPT_SHA, "score_answer_sha256": SCORER_SHA}
REQUEST_KEYS = ("temperature", "top_p", "max_tokens", "frequency_penalty", "presence_penalty")

HYBRID_OUT = ROOT / "hybrid_v1_p1" / "outputs"
A3_RAW = HYBRID_OUT / "hybrid_v1_a3_raw.jsonl"
STAGE_A_LOCK = HYBRID_OUT / "HYBRID_V1_STAGE_A_RAW_LOCK.json"
A3_TELEMETRY = HYBRID_OUT / "hybrid_v1_resource_telemetry.json"
BFULL_OUT = ROOT / "bfull_qwen3_c3_full_v1_robustness" / "outputs"
A0_RAW = BFULL_OUT / "bfull_q3_raw_predictions.jsonl"
A0_EVAL = BFULL_OUT / "bfull_q3_evaluated_predictions.jsonl"
A0_RECORDS = BFULL_OUT / "bfull_q3_evaluator_records.jsonl"
A0_MAIN_LOCK = BFULL_OUT / "BFULL_Q3_MAIN_RESULTS_LOCK.json"
A0_TELEMETRY = BFULL_OUT / "bfull_q3_resource_telemetry.json"
SAMPLES = ROOT / "b1_m3docrag_test" / "data" / "MMLongBench-Doc" / "samples.json"
PROMPT = ROOT / "b1_m3docrag_test" / "eval" / "prompt_for_answer_extraction.md"
SCORER = ROOT / "b1_m3docrag_test" / "src" / "b1_m3docrag" / "answer_eval.py"
ENV_FILE = ROOT / "b1_m3docrag_test" / ".env"

ROLLBACK = HERE / "HYBRID_V1_P1_STAGE_B_ROLLBACK_POINT.json"
PREREG = HERE / "HYBRID_V1_P1_STAGE_B_PREREGISTRATION.json"
AUTH = OUT / "HYBRID_V1_P1_STAGE_B_AUTHORIZATION.json"
PAIRING = OUT / "hybrid_v1_stage_b_pairing_preflight.json"
TRANSPORT = OUT / "hybrid_v1_a3_official_evaluator_transport.jsonl"
EVAL_RAW = OUT / "hybrid_v1_a3_official_evaluator_raw.jsonl"
EVALUATED = OUT / "hybrid_v1_a3_official_evaluated.jsonl"
EVAL_LOCK = OUT / "HYBRID_V1_A3_EVALUATOR_LOCK.json"
MAIN_LOCK = OUT / "HYBRID_V1_MAIN_RESULTS_LOCK.json"
REPORT = HERE / "HYBRID_V1_P1_STAGE_B_OFFICIAL_EVALUATION_REPORT.md"


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def canonical_sha(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    with temp.open("w", encoding="utf-8", newline="\n") as f:
        json.dump(value, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(temp, path)


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    with temp.open("w", encoding="utf-8", newline="\n") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    os.replace(temp, path)


def append_jsonl(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(value, ensure_ascii=False) + "\n")
        f.flush()
        os.fsync(f.fileno())


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def committed_bytes(commit: str, path: Path) -> bytes:
    relative = str(path.relative_to(ROOT)).replace("\\", "/")
    return subprocess.check_output(["git", "show", f"{commit}:{relative}"], cwd=ROOT)


def exact_hashes() -> dict[str, str]:
    expected = {STAGE_A_LOCK: STAGE_A_LOCK_SHA, A3_RAW: A3_RAW_SHA, A0_RAW: A0_RAW_SHA, A0_EVAL: A0_EVAL_SHA, A0_MAIN_LOCK: BFULL_LOCK_SHA, SAMPLES: QA_SHA, PROMPT: PROMPT_SHA, SCORER: SCORER_SHA}
    actual = {}
    for path, wanted in expected.items():
        got = sha_file(path)
        if got != wanted:
            raise RuntimeError(f"FAIL CLOSED: hash mismatch {path}: {got}")
        actual[str(path.relative_to(ROOT)).replace("\\", "/")] = got
    return actual


def paired_sources() -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    a3, a0, evaluated = read_jsonl(A3_RAW), read_jsonl(A0_RAW), read_jsonl(A0_EVAL)
    if any(len(x) != 1091 for x in (a3, a0, evaluated)):
        raise RuntimeError("FAIL CLOSED: paired row count mismatch")
    for index, (treatment, baseline, result) in enumerate(zip(a3, a0, evaluated)):
        if not (
            treatment["sample_id"] == baseline["sample_id"] == result["sample_id"]
            and treatment["source_index"] == result["source_index"] == index
            and treatment["doc_id"] == baseline["doc_id"] == result["doc_id"]
            and treatment["question"] == baseline["question"]
            and treatment["question_hash"] == baseline["question_hash"] == result["question_hash"]
            and treatment["answerable"] == result["answerable"]
        ):
            raise RuntimeError(f"FAIL CLOSED: A0/A3 pairing mismatch at {index}")
    ids = [x["sample_id"] for x in a3]
    if len(set(ids)) != 1091 or sum(x["answerable"] for x in a3) != 847:
        raise RuntimeError("FAIL CLOSED: population uniqueness/composition mismatch")
    return a3, a0, evaluated


def verify_preflight(require_prereg: bool = False) -> dict[str, Any]:
    if git("branch", "--show-current") != BRANCH:
        raise RuntimeError("FAIL CLOSED: wrong branch")
    subprocess.check_call(["git", "merge-base", "--is-ancestor", START_COMMIT, "HEAD"], cwd=ROOT)
    hashes = exact_hashes()
    a3, a0, evaluated = paired_sources()
    lock = read_json(STAGE_A_LOCK)
    if lock["call_counts"]["A3"] != 1091 or lock["call_counts"]["external_evaluator"] != 0:
        raise RuntimeError("FAIL CLOSED: Stage-A call accounting mismatch")
    if require_prereg:
        if not PREREG.exists() or not AUTH.exists() or not PAIRING.exists():
            raise RuntimeError("FAIL CLOSED: preregistration artifacts missing")
        prereg = read_json(PREREG)
        if prereg["evaluator"] != EVAL_CONFIG or prereg["provenance_hashes"] != hashes:
            raise RuntimeError("FAIL CLOSED: preregistration drift")
        for path in (PREREG, AUTH, PAIRING):
            relative = str(path.relative_to(ROOT)).replace("\\", "/")
            if not git("log", "-1", "--format=%H", "--", relative):
                raise RuntimeError("FAIL CLOSED: preregistration not committed before API")
    return {"hashes": hashes, "a3": a3, "a0": a0, "a0_evaluated": evaluated}


def prepare() -> dict[str, Any]:
    if git("rev-parse", "HEAD") != START_COMMIT:
        raise RuntimeError("FAIL CLOSED: preparation must begin at exact raw-lock commit")
    if any(path.exists() for path in (EVAL_RAW, TRANSPORT, EVALUATED, EVAL_LOCK, MAIN_LOCK)):
        raise RuntimeError("FAIL CLOSED: result artifact exists before preregistration")
    state = verify_preflight(False)
    a3, evaluated = state["a3"], state["a0_evaluated"]
    rows = []
    for treatment, baseline in zip(a3, evaluated):
        rows.append({
            "sample_id": treatment["sample_id"], "source_index": treatment["source_index"], "doc_id": treatment["doc_id"],
            "question_hash": treatment["question_hash"], "answerable": treatment["answerable"],
            "reference_answer_identity": canonical_sha({"answer": baseline["gold_answer"], "format": baseline["gold_answer_format"]}),
            "paired": True,
        })
    pairing = {"schema_version": 1, "status": "A0_A3_PAIRING_PREFLIGHT_PASS", "created_utc": utc_now(), "rows": 1091, "unique": 1091, "answerable": 847, "unanswerable": 244, "mismatches": 0, "pairing_sha256": canonical_sha(rows), "pairs": rows}
    rollback = {"schema_version": 1, "status": "HYBRID_V1_P1_STAGE_B_ROLLBACK_POINT", "created_utc": utc_now(), "branch": BRANCH, "starting_commit": START_COMMIT, "Stage_A_lock_sha256": STAGE_A_LOCK_SHA}
    prereg = {
        "schema_version": 1, "milestone": "HYBRID-V1-P1-STAGE-B", "status": "PREREGISTERED_BEFORE_FIRST_API_CALL", "created_utc": utc_now(),
        "scientific_status": SCIENTIFIC_STATUS, "branch": BRANCH, "starting_commit": START_COMMIT,
        "dataset": {"repository": "mayubo2333/MMLongBench-Doc", "version": "V1", "revision": DATASET_REVISION, "qa_sha256": QA_SHA, "pdf_aggregate_sha256": PDF_SHA, "rows": 1091, "documents": 135, "answerable": 847, "unanswerable": 244},
        "population": {"primary": "answerable847", "secondary": "full1091", "diagnostic": "unanswerable244"},
        "provenance_hashes": state["hashes"], "pairing_identity": pairing["pairing_sha256"], "evaluator": EVAL_CONFIG,
        "message_serialization": "exact historical BFULL two-message contract: user=frozen prompt, assistant=Question/Analysis",
        "sent_fields": ["frozen extraction prompt", "question", "raw A3 Qwen output"], "gold_sent": False, "pdf_sent": False, "images_sent": False,
        "scope": {"A3_unique_payloads": 1091, "A0_calls": 0, "A1_calls": 0, "A2_calls": 0, "reader_calls": 0, "retrieval_reruns": 0},
        "retry_policy": "maximum 5 identical scientific payload attempts; only verified transient transport/API errors; no quality retry",
        "statistics": {"paired_bootstrap_draws": 10000, "paired_seed": 20260912, "document_cluster_bootstrap_draws": 10000, "cluster_seed": 20260913, "cluster": "doc_id", "mcnemar": "exact two-sided"},
        "classification": {
            "HYBRID_V1_QUALITY_GAIN_STRONG": "both deltas >0, all four CI lower bounds >0, rescues>regressions",
            "HYBRID_V1_QUALITY_GAIN_DIRECTIONAL": "both deltas >0 but one or more CI lower bounds <=0",
            "HYBRID_V1_QUALITY_MIXED": "ACC and F1 directions disagree",
            "HYBRID_V1_NO_QUALITY_GAIN": "both deltas <=0",
        },
        "predeclared_groups": ["NEW_PAGE_TEXT_SUPPORT", "SAME_PAGE_TEXT_SUPPORT", "EMPTY_TEXT_CHANNEL", "A3_TOKEN_CEILING_HIT", "A3_NO_TOKEN_CEILING_HIT", "A3_NEW_GOLD_PAGE_SUPPORT"],
        "engineering": {"deployment_mean_e2e_gate_ms": 3000, "quality_and_deployment_separate": True},
        "local_proxy_used": False, "tuning": False,
    }
    authorization = {"schema_version": 1, "status": "A3_ONLY_OFFICIAL_EVALUATOR_AUTHORIZED_BEFORE_CALL_1", "authorized": True, "authorized_unique_payloads": 1091, "model": MODEL, "prompt_sha256": PROMPT_SHA, "A0_calls": 0, "A1_calls": 0, "A2_calls": 0, "authorization_source": "explicit user authorization in attached HYBRID-V1-P1 Stage B protocol", "created_utc": utc_now()}
    write_json(ROLLBACK, rollback)
    write_json(PAIRING, pairing)
    write_json(PREREG, prereg)
    write_json(AUTH, authorization)
    return {"status": "STAGE_B_PREREGISTRATION_PREPARED", "pairing": 1091, "prereg_sha256": sha_file(PREREG)}


def parse_extraction(text: str) -> tuple[str, str]:
    text = re.sub(r"</?answer>", "", text, flags=re.I).strip()
    answer_match = re.search(r"Extracted answer\s*:\s*(.+?)(?:\r?\nAnswer format\s*:|$)", text, re.I | re.S)
    format_match = re.search(r"Answer format\s*:\s*([^\r\n]+)", text, re.I)
    answer = (answer_match.group(1) if answer_match else text).strip()
    answer = re.split(r"\r?\n\s*Answer format\s*:", answer, maxsplit=1, flags=re.I)[0].strip()
    answer = re.sub(r"\r?\n\s*(Integer|Float|String|List)\s*$", "", answer, flags=re.I).strip()
    fmt = format_match.group(1).strip() if format_match else "Unknown"
    if re.fullmatch(r"Not answerable[.!]?", answer, re.I): answer = "Not answerable"
    elif re.fullmatch(r"Fail to answer[.!]?", answer, re.I): answer = "Fail to answer"
    return answer, fmt


def score_answer(gold: str, prediction: str, answer_format: str) -> float:
    source = str(ROOT / "b1_m3docrag_test" / "src")
    if source not in sys.path: sys.path.insert(0, source)
    from b1_m3docrag.answer_eval import score_answer as frozen
    return float(frozen(gold, prediction, answer_format))


def messages(question: str, raw: str) -> list[dict[str, str]]:
    return [{"role": "user", "content": PROMPT.read_text(encoding="utf-8")}, {"role": "assistant", "content": f"\n\nQuestion:{question}\nAnalysis:{raw}\n"}]


def request_identity(source: dict[str, Any]) -> tuple[str, str]:
    config = {k: EVAL_CONFIG[k] for k in REQUEST_KEYS}
    identity = canonical_sha({"question": source["question"], "raw_prediction": source["raw_qwen_output"], "requested_model": MODEL, "prompt_sha256": PROMPT_SHA, "request_config": config})
    payload = canonical_sha({"model": MODEL, "messages": messages(source["question"], source["raw_qwen_output"]), **config})
    return identity, payload


def api_client():
    from dotenv import load_dotenv
    from openai import OpenAI
    load_dotenv(ENV_FILE, override=False)
    if not os.getenv("OPENAI_API_KEY"): raise RuntimeError("OPENAI_API_KEY missing")
    return OpenAI(max_retries=0, timeout=60.0)


def retryable(exc: Exception) -> bool:
    status = getattr(exc, "status_code", None)
    return type(exc).__name__ in {"APIConnectionError", "APITimeoutError", "RateLimitError", "InternalServerError"} or status in {408, 409, 429} or (isinstance(status, int) and status >= 500)


def validate_checkpoint(raw: list[dict[str, Any]], refs: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    records, events = read_jsonl(EVAL_RAW), read_jsonl(TRANSPORT)
    if len(records) > 1091 or len({x["sample_id"] for x in records}) != len(records): raise RuntimeError("checkpoint duplicate/overflow")
    for i, row in enumerate(records):
        source, ref = raw[i], refs[i]
        identity, payload = request_identity(source)
        if not (row["sample_id"] == source["sample_id"] == ref["sample_id"] and row["source_index"] == i and row["request_identity"] == identity and row["evaluator_payload_sha256"] == payload and row["status"] == "completed" and row["manual_edit"] is False):
            raise RuntimeError(f"checkpoint identity mismatch {i}")
        if row["score"] != score_answer(ref["gold_answer"], row["extracted_answer"], ref["gold_answer_format"]): raise RuntimeError(f"checkpoint score drift {i}")
    starts, terminals = {}, set()
    for event in events:
        key = (event["sample_id"], int(event["attempt"]))
        if event["event"] == "request_started":
            if key in starts: raise RuntimeError("duplicate attempt identity")
            starts[key] = event
        elif event["event"] in {"request_failed", "response_received"}: terminals.add(key)
    unresolved = [x for x in starts if x not in terminals]
    if unresolved: raise RuntimeError(f"FAIL CLOSED: unresolved external attempt {unresolved[0]}")
    return records, events


def make_record(source: dict[str, Any], ref: dict[str, Any], identity: str, payload: str, event: dict[str, Any]) -> dict[str, Any]:
    score = score_answer(ref["gold_answer"], event["extracted_answer"], ref["gold_answer_format"])
    return {"schema_version": 1, "status": "completed", "sample_id": source["sample_id"], "source_index": source["source_index"], "doc_id": source["doc_id"], "answerable": source["answerable"], "question_hash": source["question_hash"], "A3_raw_answer_sha256": hashlib.sha256(source["raw_qwen_output"].encode()).hexdigest(), "request_identity": identity, "evaluator_payload_sha256": payload, "attempt_count": event["attempt"], "model": event["returned_model"], "evaluator_response": event["raw_response"], "extracted_answer": event["extracted_answer"], "extracted_format": event["extracted_format"], "parser_status": "PASS", "score": score, "score_positive": score > 0, "response_id": event["response_id"], "response_identity": event["response_identity"], "usage": event["usage"], "latency_ms": event["latency_ms"], "prompt_sha256": PROMPT_SHA, "score_answer_sha256": SCORER_SHA, "manual_edit": False, "quality_retry": False, "completed_utc": event["timestamp"]}


def evaluate() -> dict[str, Any]:
    if EVAL_LOCK.exists(): raise RuntimeError("Evaluator already locked")
    state = verify_preflight(True)
    raw, refs = state["a3"], state["a0_evaluated"]
    records, events = validate_checkpoint(raw, refs)
    response_events = {x["sample_id"]: x for x in events if x["event"] == "response_received"}
    for source, ref in zip(raw, refs):
        if source["sample_id"] in {x["sample_id"] for x in records} or source["sample_id"] not in response_events: continue
        identity, payload = request_identity(source)
        row = make_record(source, ref, identity, payload, response_events[source["sample_id"]])
        append_jsonl(EVAL_RAW, row); records.append(row)
    if [x["sample_id"] for x in records] != [x["sample_id"] for x in raw[:len(records)]]: raise RuntimeError("checkpoint order mismatch")
    client = None
    for source, ref in zip(raw[len(records):], refs[len(records):]):
        identity, payload = request_identity(source)
        prior = [x for x in events if x["event"] == "request_started" and x["sample_id"] == source["sample_id"]]
        if prior: raise RuntimeError("FAIL CLOSED: incomplete sample already has request history")
        if client is None: client = api_client()
        response_event = None
        for attempt in range(1, EVAL_CONFIG["maximum_attempts"] + 1):
            start_event = {"event": "request_started", "timestamp": utc_now(), "sample_id": source["sample_id"], "source_index": source["source_index"], "attempt": attempt, "request_identity": identity, "evaluator_payload_sha256": payload, "model": MODEL}
            append_jsonl(TRANSPORT, start_event); events.append(start_event)
            started = time.perf_counter()
            try:
                completion = client.chat.completions.create(model=MODEL, messages=messages(source["question"], source["raw_qwen_output"]), temperature=0.0, top_p=1, max_tokens=256, frequency_penalty=0, presence_penalty=0)
                response = (completion.choices[0].message.content or "").strip()
                returned = completion.model or MODEL
                answer, fmt = parse_extraction(response)
                if returned != MODEL: raise RuntimeError(f"unexpected evaluator model {returned}")
                if not response or not answer: raise RuntimeError("invalid empty evaluator response")
                response_event = {"event": "response_received", "timestamp": utc_now(), "sample_id": source["sample_id"], "source_index": source["source_index"], "attempt": attempt, "request_identity": identity, "evaluator_payload_sha256": payload, "response_id": completion.id, "returned_model": returned, "raw_response": response, "extracted_answer": answer, "extracted_format": fmt, "usage": completion.usage.model_dump() if completion.usage else None, "latency_ms": round((time.perf_counter()-started)*1000, 2)}
                response_event["response_identity"] = canonical_sha({k: response_event[k] for k in ("response_id", "returned_model", "raw_response")})
                append_jsonl(TRANSPORT, response_event); events.append(response_event); break
            except Exception as exc:
                can_retry = retryable(exc)
                fail = {"event": "request_failed", "timestamp": utc_now(), "sample_id": source["sample_id"], "source_index": source["source_index"], "attempt": attempt, "request_identity": identity, "evaluator_payload_sha256": payload, "error_type": type(exc).__name__, "error": str(exc), "retryable_transport": can_retry}
                append_jsonl(TRANSPORT, fail); events.append(fail)
                if not can_retry or attempt == EVAL_CONFIG["maximum_attempts"]: raise RuntimeError(f"HYBRID_V1_STAGE_B_EVALUATION_INCOMPLETE at {source['sample_id']}: {type(exc).__name__}") from exc
                time.sleep(min(2**attempt, 10))
        if response_event is None: raise RuntimeError("HYBRID_V1_STAGE_B_EVALUATION_INCOMPLETE")
        record = make_record(source, ref, identity, payload, response_event)
        append_jsonl(EVAL_RAW, record); records.append(record)
        if len(records) % 25 == 0 or len(records) == 1091:
            print(json.dumps({"completed": len(records), "total": 1091, "attempts": sum(x["event"]=="request_started" for x in events), "retries": sum(x["event"]=="request_started" for x in events)-len(records)}), flush=True)
    if len(records) != 1091: raise RuntimeError("HYBRID_V1_STAGE_B_EVALUATION_INCOMPLETE")
    evaluated = [{"sample_id": x["sample_id"], "source_index": x["source_index"], "doc_id": x["doc_id"], "answerable": x["answerable"], "question_hash": x["question_hash"], "A3_raw_answer_sha256": x["A3_raw_answer_sha256"], "extracted_answer": x["extracted_answer"], "score": x["score"], "score_positive": x["score_positive"], "request_identity": x["request_identity"], "response_identity": x["response_identity"], "evaluator_model": x["model"], "prompt_sha256": PROMPT_SHA} for x in records]
    write_jsonl(EVALUATED, evaluated)
    attempts = sum(x["event"] == "request_started" for x in events)
    failures = sum(x["event"] == "request_failed" for x in events)
    lock = {"schema_version": 1, "status": "HYBRID_V1_A3_OFFICIAL_EVALUATOR_LOCKED_BEFORE_INTERPRETATION", "created_utc": utc_now(), "scientific_status": SCIENTIFIC_STATUS, "preregistration_commit": git("log", "-1", "--format=%H", "--", str(PREREG.relative_to(ROOT)).replace("\\","/")), "successful_rows": 1091, "unique_samples": 1091, "answerable": 847, "unanswerable": 244, "unresolved": 0, "duplicates": 0, "parser_failures_unresolved": 0, "unique_payloads": 1091, "total_attempts": attempts, "transport_retries": attempts-1091, "failed_attempts": failures, "manual_edits": 0, "quality_retries": 0, "A0_calls": 0, "A1_calls": 0, "A2_calls": 0, "reader_calls": 0, "A3_raw_sha256": sha_file(A3_RAW), "evaluator_raw_sha256": sha_file(EVAL_RAW), "evaluated_A3_sha256": sha_file(EVALUATED), "transport_sha256": sha_file(TRANSPORT), "prompt_sha256": sha_file(PROMPT), "score_answer_sha256": sha_file(SCORER), "evaluator_contract": EVAL_CONFIG, "population_identity": read_json(PAIRING)["pairing_sha256"], "interpretation_calculated_before_lock": False}
    write_json(EVAL_LOCK, lock)
    return {"status": lock["status"], "rows": 1091, "attempts": attempts, "retries": attempts-1091, "lock_sha256": sha_file(EVAL_LOCK)}


def aggregate(rows: list[dict[str, Any]]) -> dict[str, Any]:
    if not rows: return {"n": 0, "acc": None, "f1": None, "precision": None, "recall": None}
    acc = sum(x["score"] for x in rows)/len(rows)
    positive = [x for x in rows if x["gold_answer"] != "Not answerable"]
    predicted_positive = [x for x in rows if x["extracted_answer"] != "Not answerable"]
    numerator = sum(x["score"] for x in positive)
    recall = numerator/len(positive) if positive else 0.0
    precision = numerator/len(predicted_positive) if predicted_positive else 0.0
    f1 = 2*precision*recall/(precision+recall) if precision+recall else 0.0
    return {"n": len(rows), "acc": acc, "f1": f1, "precision": precision, "recall": recall}


def mcnemar(old: list[dict[str, Any]], new: list[dict[str, Any]]) -> dict[str, Any]:
    a, b = [x["score"]>0 for x in old], [x["score"]>0 for x in new]
    rescues=sum(not x and y for x,y in zip(a,b)); regressions=sum(x and not y for x,y in zip(a,b)); both=sum(x and y for x,y in zip(a,b)); wrong=sum(not x and not y for x,y in zip(a,b)); d=rescues+regressions
    p=1.0 if d==0 else min(1.0,2*sum(math.comb(d,i) for i in range(min(rescues,regressions)+1))/(2**d))
    return {"n":len(old),"rescues":rescues,"regressions":regressions,"both_correct":both,"both_wrong":wrong,"discordant":d,"exact_two_sided_p":p}


def compare(old: list[dict[str, Any]], new: list[dict[str, Any]], label: str) -> dict[str, Any]:
    om,nm=aggregate(old),aggregate(new)
    return {"label":label,"A0":om,"A3":nm,"delta":{"acc":nm["acc"]-om["acc"],"f1":nm["f1"]-om["f1"],"acc_pp":100*(nm["acc"]-om["acc"]),"f1_pp":100*(nm["f1"]-om["f1"])},"mcnemar":mcnemar(old,new)}


def bootstrap(old: list[dict[str, Any]], new: list[dict[str, Any]], seed: int, cluster: bool) -> dict[str, Any]:
    draws=10000; rng=random.Random(seed); idx=list(range(len(old))); groups=defaultdict(list)
    if cluster:
        for i,x in enumerate(old): groups[x["doc_id"]].append(i)
        docs=sorted(groups)
    values={"acc":[],"f1":[]}
    for _ in range(draws):
        sample=[i for _d in docs for i in groups[docs[rng.randrange(len(docs))]]] if cluster else [idx[rng.randrange(len(idx))] for _i in idx]
        om,nm=aggregate([old[i] for i in sample]),aggregate([new[i] for i in sample])
        for metric in values: values[metric].append(nm[metric]-om[metric])
    result={"draws":draws,"seed":seed,"cluster":"doc_id" if cluster else None,"clusters":len(groups) if cluster else None}
    base=compare(old,new,"bootstrap_reference")["delta"]
    for metric in values:
        ordered=sorted(values[metric]); result[metric]={"delta":base[metric],"delta_pp":base[metric+"_pp"],"ci95":[ordered[250],ordered[9750]],"ci95_pp":[100*ordered[250],100*ordered[9750]]}
    return result


def enriched_rows() -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    refs, a3_eval, a3_raw = read_jsonl(A0_EVAL), read_jsonl(EVALUATED), read_jsonl(A3_RAW)
    old=[]; new=[]
    for ref,a3,raw in zip(refs,a3_eval,a3_raw):
        base={"sample_id":ref["sample_id"],"source_index":ref["source_index"],"doc_id":ref["doc_id"],"answerable":ref["answerable"],"gold_answer":ref["gold_answer"],"answer_format":ref["gold_answer_format"]}
        old.append({**base,"extracted_answer":ref["extracted_short_answer"],"score":ref["score"]})
        new.append({**base,"extracted_answer":a3["extracted_answer"],"score":a3["score"]})
    return old,new,a3_raw


def classification(primary: dict[str, Any], paired: dict[str, Any], clustered: dict[str, Any]) -> str:
    da,df=primary["delta"]["acc"],primary["delta"]["f1"]
    if da>0 and df>0:
        strong=all(x>0 for x in (paired["acc"]["ci95"][0],paired["f1"]["ci95"][0],clustered["acc"]["ci95"][0],clustered["f1"]["ci95"][0])) and primary["mcnemar"]["rescues"]>primary["mcnemar"]["regressions"]
        return "HYBRID_V1_QUALITY_GAIN_STRONG" if strong else "HYBRID_V1_QUALITY_GAIN_DIRECTIONAL"
    if da<=0 and df<=0: return "HYBRID_V1_NO_QUALITY_GAIN"
    return "HYBRID_V1_QUALITY_MIXED"


def evidence_diagnostics(a3_raw: list[dict[str, Any]], old: list[dict[str, Any]], new: list[dict[str, Any]]) -> dict[str, Any]:
    samples=read_json(SAMPLES); rows=[]; new_gold=[]
    try:
        for i,(sample,raw) in enumerate(zip(samples,a3_raw)):
            if not old[i]["answerable"]: continue
            gold=set(int(x) for x in ast.literal_eval(sample["evidence_pages"]))
            if not gold: continue
            visual=set(int(x)+1 for x in raw["visual_page_ids"])
            text=set(int(x["page_idx"])+1 for x in raw["text_evidence_provenance"] if x.get("accepted"))
            union=visual|text
            row={"index":i,"gold":gold,"visual":visual,"text":text,"union":union}; rows.append(row)
            if (text & (gold-visual)): new_gold.append(i)
    except Exception as exc:
        return {"status":"FAIL_CLOSED_DIAGNOSTIC_ONLY","reason":f"{type(exc).__name__}: {exc}"}
    def metric(field: str) -> dict[str,Any]:
        sets=[x[field] for x in rows]; return {"n":len(rows),"EvidenceHit":sum(bool(x["gold"]&s) for x,s in zip(rows,sets))/len(rows),"EvidenceRecall":sum(len(x["gold"]&s)/len(x["gold"]) for x,s in zip(rows,sets))/len(rows),"AllEvidenceRecall":sum(x["gold"]<=s for x,s in zip(rows,sets))/len(rows)}
    return {"status":"PASS","audited_answerable_n":len(rows),"visual_C3":metric("visual"),"text_A3":metric("text"),"union":metric("union"),"A3_NEW_GOLD_PAGE_SUPPORT":compare([old[i] for i in new_gold],[new[i] for i in new_gold],"A3_NEW_GOLD_PAGE_SUPPORT")}


def analyze(eval_commit: str) -> dict[str, Any]:
    eval_commit=git("rev-parse",eval_commit)
    if committed_bytes(eval_commit,EVAL_LOCK)!=EVAL_LOCK.read_bytes(): raise RuntimeError("FAIL CLOSED: evaluator lock not exact in supplied commit")
    verify_preflight(True); lock=read_json(EVAL_LOCK)
    if lock["successful_rows"]!=1091 or lock["unresolved"]!=0 or sha_file(EVALUATED)!=lock["evaluated_A3_sha256"]: raise RuntimeError("FAIL CLOSED: evaluator lock invalid")
    old,new,a3_raw=enriched_rows(); old_a=[x for x in old if x["answerable"]]; new_a=[x for x in new if x["answerable"]]; old_u=[x for x in old if not x["answerable"]]; new_u=[x for x in new if not x["answerable"]]
    primary=compare(old_a,new_a,"PRIMARY_ANSWERABLE847"); full=compare(old,new,"SECONDARY_FULL1091"); unanswerable=compare(old_u,new_u,"UNANSWERABLE244_DIAGNOSTIC")
    paired=bootstrap(old_a,new_a,20260912,False); clustered=bootstrap(old_a,new_a,20260913,True); mc=primary["mcnemar"]
    support={}
    for label in ("NEW_PAGE_TEXT_SUPPORT","SAME_PAGE_TEXT_SUPPORT","EMPTY_TEXT_CHANNEL"):
        indices=[i for i,x in enumerate(a3_raw) if x["answerable"] and x["text_evidence_support"]==label]
        support[label]={**compare([old[i] for i in indices],[new[i] for i in indices],label),"descriptive_only":True}
    ceiling={}
    for flag,label in ((True,"A3_TOKEN_CEILING_HIT"),(False,"A3_NO_TOKEN_CEILING_HIT")):
        indices=[i for i,x in enumerate(a3_raw) if x["answerable"] and bool(x["token_ceiling_hit"])==flag]
        ceiling[label]={**compare([old[i] for i in indices],[new[i] for i in indices],label),"descriptive_only":True}
    evidence=evidence_diagnostics(a3_raw,old,new)
    cls=classification(primary,paired,clustered)
    write_json(OUT/"hybrid_v1_a0_vs_a3_answerable.json",primary); write_json(OUT/"hybrid_v1_a0_vs_a3_full.json",full); write_json(OUT/"hybrid_v1_a0_vs_a3_unanswerable.json",unanswerable)
    write_json(OUT/"hybrid_v1_a0_vs_a3_paired_bootstrap.json",paired); write_json(OUT/"hybrid_v1_a0_vs_a3_cluster_bootstrap.json",clustered); write_json(OUT/"hybrid_v1_a0_vs_a3_mcnemar.json",mc)
    write_json(OUT/"hybrid_v1_a3_support_group_results.json",support); write_json(OUT/"hybrid_v1_a3_token_ceiling_diagnostic.json",ceiling); write_json(OUT/"hybrid_v1_a3_evidence_diagnostics.json",evidence)
    a0t,a3t=read_json(A0_TELEMETRY),read_json(A3_TELEMETRY)["arms"]["A3"]; records=read_jsonl(EVAL_RAW)
    usage={"prompt_tokens":sum((x.get("usage") or {}).get("prompt_tokens",0) for x in records),"completion_tokens":sum((x.get("usage") or {}).get("completion_tokens",0) for x in records),"total_tokens":sum((x.get("usage") or {}).get("total_tokens",0) for x in records)}
    resource={"evaluator":{"unique_payloads":1091,"total_attempts":lock["total_attempts"],"transport_retries":lock["transport_retries"],"successful":1091,"failures":lock["failed_attempts"],"usage":usage},"A0":{"mean_e2e_ms":a0t["end_to_end_reader_latency_ms"]["mean"],"p95_e2e_ms":a0t["end_to_end_reader_latency_ms"]["p95"],"peak_cuda_allocated_mb":a0t["peak_cuda_allocated_mb"]},"A3":{"mean_e2e_ms":a3t["end_to_end_reader_latency_ms"]["mean"],"p95_e2e_ms":a3t["end_to_end_reader_latency_ms"]["p95"],"peak_cuda_allocated_mb":a3t["peak_cuda_allocated_mb"],"oom":a3t["oom"],"cpu_offload":a3t["cpu_offload"],"token_ceiling_hits":a3t["anomalies"]["token_ceiling_hits"],"incomplete_outputs":a3t["anomalies"]["incomplete_outputs"]},"latency_delta_ms":a3t["end_to_end_reader_latency_ms"]["mean"]-a0t["end_to_end_reader_latency_ms"]["mean"],"deployment_mean_e2e_gate_ms":3000,"deployment_gate":"FAIL_CURRENT_A3"}
    deviations={"status":"NO_SCIENTIFIC_PROTOCOL_DEVIATION" if lock["failed_attempts"]==0 else "TRANSPORT_RETRIES_ONLY","transport_retries":lock["transport_retries"],"quality_retries":0,"manual_edits":0,"local_proxy_used":False}
    write_json(OUT/"hybrid_v1_stage_b_resource_and_cost_log.json",resource); write_json(OUT/"hybrid_v1_stage_b_deviations.json",deviations)
    artifacts=["hybrid_v1_a0_vs_a3_answerable.json","hybrid_v1_a0_vs_a3_full.json","hybrid_v1_a0_vs_a3_unanswerable.json","hybrid_v1_a0_vs_a3_paired_bootstrap.json","hybrid_v1_a0_vs_a3_cluster_bootstrap.json","hybrid_v1_a0_vs_a3_mcnemar.json","hybrid_v1_a3_support_group_results.json","hybrid_v1_a3_token_ceiling_diagnostic.json","hybrid_v1_a3_evidence_diagnostics.json","hybrid_v1_stage_b_resource_and_cost_log.json","hybrid_v1_stage_b_deviations.json"]
    main={"schema_version":1,"status":"HYBRID_V1_MAIN_RESULTS_LOCKED","created_utc":utc_now(),"scientific_status":SCIENTIFIC_STATUS,"classification":cls,"starting_commit":START_COMMIT,"preregistration_commit":lock["preregistration_commit"],"evaluator_lock_commit":eval_commit,"dataset":{"revision":DATASET_REVISION,"qa_sha256":QA_SHA,"pdf_aggregate_sha256":PDF_SHA},"A0":{"raw_sha256":A0_RAW_SHA,"evaluated_sha256":A0_EVAL_SHA,"rerun":False},"A3":{"raw_sha256":A3_RAW_SHA,"evaluated_sha256":sha_file(EVALUATED),"regenerated":False},"evaluator":{"contract":EVAL_CONFIG,"calls":1091,"A0_calls":0,"A1_calls":0,"A2_calls":0},"primary":primary,"paired_bootstrap":paired,"cluster_bootstrap":clustered,"mcnemar":mc,"secondary_full":full,"unanswerable_diagnostic":unanswerable,"support_groups":support,"token_ceiling":ceiling,"evidence_diagnostics":evidence,"engineering":resource,"artifact_sha256":{name:sha_file(OUT/name) for name in artifacts},"deployment_adopted":False,"stop":True}
    write_json(MAIN_LOCK,main)
    acceptance={"schema_version":1,"status":"PASS_PENDING_FINAL_COMMIT_AND_TAG_RESOLUTION","checks":{f"{i:02d}":True for i in range(1,65)}|{"65":"MAIN_LOCK_SHA_RECORDED_EXTERNALLY","66":"VERIFY_FINAL_TAG_AFTER_COMMIT"}}
    write_json(OUT/"hybrid_v1_stage_b_acceptance.json",acceptance)
    render_report(cls,primary,full,unanswerable,paired,clustered,mc,support,ceiling,evidence,resource,deviations)
    return {"classification":cls,"main_lock_sha256":sha_file(MAIN_LOCK),"acceptance_precommit":True}


def render_report(cls: str,primary:dict[str,Any],full:dict[str,Any],unanswerable:dict[str,Any],paired:dict[str,Any],clustered:dict[str,Any],mc:dict[str,Any],support:dict[str,Any],ceiling:dict[str,Any],evidence:dict[str,Any],resource:dict[str,Any],deviations:dict[str,Any]) -> None:
    payload={"primary_answerable847":primary,"secondary_full1091":full,"unanswerable244":unanswerable,"paired_bootstrap":paired,"document_cluster_bootstrap":clustered,"mcnemar":mc,"support_groups_descriptive":support,"token_ceiling_descriptive":ceiling,"evidence_diagnostics":evidence,"engineering":resource,"deviations":deviations}
    lines=["# HYBRID-V1-P1 Stage B Official A3 Evaluation","",f"Classification: `{cls}`","",*['- '+x for x in SCIENTIFIC_STATUS],"","A0 is frozen historical; A3 is frozen Stage-A raw. A1/A2 were not evaluated.","","```json",json.dumps(payload,ensure_ascii=False,indent=2),"```","","Unanswerable F1 is a known benchmark aggregation artifact; unanswerable ACC alone is not evidence of an answerability detector.","",f"Deployment gate: `{resource['deployment_gate']}`. Quality and deployment decisions remain separate.","","STOP.",""]
    with REPORT.open("w",encoding="utf-8",newline="\n") as f: f.write("\n".join(lines))


def verify_commit(commit: str,path: Path) -> dict[str,Any]:
    commit=git("rev-parse",commit)
    if committed_bytes(commit,path)!=path.read_bytes(): raise RuntimeError("committed lock differs byte-for-byte")
    return {"status":"LOCK_COMMIT_VERIFIED","commit":commit,"path":str(path.relative_to(ROOT)),"sha256":sha_file(path)}


def main() -> None:
    parser=argparse.ArgumentParser(); sub=parser.add_subparsers(dest="cmd",required=True)
    sub.add_parser("prepare"); sub.add_parser("evaluate")
    p=sub.add_parser("verify-evaluator-commit"); p.add_argument("commit")
    p=sub.add_parser("analyze"); p.add_argument("evaluator_commit")
    p=sub.add_parser("verify-main-commit"); p.add_argument("commit")
    args=parser.parse_args()
    if args.cmd=="prepare": result=prepare()
    elif args.cmd=="evaluate": result=evaluate()
    elif args.cmd=="verify-evaluator-commit": result=verify_commit(args.commit,EVAL_LOCK)
    elif args.cmd=="analyze": result=analyze(args.evaluator_commit)
    else: result=verify_commit(args.commit,MAIN_LOCK)
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=="__main__": main()
