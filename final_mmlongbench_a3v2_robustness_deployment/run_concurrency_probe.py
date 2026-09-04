from __future__ import annotations

import concurrent.futures
import gc
import hashlib
import json
import os
import statistics
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any

import psutil


sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
BRANCH = "final-mmlongbench-a3v2-robustness-deployment"
CONFIG = HERE / "CONCURRENCY_PROBE_CONFIG.json"
SUBSET = HERE / "hardware_benchmark_100.json"
RETRIEVAL = HERE / "A3_V2_FULL1091_RETRIEVAL_RAW.jsonl"
C3 = ROOT / "bfull_c3_full_v1" / "outputs" / "bfull_c3_page_inputs.jsonl"
OUTPUT = HERE / "CONCURRENCY_PROBE.json"
QWEN_SNAPSHOT = (
    Path.home()
    / ".cache"
    / "huggingface"
    / "hub"
    / "models--Qwen--Qwen3-VL-8B-Instruct"
    / "snapshots"
    / "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b"
)


def require(value: bool, message: str) -> None:
    if not value:
        raise RuntimeError(message)


def sha_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def text_sha(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    with path.open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def write_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def verify_committed_json(path: Path) -> str:
    relative = path.relative_to(ROOT).as_posix()
    commit = subprocess.check_output(["git", "log", "-1", "--format=%H", "--", relative], cwd=ROOT, text=True).strip()
    blob = subprocess.check_output(["git", "show", f"{commit}:{relative}"], cwd=ROOT)
    require(json.loads(blob.decode("utf-8")) == read_json(path), f"Committed JSON drift: {relative}")
    return commit


def main() -> None:
    require(subprocess.check_output(["git", "branch", "--show-current"], cwd=ROOT, text=True).strip() == BRANCH, "Wrong branch")
    require(not OUTPUT.exists(), "Concurrency probe already finalized")
    config = read_json(CONFIG)
    require(config["runner_sha256"] == sha_file(Path(__file__)), "Runner drift")
    verify_committed_json(CONFIG)
    verify_committed_json(SUBSET)
    require(QWEN_SNAPSHOT.is_dir(), "Pinned Qwen snapshot unavailable")

    ids = [row["sample_id"] for row in read_json(SUBSET)["rows"][: config["maximum_requests"]]]
    c3 = {row["sample_id"]: row for row in read_jsonl(C3) if row["sample_id"] in ids}
    retrieval = {row["sample_id"]: row for row in read_jsonl(RETRIEVAL) if row["sample_id"] in ids}
    require(len(ids) == len(c3) == len(retrieval) == config["maximum_requests"], "Probe input mismatch")

    sys.path.insert(0, str(ROOT / "hybrid_v1_p1"))
    from run_hybrid_v1_p1 import HybridQwenReader
    sys.path.insert(0, str(ROOT / "a3_v2_independent_confirmation"))
    import run_qa as frozen_qa
    from PIL import Image

    reader_cfg = {
        "reader": {
            "snapshot_path": str(QWEN_SNAPSHOT),
            "device_map": "auto",
            "attn_implementation": "sdpa",
            "processor": {"min_pixels": 200704, "max_pixels": 401408},
            "max_new_tokens": 64,
            "quantization": {
                "load_in_4bit": True,
                "bnb_4bit_quant_type": "nf4",
                "bnb_4bit_use_double_quant": True,
                "bnb_4bit_compute_dtype": "bfloat16",
            },
        }
    }
    reader = HybridQwenReader(reader_cfg)
    require(not reader.cpu_offload, "Unexpected Qwen CPU offload")
    torch = reader.torch
    process = psutil.Process(os.getpid())
    barrier: threading.Barrier | None = None

    def answer_one(sample_id: str) -> dict[str, Any]:
        nonlocal barrier
        row = c3[sample_id]
        evidence = retrieval[sample_id]["arms"]["A3_V2"]["accepted"]
        images = [Image.open(path).convert("RGB") for path in row["ordered_png_paths"]]
        try:
            inputs = reader.processor.apply_chat_template(
                frozen_qa.messages("A3_V2", row["question"], images, evidence),
                tokenize=True,
                add_generation_prompt=True,
                return_dict=True,
                return_tensors="pt",
            )
            inputs.pop("token_type_ids", None)
            inputs = inputs.to(next(reader.model.parameters()).device)
            require(barrier is not None, "Barrier missing")
            barrier.wait(timeout=120)
            started = time.perf_counter()
            with torch.inference_mode():
                generated = reader.model.generate(**inputs, max_new_tokens=64, do_sample=False)
            torch.cuda.synchronize()
            latency_ms = (time.perf_counter() - started) * 1000
            trimmed = [output[len(input_ids):] for input_ids, output in zip(inputs.input_ids, generated)]
            prediction = reader.processor.batch_decode(
                trimmed, skip_special_tokens=True, clean_up_tokenization_spaces=False
            )[0].strip()
            result = {
                "sample_id": sample_id,
                "latency_ms": latency_ms,
                "generated_tokens": int(trimmed[0].numel()),
                "output_sha256": text_sha(prediction),
                "failure": False,
                "oom": False,
            }
            del inputs, generated, trimmed
            return result
        except Exception as exc:
            return {
                "sample_id": sample_id,
                "failure": True,
                "oom": "out of memory" in str(exc).casefold() or type(exc).__name__ == "OutOfMemoryError",
                "error": f"{type(exc).__name__}: {exc}",
            }
        finally:
            for image in images:
                image.close()

    pairs: list[dict[str, Any]] = []
    status = "CONCURRENCY_2_SUPPORTED_FOR_PROBE"
    completed_requests = 0
    for pair_index in range(0, len(ids), 2):
        pair_ids = ids[pair_index : pair_index + 2]
        barrier = threading.Barrier(2)
        torch.cuda.empty_cache()
        torch.cuda.synchronize()
        torch.cuda.reset_peak_memory_stats()
        pair_started = time.perf_counter()
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(answer_one, sample_id) for sample_id in pair_ids]
            results = [future.result() for future in futures]
        pair_ms = (time.perf_counter() - pair_started) * 1000
        failed = [row for row in results if row["failure"]]
        pair = {
            "pair_index": pair_index // 2,
            "sample_ids": pair_ids,
            "results": results,
            "pair_wall_ms": pair_ms,
            "cuda_peak_allocated_mb": torch.cuda.max_memory_allocated() / 1024**2,
            "cuda_peak_reserved_mb": torch.cuda.max_memory_reserved() / 1024**2,
            "cuda_allocated_after_mb": torch.cuda.memory_allocated() / 1024**2,
            "cuda_reserved_after_mb": torch.cuda.memory_reserved() / 1024**2,
            "cpu_rss_after_mb": process.memory_info().rss / 1024**2,
        }
        pairs.append(pair)
        completed_requests += sum(not row["failure"] for row in results)
        print(json.dumps({"pair": pair["pair_index"], "completed": completed_requests, "failed": len(failed), "pair_ms": round(pair_ms, 2)}), flush=True)
        if failed:
            status = "CONCURRENCY_2_UNSUPPORTED"
            break
        gc.collect()
        torch.cuda.empty_cache()

    successful = [row for pair in pairs for row in pair["results"] if not row["failure"]]
    failed = [row for pair in pairs for row in pair["results"] if row["failure"]]
    write_json(
        OUTPUT,
        {
            "schema_version": 1,
            "status": status,
            "purpose": "ENGINEERING_ONLY_NO_QUALITY_EVALUATION",
            "concurrency": 2,
            "maximum_requests": config["maximum_requests"],
            "attempted_requests": sum(len(pair["results"]) for pair in pairs),
            "successful_requests": len(successful),
            "failed_requests": len(failed),
            "oom_failures": sum(row["oom"] for row in failed),
            "model_load": reader.load_telemetry,
            "latency_ms": None
            if not successful
            else {
                "request_mean": statistics.fmean(row["latency_ms"] for row in successful),
                "request_median": statistics.median(row["latency_ms"] for row in successful),
                "pair_wall_mean": statistics.fmean(pair["pair_wall_ms"] for pair in pairs),
            },
            "memory": {
                "peak_cuda_allocated_mb": max(pair["cuda_peak_allocated_mb"] for pair in pairs),
                "peak_cuda_reserved_mb": max(pair["cuda_peak_reserved_mb"] for pair in pairs),
                "max_cuda_allocated_after_mb": max(pair["cuda_allocated_after_mb"] for pair in pairs),
                "max_cuda_reserved_after_mb": max(pair["cuda_reserved_after_mb"] for pair in pairs),
                "max_cpu_rss_after_mb": max(pair["cpu_rss_after_mb"] for pair in pairs),
            },
            "pairs": pairs,
            "offload": False,
            "retry_count": 0,
            "gold_loaded": False,
            "external_calls": 0,
            "quality_evaluated": False,
            "stop_on_first_failure": True,
        },
    )
    print(json.dumps(read_json(OUTPUT), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
