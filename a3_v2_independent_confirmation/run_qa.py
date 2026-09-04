from __future__ import annotations

import argparse
import gc
import hashlib
import json
import os
import statistics
import subprocess
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
QWEN_REVISION = "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b"
QWEN_SNAPSHOT = Path.home() / ".cache" / "huggingface" / "hub" / "models--Qwen--Qwen3-VL-8B-Instruct" / "snapshots" / QWEN_REVISION
ARMS = ["A0", "A3", "A3_V2"]


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def canonical_sha(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def append_jsonl(path: Path, row: dict) -> None:
    with path.open("a", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(row, ensure_ascii=False) + "\n")
        stream.flush()
        os.fsync(stream.fileno())


def verify() -> tuple[list[dict], list[dict]]:
    branch = subprocess.check_output(["git", "branch", "--show-current"], cwd=ROOT, text=True).strip()
    if branch != "a3-v2-independent-confirmation":
        raise RuntimeError("Wrong branch")
    result = read_json(HERE / "RETRIEVAL_RESULT_LOCK.json")
    if result["status"] != "INDEPENDENT_RETRIEVAL_GATE_PASS":
        raise RuntimeError("Retrieval gate is not PASS")
    manifest = read_json(HERE / "test_manifest.json")
    retrieval = read_jsonl(HERE / "test_retrieval_raw.jsonl")
    colpali = read_jsonl(HERE / "test_colpali_raw.jsonl")
    lock = read_json(HERE / "test_RETRIEVAL_RAW_LOCK.json")
    if len(manifest["samples"]) != 320 or len(retrieval) != 320 or len(colpali) != 320 or sha_file(HERE / "test_retrieval_raw.jsonl") != lock["raw_sha256"]:
        raise RuntimeError("Frozen TEST input failure")
    for packed, visual in zip(retrieval, colpali):
        if packed["sample_id"] != visual["sample_id"] or packed["c3_pages"] != visual["c3_pages"]:
            raise RuntimeError("Frozen ColPali/retrieval alignment failure")
        packed["c3_image_paths"] = visual["c3_image_paths"]
        packed["c3_image_sha256"] = visual["c3_image_sha256"]
    if not QWEN_SNAPSHOT.is_dir():
        raise RuntimeError("Missing pinned Qwen snapshot")
    return manifest["samples"], retrieval


def messages(arm: str, question: str, images: list[Any], evidence: list[dict]) -> list[dict]:
    content: list[dict] = []
    for rank, image in enumerate(images, 1):
        content += [{"type": "text", "text": f"Retrieved page rank {rank}:"}, {"type": "image", "image": image}]
    if arm != "A0":
        for rank, item in enumerate(evidence, 1):
            identity = f"chunk {item['chunk_id']}" if arm == "A3" else f"span {item['span_id']}"
            content.append({"type": "text", "text": f"[Text evidence T{rank} | PDF page {item['display_page']} | {identity}]\n{item['text']}"})
        if not evidence:
            content.append({"type": "text", "text": "[NO_NATIVE_TEXT]"})
    content.append({"type": "text", "text": "Answer the question briefly using only the retrieved pages. If the answer is absent, say Not answerable.\nQuestion: " + question})
    return [{"role": "user", "content": content}]


def repeated(value: str) -> bool:
    tokens = value.casefold().split()
    windows = Counter(tuple(tokens[i:i + 4]) for i in range(max(0, len(tokens) - 3)))
    return len(tokens) >= 12 and bool(windows) and max(windows.values()) >= 3


def generate(arm: str) -> None:
    samples, retrieval = verify()
    for prior in ARMS[:ARMS.index(arm)]:
        if len(read_jsonl(HERE / f"qa_{prior.lower()}_raw.jsonl")) != 320:
            raise RuntimeError(f"Arm order failure: {prior}")
    raw_path = HERE / f"qa_{arm.lower()}_raw.jsonl"
    run_path = HERE / f"qa_{arm.lower()}_runs.jsonl"
    existing = read_jsonl(raw_path)
    if len(existing) > 320:
        raise RuntimeError("Checkpoint too long")
    for old, sample, retrieval_row in zip(existing, samples, retrieval):
        if old["sample_id"] != sample["sample_id"] or old["input_identity"] != input_identity(arm, sample, retrieval_row):
            raise RuntimeError("Checkpoint identity failure")

    sys.path.insert(0, str(ROOT / "hybrid_v1_p1"))
    from run_hybrid_v1_p1 import HybridQwenReader
    cfg = {"reader": {"snapshot_path": str(QWEN_SNAPSHOT), "device_map": "auto", "attn_implementation": "sdpa",
                      "processor": {"min_pixels": 200704, "max_pixels": 401408}, "max_new_tokens": 64,
                      "quantization": {"load_in_4bit": True, "bnb_4bit_quant_type": "nf4",
                                       "bnb_4bit_use_double_quant": True, "bnb_4bit_compute_dtype": "bfloat16"}}}
    reader = HybridQwenReader(cfg)
    append_jsonl(run_path, {"event": "model_loaded", "arm": arm, "utc": now(), "existing": len(existing),
                            "load": reader.load_telemetry, "environment": reader.environment})
    completed = len(existing)
    for sample, retrieval_row in zip(samples[completed:], retrieval[completed:]):
        identity = input_identity(arm, sample, retrieval_row)
        evidence = [] if arm == "A0" else retrieval_row["arms"]["D0_A3_FROZEN" if arm == "A3" else "D3_SPAN_CE"]["accepted"]
        paths = retrieval_row["c3_image_paths"]
        started = time.perf_counter()
        try:
            prediction, telemetry = answer(reader, arm, sample["question"], paths, evidence)
        except Exception as exc:
            append_jsonl(run_path, {"event": "call_failed", "arm": arm, "sample_id": sample["sample_id"],
                                    "input_identity": identity, "error": f"{type(exc).__name__}: {exc}", "utc": now()})
            raise
        row = {"status": "completed", "sample_id": sample["sample_id"], "doc_id": sample["doc_id"],
               "question_sha256": sample["question_sha256"], "arm": arm, "input_identity": identity,
               "visual_pages": retrieval_row["c3_pages"], "visual_image_sha256": retrieval_row["c3_image_sha256"],
               "text_content_tokens": 0 if arm == "A0" else retrieval_row["arms"]["D0_A3_FROZEN" if arm == "A3" else "D3_SPAN_CE"]["retained_qwen_content_tokens"],
               "text_provenance": [{k: v for k, v in item.items() if k not in {"text", "raw_source_text"}} for item in evidence],
               "raw_qwen_output": prediction, **telemetry, "end_to_end_ms": round((time.perf_counter() - started) * 1000, 2),
               "blank": not prediction.strip(), "token_ceiling_hit": telemetry["generation_tokens"] >= 64,
               "pathological_repetition": repeated(prediction), "oom": False, "cpu_offload": reader.cpu_offload,
               "calls_for_sample": 1, "quality_retry": False, "completed_utc": now()}
        append_jsonl(raw_path, row)
        completed += 1
        if completed % 10 == 0 or completed == 320:
            print(json.dumps({"arm": arm, "completed": completed, "total": 320, "last_ms": row["end_to_end_ms"]}), flush=True)
    lock = {"status": f"QA_{arm}_RAW_COMPLETE_NO_GOLD", "arm": arm, "rows": completed, "raw_sha256": sha_file(raw_path),
            "retrieval_raw_sha256": sha_file(HERE / "test_retrieval_raw.jsonl"), "Qwen_calls": completed,
            "external_calls": 0, "gold_loaded": False, "mean_generation_ms": statistics.fmean(x["latency_ms"] for x in read_jsonl(raw_path)),
            "created_utc": now()}
    (HERE / f"QA_{arm}_RAW_LOCK.json").write_text(json.dumps(lock, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(lock, indent=2))


def input_identity(arm: str, sample: dict, retrieval: dict) -> str:
    key = None if arm == "A0" else ("D0_A3_FROZEN" if arm == "A3" else "D3_SPAN_CE")
    return canonical_sha({"arm": arm, "sample_id": sample["sample_id"], "question_sha256": sample["question_sha256"],
                          "c3_image_sha256": retrieval["c3_image_sha256"],
                          "packed_content_sha256": None if key is None else retrieval["arms"][key]["packed_content_sha256"],
                          "reader_revision": QWEN_REVISION, "max_new_tokens": 64})


def answer(reader, arm: str, question: str, paths: list[str], evidence: list[dict]) -> tuple[str, dict]:
    from PIL import Image
    torch = reader.torch
    images = [Image.open(path).convert("RGB") for path in paths]
    try:
        inputs = reader.processor.apply_chat_template(messages(arm, question, images, evidence), tokenize=True,
                                                       add_generation_prompt=True, return_dict=True, return_tensors="pt")
        inputs.pop("token_type_ids", None)
        input_tokens = int(inputs["input_ids"].shape[-1])
        inputs = inputs.to(next(reader.model.parameters()).device)
        torch.cuda.empty_cache(); torch.cuda.reset_peak_memory_stats()
        started = time.perf_counter()
        with torch.inference_mode():
            generated = reader.model.generate(**inputs, max_new_tokens=64, do_sample=False)
        latency = (time.perf_counter() - started) * 1000
        trimmed = [out[len(inp):] for inp, out in zip(inputs.input_ids, generated)]
        prediction = reader.processor.batch_decode(trimmed, skip_special_tokens=True, clean_up_tokenization_spaces=False)[0].strip()
        telemetry = {"generation_tokens": int(trimmed[0].numel()), "input_tokens": input_tokens,
                     "latency_ms": round(latency, 2), "peak_cuda_allocated_mb": round(torch.cuda.max_memory_allocated()/1024**2, 2),
                     "peak_cuda_reserved_mb": round(torch.cuda.max_memory_reserved()/1024**2, 2)}
        del inputs, generated, trimmed
        gc.collect(); torch.cuda.empty_cache()
        return prediction, telemetry
    finally:
        for image in images:
            image.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("arm", choices=ARMS)
    generate(parser.parse_args().arm)
