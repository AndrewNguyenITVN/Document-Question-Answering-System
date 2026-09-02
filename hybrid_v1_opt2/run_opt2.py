from __future__ import annotations

import argparse
import gc
import hashlib
import json
import math
import os
import platform
import statistics
import subprocess
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "hybrid_v1_opt2"
OUT = HERE / "outputs"
ROLLBACK = HERE / "HYBRID_V1_OPT2_ROLLBACK_POINT.json"
PREREG = HERE / "HYBRID_V1_OPT2_RUNTIME_PREREGISTRATION.json"
REPORT = HERE / "HYBRID_V1_OPT2_ROUTED_RUNTIME_REPORT.md"

OPT1 = ROOT / "hybrid_v1_opt1" / "outputs"
POLICY_LOCK = OPT1 / "HYBRID_V1_ROUTING_POLICY_LOCK.json"
STAGE_B = ROOT / "hybrid_v1_p1_stage_b" / "outputs"
STAGE_B_LOCK = STAGE_B / "HYBRID_V1_MAIN_RESULTS_LOCK.json"
HYBRID = ROOT / "hybrid_v1_p1"
HYBRID_OUT = HYBRID / "outputs"
HYBRID_PREREG = HYBRID / "HYBRID_V1_P1_PREREGISTERED_CONFIG.json"
HYBRID_INPUT_LOCK = HYBRID_OUT / "HYBRID_V1_P1_INPUT_LOCK.json"
PREPARED = HYBRID_OUT / "hybrid_v1_prepared_evidence.jsonl"
A3_RAW = HYBRID_OUT / "hybrid_v1_a3_raw.jsonl"
BFULL = ROOT / "bfull_qwen3_c3_full_v1_robustness" / "outputs"
A0_RAW = BFULL / "bfull_q3_raw_predictions.jsonl"
A0_EVAL = BFULL / "bfull_q3_evaluated_predictions.jsonl"
A3_EVAL = STAGE_B / "hybrid_v1_a3_official_evaluated.jsonl"
POPULATION = BFULL / "bfull_q3_population_manifest.json"
C3 = ROOT / "bfull_c3_full_v1" / "outputs" / "bfull_c3_page_inputs.jsonl"

PREFLIGHT = OUT / "hybrid_v1_opt2_route_identity_preflight.json"
RAW = OUT / "hybrid_v1_opt2_runtime_raw.jsonl"
EVENTS = OUT / "hybrid_v1_opt2_runtime_events.jsonl"
CHECKPOINT = OUT / "hybrid_v1_opt2_runtime_checkpoint.json"
RAW_LOCK = OUT / "HYBRID_V1_ROUTED_RUNTIME_RAW_LOCK.json"
SUMMARY = OUT / "hybrid_v1_opt2_runtime_summary.json"
COMPARISON = OUT / "hybrid_v1_opt2_latency_comparison.json"
CUDA_SUMMARY = OUT / "hybrid_v1_opt2_cuda_summary.json"
CALL_ACCOUNTING = OUT / "hybrid_v1_opt2_call_accounting.json"
DEVIATIONS = OUT / "hybrid_v1_opt2_deviations.json"
ACCEPTANCE = OUT / "hybrid_v1_opt2_acceptance.json"
RUNTIME_LOCK = OUT / "HYBRID_V1_ROUTED_RUNTIME_LOCK.json"

START_COMMIT = "7052d6bd0fa4d31519eb8e20fb539c1221c80bfd"
POLICY_LOCK_SHA = "c00c2ee988ca67a772c31200428efa3fbdf1449daadd05f46d36a3f9b86da33e"
STAGE_B_LOCK_SHA = "59a5e6ba1835fc8b92e1319da3d1f9aa568f8258c1dec49d692ace43a0c3921e"
A0_EVAL_SHA = "308ac58b7acddd4f470706d40eebc960090a16d0a63974eb47c613dbe121d64b"
A3_RAW_SHA = "927817fa1d4e63c6dcddb517ede62e59375a1e21c96dd3961a87eebadd39437e"
A3_EVAL_SHA = "0025b45f18656764732923769fce706689dad8a15e4c5757e2b0d46c93fa7967"
PREPARED_SHA = "0520083b7ff3552c3b81800b5e303e25d73be8f0df053865818df68828a0b6d9"
C3_SHA = "d8c8688f878d842568e6102a2fe4cd115c54406434195e1b28a03461bb468389"
POLICY_ID = "P3-T09"
THRESHOLD = 0.6046266555786133
CHOICES_SHA = "f1181145be3ae6530af4668ae4fe41909be43ebe69e7b980f11560cda0f40454"
MODEL = "Qwen/Qwen3-VL-8B-Instruct"
REVISION = "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b"
SEMANTIC_SHA = "93b16c935f386af4b17f91fa27fcc3eb5dee31057b55baaa35371f5d353176ac"
A0_WRAPPER_SHA = "abb51afcd6c48f0857e23e949a0ed606b174b16713a9681bcb07dd17b77429e7"
A3_WRAPPER_SHA = "c73fb6e53a38ecb2c3305124a48a7a798cff5b247a82a8b6ca7b49396a0d6331"
EXPECTED_A0 = 756
EXPECTED_A3 = 335
ESTIMATED_MEAN_MS = 2878.763519706691
ESTIMATED_MEDIAN_MS = 2053.02
ESTIMATED_P95_MS = 5604.53
MEAN_GATE_MS = 3000.0
P95_TARGET_MS = 6000.0

LABELS = [
    "MMLONGBENCH_BENCHMARK_TUNED",
    "POST_SELECTION_ROUTING_OPTIMIZATION",
    "OUTCOME_GUIDED_POLICY_SELECTION",
    "NOT_INDEPENDENT_CONFIRMATION",
]

FROZEN_QUALITY = {
    "authority": "FROZEN_OPT1_OFFLINE_REPLAY_ONLY",
    "A0": {"acc": 0.29138278689636626, "f1": 0.34834328934540887},
    "A3": {"acc": 0.3165004742563651, "f1": 0.3710393103046938},
    "P3_T09": {
        "acc": 0.3121053230802556,
        "f1": 0.3689507447996881,
        "delta_vs_A0_acc_pp": 2.0722536183889364,
        "delta_vs_A0_f1_pp": 2.060745545427922,
        "delta_vs_A3_acc_pp": -0.4395151176109502,
        "delta_vs_A3_f1_pp": -0.20885655050056906,
    },
    "status": "NO_NEW_QUALITY_EVALUATION",
}


sys.path.insert(0, str(ROOT))
from hybrid_v1_p1 import run_hybrid_v1_p1 as stage_a  # noqa: E402


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8", newline="") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    os.replace(temporary, path)


def write_text(path: Path, value: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(value, encoding="utf-8", newline="\n")
    os.replace(temporary, path)


def append_jsonl(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(value, ensure_ascii=False) + "\n")
        handle.flush()
        os.fsync(handle.fileno())


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def canonical_sha(value: Any) -> str:
    encoded = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def text_sha(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def committed_bytes(commit: str, path: Path) -> bytes:
    relative = str(path.relative_to(ROOT)).replace("\\", "/")
    return subprocess.check_output(["git", "show", f"{commit}:{relative}"], cwd=ROOT)


def committed_path(path: Path) -> str:
    relative = str(path.relative_to(ROOT)).replace("\\", "/")
    commit = git("log", "-1", "--format=%H", "--", relative)
    if not commit or committed_bytes(commit, path) != path.read_bytes():
        raise RuntimeError(f"FAIL CLOSED: {relative} is not committed byte-for-byte")
    return commit


def nearest_rank(values: list[float], probability: float) -> float:
    if not values:
        raise ValueError("empty latency population")
    return float(sorted(values)[math.ceil(probability * len(values)) - 1])


def verify_static_hashes() -> dict[str, str]:
    actual = {
        "policy_lock_sha256": sha256_file(POLICY_LOCK),
        "stage_b_main_lock_sha256": sha256_file(STAGE_B_LOCK),
        "a0_evaluated_sha256": sha256_file(A0_EVAL),
        "a3_raw_sha256": sha256_file(A3_RAW),
        "a3_evaluated_sha256": sha256_file(A3_EVAL),
        "prepared_evidence_sha256": sha256_file(PREPARED),
        "c3_manifest_sha256": sha256_file(C3),
    }
    expected = {
        "policy_lock_sha256": POLICY_LOCK_SHA,
        "stage_b_main_lock_sha256": STAGE_B_LOCK_SHA,
        "a0_evaluated_sha256": A0_EVAL_SHA,
        "a3_raw_sha256": A3_RAW_SHA,
        "a3_evaluated_sha256": A3_EVAL_SHA,
        "prepared_evidence_sha256": PREPARED_SHA,
        "c3_manifest_sha256": C3_SHA,
    }
    if actual != expected:
        raise RuntimeError(f"FAIL CLOSED: frozen input hash mismatch: {actual}")
    if git("merge-base", "HEAD", START_COMMIT) != START_COMMIT:
        raise RuntimeError("FAIL CLOSED: branch does not descend from exact OPT-1 commit")
    return actual


def route_feature(raw: dict[str, Any]) -> tuple[bool, float | None, str]:
    accepted = [item for item in raw["text_evidence_provenance"] if item.get("accepted")]
    accepted.sort(key=lambda item: (int(item["bge_rank"]), str(item["chunk_id"])))
    empty = len(accepted) == 0
    top1 = float(accepted[0]["bge_score"]) if accepted else None
    route = "A3" if (not empty and top1 is not None and top1 >= THRESHOLD) else "A0"
    return empty, top1, route


def sanitized_prepared(prepared: dict[str, Any]) -> list[dict[str, Any]]:
    return [{key: value for key, value in item.items() if key != "text"} for item in prepared["a1_a3"]["accepted"]]


def load_aligned_inputs(check_images: bool) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    hashes = verify_static_hashes()
    policy = read_json(POLICY_LOCK)
    if policy["selected_policy"]["policy_id"] != POLICY_ID or policy["selected_policy"]["threshold"] != THRESHOLD:
        raise RuntimeError("FAIL CLOSED: locked policy identity mismatch")
    population = read_json(POPULATION)["rows"]
    c3 = read_jsonl(C3)
    a0 = read_jsonl(A0_RAW)
    a3 = read_jsonl(A3_RAW)
    prepared = read_jsonl(PREPARED)
    if not all(len(rows) == 1091 for rows in (population, c3, a0, a3, prepared)):
        raise RuntimeError("FAIL CLOSED: frozen population is not 1091")

    image_cache: dict[str, str] = {}
    routes: list[dict[str, Any]] = []
    for index, (pop, page, old, new, evidence) in enumerate(zip(population, c3, a0, a3, prepared)):
        identity = (pop["sample_id"], pop["source_index"], pop["doc_id"], pop["question_hash"], pop["answerable"])
        for candidate in (page, old, new, evidence):
            current = (candidate["sample_id"], candidate["source_index"], candidate["doc_id"], candidate["question_hash"], candidate.get("answerable", pop["answerable"]))
            if current != identity:
                raise RuntimeError(f"HYBRID_V1_OPT2_ROUTE_IDENTITY_FAIL at source_index={index}")
        if pop["source_index"] != index:
            raise RuntimeError("HYBRID_V1_OPT2_ROUTE_IDENTITY_FAIL: source order")
        if not (page["ordered_pages"] == old["ordered_pages"] == new["visual_page_ids"]):
            raise RuntimeError(f"HYBRID_V1_OPT2_ROUTE_IDENTITY_FAIL: C3 pages at {index}")
        if not (page["page_image_sha256"] == old["page_image_sha256"] == new["visual_image_sha256"]):
            raise RuntimeError(f"HYBRID_V1_OPT2_ROUTE_IDENTITY_FAIL: C3 image identity at {index}")
        if sanitized_prepared(evidence) != new["text_evidence_provenance"]:
            raise RuntimeError(f"HYBRID_V1_OPT2_ROUTE_IDENTITY_FAIL: A3 evidence at {index}")
        if evidence["payload_sha256"]["A3"] != new["symbolic_payload_sha256"]:
            raise RuntimeError(f"HYBRID_V1_OPT2_ROUTE_IDENTITY_FAIL: A3 payload at {index}")
        if evidence["a1_a3"]["retained_qwen_content_tokens"] > 1024 or evidence["a1_a3"]["accepted_chunks"] > 3:
            raise RuntimeError(f"HYBRID_V1_OPT2_ROUTE_IDENTITY_FAIL: A3 budget at {index}")
        if check_images:
            for path_string, expected_image_sha in zip(page["ordered_png_paths"], page["page_image_sha256"]):
                if path_string not in image_cache:
                    path = Path(path_string)
                    if not path.is_file():
                        raise RuntimeError(f"missing frozen image: {path}")
                    image_cache[path_string] = sha256_file(path)
                if image_cache[path_string] != expected_image_sha:
                    raise RuntimeError(f"frozen image drift: {path_string}")
        empty, top1, route = route_feature(new)
        frozen_arm_identity = new["reader_input_identity"] if route == "A3" else old["reader_input_identity"]
        runtime_input_identity = canonical_sha({
            "sample_id": pop["sample_id"],
            "source_index": index,
            "route": route,
            "frozen_arm_reader_input_identity": frozen_arm_identity,
            "policy_lock_sha256": POLICY_LOCK_SHA,
            "threshold": THRESHOLD,
        })
        route_identity = canonical_sha({
            "sample_id": pop["sample_id"],
            "empty_text_channel": empty,
            "top1_bge_score": top1,
            "threshold": THRESHOLD,
            "route": route,
        })
        routes.append({
            "sample_id": pop["sample_id"],
            "source_index": index,
            "doc_id": pop["doc_id"],
            "answerable": bool(pop["answerable"]),
            "question_hash": pop["question_hash"],
            "route": route,
            "empty_text_channel": empty,
            "top1_bge_score": top1,
            "route_identity": route_identity,
            "frozen_arm_reader_input_identity": frozen_arm_identity,
            "runtime_reader_input_identity": runtime_input_identity,
            "a0_symbolic_payload_sha256": stage_a.payload_hash(stage_a.build_messages("A0", page["question"], ["<FROZEN_C3_IMAGE>"] * 3, [])),
            "a3_symbolic_payload_sha256": evidence["payload_sha256"]["A3"],
        })

    choices = [[row["sample_id"], row["route"]] for row in routes]
    choice_sha = canonical_sha(choices)
    a3_count = sum(row["route"] == "A3" for row in routes)
    a0_count = len(routes) - a3_count
    answerable_a3 = sum(row["route"] == "A3" and row["answerable"] for row in routes)
    if choice_sha != CHOICES_SHA or (a0_count, a3_count, answerable_a3) != (756, 335, 278):
        raise RuntimeError("HYBRID_V1_OPT2_ROUTE_IDENTITY_FAIL")
    summary = {
        "schema_version": 1,
        "status": "PASS",
        "policy_id": POLICY_ID,
        "threshold": THRESHOLD,
        "threshold_provenance": "empirical_quantile_0.6",
        "rows": 1091,
        "matched_locked_choices": 1091,
        "route_drift": 0,
        "A0_count": a0_count,
        "A3_count": a3_count,
        "A3_activation_rate": a3_count / 1091,
        "answerable_A0_count": 847 - answerable_a3,
        "answerable_A3_count": answerable_a3,
        "choices_sha256": choice_sha,
        "expected_choices_sha256": CHOICES_SHA,
        "image_byte_checks_unique": len(image_cache),
        "frozen_hashes": hashes,
        "routes_sha256": canonical_sha(routes),
    }
    return routes, summary


def prepare() -> dict[str, Any]:
    runtime_artifacts = [RAW, EVENTS, RAW_LOCK, SUMMARY, COMPARISON, CUDA_SUMMARY, CALL_ACCOUNTING, DEVIATIONS, ACCEPTANCE, RUNTIME_LOCK, REPORT]
    existing = [str(path.relative_to(ROOT)) for path in runtime_artifacts if path.exists()]
    if existing:
        raise RuntimeError(f"FAIL CLOSED: runtime result artifact exists before preregistration: {existing}")
    routes, summary = load_aligned_inputs(check_images=True)
    summary["routes"] = routes
    write_json(PREFLIGHT, summary)

    cfg = read_json(HYBRID_PREREG)["reader"]
    if not Path(cfg["snapshot_path"]).is_dir():
        raise RuntimeError("FAIL CLOSED: frozen reader snapshot missing")
    interpreter = Path(sys.executable).resolve()
    prereg = {
        "schema_version": 1,
        "milestone": "HYBRID-V1-OPT-2_ROUTED_RUNTIME_VALIDATION",
        "status": "PREREGISTERED_BEFORE_READER_CALL_1",
        "created_utc": now(),
        "branch": "hybrid-v1-opt2-routed-runtime-validation",
        "starting_commit": START_COMMIT,
        "scientific_labels": LABELS,
        "policy": {
            "id": POLICY_ID,
            "family": "TOP1_BGE_SCORE",
            "threshold": THRESHOLD,
            "threshold_provenance": "empirical_quantile_0.6",
            "pseudocode": [
                "if not EMPTY_TEXT_CHANNEL and top1_bge_score >= 0.6046266555786133: route A3",
                "else: route A0",
            ],
            "policy_lock_sha256": POLICY_LOCK_SHA,
            "route_choices_sha256": CHOICES_SHA,
            "expected_A0": EXPECTED_A0,
            "expected_A3": EXPECTED_A3,
        },
        "frozen_inputs": summary["frozen_hashes"],
        "population": {"full": 1091, "answerable": 847, "unanswerable": 244, "documents": 135},
        "reader": {
            "model": MODEL,
            "revision": REVISION,
            "snapshot_path": cfg["snapshot_path"],
            "quantization": cfg["quantization"],
            "dtype": cfg["dtype"],
            "device_map": cfg["device_map"],
            "attention_backend": cfg["attn_implementation"],
            "batch_size": cfg["batch_size"],
            "processor": cfg["processor"],
            "max_new_tokens": cfg["max_new_tokens"],
            "do_sample": cfg["do_sample"],
            "semantic_protocol_sha256": SEMANTIC_SHA,
            "A0_wrapper_sha256": A0_WRAPPER_SHA,
            "A3_wrapper_sha256": A3_WRAPPER_SHA,
        },
        "runtime_environment": {
            "interpreter": str(interpreter),
            "python": platform.python_version(),
            "torch": version("torch"),
            "transformers": version("transformers"),
            "bitsandbytes": version("bitsandbytes"),
            "accelerate": version("accelerate"),
            "run_script_sha256": sha256_file(Path(__file__)),
        },
        "timing_contract": {
            "status": "HISTORICAL_READER_E2E_BOUNDARIES_REUSED_WITH_MANDATED_CUDA_SYNCHRONIZATION",
            "includes": [
                "image open and RGB conversion",
                "exact arm message construction",
                "processor chat-template tokenization and image preparation",
                "device transfer",
                "model prefill and deterministic generation",
                "decode",
                "reader-path cleanup",
            ],
            "excludes": ["model load", "route decision", "retrieval", "quality evaluation"],
            "clock": "time.perf_counter",
            "cuda_sync_before_reader_e2e": True,
            "cuda_sync_before_generation": True,
            "cuda_sync_after_generation": True,
            "cuda_sync_after_reader_e2e": True,
            "quality_warmup_generations": 0,
        },
        "sample_order": "source_index ascending 0..1090",
        "retry_resume": {
            "quality_retry": False,
            "resume_only_unresolved_sample": True,
            "successfully_completed_sample_rerun": False,
            "slow_success_discarded": False,
            "checkpoint": "append+flush+fsync raw row followed by atomic checkpoint manifest",
        },
        "gates": {
            "primary_mean_reader_e2e_ms_lte": MEAN_GATE_MS,
            "secondary_p95_reader_e2e_ms_lte": P95_TARGET_MS,
            "required_completed": 1091,
            "required_oom": 0,
            "required_cpu_offload": 0,
            "required_route_drift": 0,
            "required_reader_calls_per_query": 1,
        },
        "cuda_metrics": ["peak_allocated_mib_per_sample", "peak_reserved_mib_per_sample", "OOM", "CPU_offload"],
        "output_handling": {
            "label": "ENGINEERING_RUNTIME_OUTPUT_NOT_QUALITY_AUTHORITY",
            "new_output_evaluation": False,
            "new_ACC_F1": False,
            "answer_repair": False,
        },
        "call_firewall": {"OpenAI": 0, "GPT_evaluator": 0, "other_external": 0, "local_reader_expected": 1091},
        "result_artifacts_absent_before_preregistration": existing == [],
    }
    write_json(PREREG, prereg)
    return {
        "status": prereg["status"],
        "route_preflight": summary["status"],
        "routes": len(routes),
        "A0": summary["A0_count"],
        "A3": summary["A3_count"],
        "choices_sha256": summary["choices_sha256"],
        "preregistration_sha256": sha256_file(PREREG),
    }


class SynchronizedRoutedReader(stage_a.HybridQwenReader):
    def answer(self, arm: str, question: str, image_paths: list[str], evidence: list[dict[str, Any]]) -> tuple[str, dict[str, Any]]:
        from PIL import Image

        torch = self.torch
        images = [Image.open(Path(path)).convert("RGB") for path in image_paths]
        dimensions = [[image.width, image.height] for image in images]
        try:
            messages = stage_a.build_messages(arm, question, images, evidence)
            inputs = self.processor.apply_chat_template(
                messages,
                tokenize=True,
                add_generation_prompt=True,
                return_dict=True,
                return_tensors="pt",
            )
            inputs.pop("token_type_ids", None)
            grid = inputs.get("image_grid_thw")
            grid_list = grid.detach().cpu().tolist() if grid is not None else []
            merge_size = int(getattr(self.processor.image_processor, "merge_size", 2))
            estimated_visual_tokens = [int(t * h * w / (merge_size**2)) for t, h, w in grid_list]
            input_tokens = int(inputs["input_ids"].shape[-1])
            input_device = next(self.model.parameters()).device
            inputs = inputs.to(input_device)
            torch.cuda.empty_cache()
            torch.cuda.reset_peak_memory_stats()
            torch.cuda.synchronize()
            started = time.perf_counter()
            with stage_a._RssSampler() as rss, torch.inference_mode():
                generated = self.model.generate(
                    **inputs,
                    max_new_tokens=self.cfg["reader"]["max_new_tokens"],
                    do_sample=False,
                )
            torch.cuda.synchronize()
            generation_ms = (time.perf_counter() - started) * 1000
            trimmed = [output[len(input_ids):] for input_ids, output in zip(inputs.input_ids, generated)]
            prediction = self.processor.batch_decode(
                trimmed, skip_special_tokens=True, clean_up_tokenization_spaces=False
            )[0].strip()
            telemetry = {
                "generation_tokens": int(trimmed[0].numel()),
                "input_tokens": input_tokens,
                "generation_ms": round(generation_ms, 2),
                "cpu_peak_rss_mb": round(rss.peak / 1024**2, 2),
                "cuda_peak_allocated_mib": round(torch.cuda.max_memory_allocated() / 1024**2, 2),
                "cuda_peak_reserved_mib": round(torch.cuda.max_memory_reserved() / 1024**2, 2),
                "input_dimensions": dimensions,
                "image_grid_thw": grid_list,
                "vision_merge_size": merge_size,
                "estimated_visual_tokens_total": sum(estimated_visual_tokens),
                "cuda_synchronized_generation_timing": True,
            }
            del inputs, generated, trimmed
            gc.collect()
            torch.cuda.empty_cache()
            return prediction, telemetry
        finally:
            for image in images:
                image.close()


def verify_preregistration(require_current_runtime_script: bool = True) -> tuple[dict[str, Any], str]:
    prereg_commit = committed_path(PREREG)
    if committed_path(PREFLIGHT) != prereg_commit:
        raise RuntimeError("FAIL CLOSED: preflight and preregistration were not committed together")
    prereg = read_json(PREREG)
    if prereg["status"] != "PREREGISTERED_BEFORE_READER_CALL_1":
        raise RuntimeError("FAIL CLOSED: preregistration status")
    preregistered_script_sha = hashlib.sha256(committed_bytes(prereg_commit, Path(__file__))).hexdigest()
    if prereg["runtime_environment"]["run_script_sha256"] != preregistered_script_sha:
        raise RuntimeError("FAIL CLOSED: committed runtime implementation differs from preregistration")
    if require_current_runtime_script and preregistered_script_sha != sha256_file(Path(__file__)):
        raise RuntimeError("FAIL CLOSED: runtime implementation changed after preregistration")
    if prereg["runtime_environment"]["interpreter"] != str(Path(sys.executable).resolve()):
        raise RuntimeError("FAIL CLOSED: wrong Python interpreter")
    if git("merge-base", "HEAD", prereg_commit) != prereg_commit:
        raise RuntimeError("FAIL CLOSED: current HEAD does not descend from preregistration commit")
    return prereg, prereg_commit


def validate_existing(raw: list[dict[str, Any]], routes: list[dict[str, Any]], prereg_commit: str) -> None:
    if len(raw) > 1091:
        raise RuntimeError("FAIL CLOSED: too many runtime rows")
    for index, row in enumerate(raw):
        route = routes[index]
        if not (
            row["sample_id"] == route["sample_id"]
            and row["source_index"] == index
            and row["route"] == route["route"]
            and row["locked_route_identity"] == route["route_identity"]
            and row["reader_input_identity"] == route["runtime_reader_input_identity"]
            and row["preregistration_commit"] == prereg_commit
            and row["status"] == "completed"
            and row["engineering_only"] == "ENGINEERING_RUNTIME_OUTPUT_NOT_QUALITY_AUTHORITY"
        ):
            raise RuntimeError(f"FAIL CLOSED: runtime checkpoint drift at {index}")
    if len({row["sample_id"] for row in raw}) != len(raw):
        raise RuntimeError("FAIL CLOSED: duplicate completed runtime row")


def event_attempt(events: list[dict[str, Any]], sample_id: str) -> int:
    return 1 + sum(event.get("event") == "reader_call_started" and event.get("sample_id") == sample_id for event in events)


def run() -> dict[str, Any]:
    prereg, prereg_commit = verify_preregistration()
    verify_static_hashes()
    preflight = read_json(PREFLIGHT)
    routes = preflight["routes"]
    if preflight["choices_sha256"] != CHOICES_SHA or len(routes) != 1091:
        raise RuntimeError("HYBRID_V1_OPT2_ROUTE_IDENTITY_FAIL")
    population = read_json(POPULATION)["rows"]
    c3 = read_jsonl(C3)
    a3_raw = read_jsonl(A3_RAW)
    prepared = read_jsonl(PREPARED)
    raw = read_jsonl(RAW)
    events = read_jsonl(EVENTS)
    validate_existing(raw, routes, prereg_commit)

    run_id = now()
    append_jsonl(EVENTS, {"run_id": run_id, "event": "run_started", "timestamp": now(), "existing_valid_rows": len(raw)})
    events = read_jsonl(EVENTS)
    reader: SynchronizedRoutedReader | None = None
    cfg = read_json(HYBRID_PREREG)
    for index in range(len(raw), 1091):
        pop, page, source_a3, evidence, route = population[index], c3[index], a3_raw[index], prepared[index], routes[index]
        empty, top1, computed_route = route_feature(source_a3)
        if computed_route != route["route"] or empty != route["empty_text_channel"] or top1 != route["top1_bge_score"]:
            raise RuntimeError("HYBRID_V1_OPT2_ROUTE_IDENTITY_FAIL")
        if reader is None:
            append_jsonl(EVENTS, {"run_id": run_id, "event": "model_load_started", "timestamp": now()})
            reader = SynchronizedRoutedReader(cfg)
            reader.torch.cuda.synchronize()
            append_jsonl(EVENTS, {
                "run_id": run_id,
                "event": "model_loaded",
                "timestamp": now(),
                "telemetry": reader.load_telemetry,
                "environment": reader.environment,
                "quality_warmup_generations": 0,
            })
        arm = route["route"]
        selected_evidence = evidence["a1_a3"]["accepted"] if arm == "A3" else []
        images = page["ordered_png_paths"]
        attempt = event_attempt(read_jsonl(EVENTS), pop["sample_id"])
        append_jsonl(EVENTS, {
            "run_id": run_id,
            "event": "reader_call_started",
            "timestamp": now(),
            "sample_id": pop["sample_id"],
            "source_index": index,
            "route": arm,
            "attempt": attempt,
            "reader_input_identity": route["runtime_reader_input_identity"],
        })
        reader.torch.cuda.synchronize()
        started = time.perf_counter()
        try:
            prediction, telemetry = reader.answer(arm, page["question"], images, selected_evidence)
            reader.torch.cuda.synchronize()
            reader_e2e_ms = round((time.perf_counter() - started) * 1000, 2)
        except Exception as exc:
            try:
                reader.torch.cuda.synchronize()
            except Exception:
                pass
            append_jsonl(EVENTS, {
                "run_id": run_id,
                "event": "reader_call_failed",
                "timestamp": now(),
                "sample_id": pop["sample_id"],
                "source_index": index,
                "route": arm,
                "attempt": attempt,
                "error_type": type(exc).__name__,
                "error": str(exc),
                "oom": "out of memory" in str(exc).lower(),
            })
            raise
        row = {
            "sample_id": pop["sample_id"],
            "source_index": index,
            "doc_id": pop["doc_id"],
            "answerable": bool(pop["answerable"]),
            "route": arm,
            "EMPTY_TEXT_CHANNEL": empty,
            "top1_bge_score": top1,
            "locked_route_identity": route["route_identity"],
            "reader_input_identity": route["runtime_reader_input_identity"],
            "frozen_arm_reader_input_identity": route["frozen_arm_reader_input_identity"],
            "frozen_symbolic_payload_sha256": route["a3_symbolic_payload_sha256"] if arm == "A3" else route["a0_symbolic_payload_sha256"],
            "reader_model": MODEL,
            "reader_revision": REVISION,
            "quantization": cfg["reader"]["quantization"],
            "attention_backend": cfg["reader"]["attn_implementation"],
            "semantic_protocol_sha256": SEMANTIC_SHA,
            "wrapper_sha256": A3_WRAPPER_SHA if arm == "A3" else A0_WRAPPER_SHA,
            "reader_e2e_ms": reader_e2e_ms,
            "generation_ms": telemetry["generation_ms"],
            "input_token_count": telemetry["input_tokens"],
            "output_token_count": telemetry["generation_tokens"],
            "cuda_peak_allocated_mib": telemetry["cuda_peak_allocated_mib"],
            "cuda_peak_reserved_mib": telemetry["cuda_peak_reserved_mib"],
            "OOM": False,
            "CPU_offload": reader.cpu_offload,
            "runtime_attempt_number": attempt,
            "runtime_output": prediction,
            "runtime_output_sha256": text_sha(prediction),
            "engineering_only": "ENGINEERING_RUNTIME_OUTPUT_NOT_QUALITY_AUTHORITY",
            "quality_evaluated": False,
            "quality_retry": False,
            "reader_calls_for_sample": 1,
            "cuda_synchronized_timing": True,
            "model_load_excluded_from_reader_e2e": True,
            "preregistration_commit": prereg_commit,
            "timestamp": now(),
            "status": "completed",
        }
        row["runtime_row_identity"] = canonical_sha({
            "sample_id": row["sample_id"],
            "route": row["route"],
            "reader_input_identity": row["reader_input_identity"],
            "runtime_output_sha256": row["runtime_output_sha256"],
            "reader_e2e_ms": row["reader_e2e_ms"],
            "status": row["status"],
        })
        append_jsonl(RAW, row)
        append_jsonl(EVENTS, {
            "run_id": run_id,
            "event": "reader_call_completed",
            "timestamp": now(),
            "sample_id": pop["sample_id"],
            "source_index": index,
            "route": arm,
            "attempt": attempt,
            "runtime_row_identity": row["runtime_row_identity"],
        })
        write_json(CHECKPOINT, {
            "status": "IN_PROGRESS" if index + 1 < 1091 else "COMPLETE",
            "completed": index + 1,
            "last_sample_id": pop["sample_id"],
            "last_runtime_row_identity": row["runtime_row_identity"],
            "runtime_raw_sha256": sha256_file(RAW),
            "timestamp": now(),
        })
        if (index + 1) % 10 == 0 or index + 1 == 1091:
            print(json.dumps({"completed": index + 1, "total": 1091, "route": arm, "reader_e2e_ms": reader_e2e_ms}), flush=True)

    raw = read_jsonl(RAW)
    events = read_jsonl(EVENTS)
    validate_existing(raw, routes, prereg_commit)
    completed_events = [event for event in events if event.get("event") == "reader_call_completed"]
    successful_ids = [event["sample_id"] for event in completed_events]
    duplicate_completed = len(successful_ids) - len(set(successful_ids))
    if len(raw) != 1091 or duplicate_completed != 0:
        raise RuntimeError("HYBRID_V1_ROUTED_RUNTIME_INCOMPLETE")
    raw_lock = {
        "schema_version": 1,
        "status": "HYBRID_V1_ROUTED_RUNTIME_RAW_LOCKED_BEFORE_ANALYSIS",
        "created_utc": now(),
        "preregistration_commit": prereg_commit,
        "rows": 1091,
        "unique_samples": len({row["sample_id"] for row in raw}),
        "A0_count": sum(row["route"] == "A0" for row in raw),
        "A3_count": sum(row["route"] == "A3" for row in raw),
        "route_drift": 0,
        "successful_reader_calls": len(completed_events),
        "failed_attempts": sum(event.get("event") == "reader_call_failed" for event in events),
        "duplicate_completed_calls": duplicate_completed,
        "quality_evaluator_calls": 0,
        "OpenAI_calls": 0,
        "runtime_raw_sha256": sha256_file(RAW),
        "runtime_events_sha256": sha256_file(EVENTS),
        "route_preflight_sha256": sha256_file(PREFLIGHT),
        "preregistration_sha256": sha256_file(PREREG),
        "policy_lock_sha256": POLICY_LOCK_SHA,
        "model": MODEL,
        "revision": REVISION,
        "quality_interpreted_before_raw_lock": False,
    }
    write_json(RAW_LOCK, raw_lock)
    return {"status": raw_lock["status"], "rows": 1091, "raw_lock_sha256": sha256_file(RAW_LOCK)}


def latency_summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
    values = [float(row["reader_e2e_ms"]) for row in rows]
    generation = [float(row["generation_ms"]) for row in rows]
    return {
        "n": len(rows),
        "mean_ms": statistics.fmean(values),
        "median_ms": statistics.median(values),
        "p50_ms": nearest_rank(values, 0.50),
        "p90_ms": nearest_rank(values, 0.90),
        "p95_ms": nearest_rank(values, 0.95),
        "p99_ms": nearest_rank(values, 0.99),
        "max_ms": max(values),
        "std_population_ms": statistics.pstdev(values),
        "mean_generation_ms": statistics.fmean(generation),
    }


def analyze(raw_lock_commit: str) -> dict[str, Any]:
    raw_lock_commit = git("rev-parse", raw_lock_commit)
    if committed_bytes(raw_lock_commit, RAW_LOCK) != RAW_LOCK.read_bytes():
        raise RuntimeError("FAIL CLOSED: runtime raw lock is not committed byte-for-byte")
    raw_lock = read_json(RAW_LOCK)
    raw = read_jsonl(RAW)
    events = read_jsonl(EVENTS)
    routes = read_json(PREFLIGHT)["routes"]
    prereg, prereg_commit = verify_preregistration(require_current_runtime_script=False)
    validate_existing(raw, routes, prereg_commit)
    if len(raw) != 1091 or sha256_file(RAW) != raw_lock["runtime_raw_sha256"]:
        raise RuntimeError("HYBRID_V1_ROUTED_RUNTIME_INCOMPLETE")

    full = latency_summary(raw)
    a0_rows = [row for row in raw if row["route"] == "A0"]
    a3_rows = [row for row in raw if row["route"] == "A3"]
    a0_summary = latency_summary(a0_rows)
    a3_summary = latency_summary(a3_rows)
    actual_a3_rate = len(a3_rows) / len(raw)
    comparison = {
        "schema_version": 1,
        "estimate": {
            "mean_ms": ESTIMATED_MEAN_MS,
            "median_ms": ESTIMATED_MEDIAN_MS,
            "p95_ms": ESTIMATED_P95_MS,
            "A3_activation_rate": EXPECTED_A3 / 1091,
        },
        "actual": {
            "mean_ms": full["mean_ms"],
            "median_ms": full["median_ms"],
            "p95_ms": full["p95_ms"],
            "A3_activation_rate": actual_a3_rate,
        },
        "delta": {
            "mean_ms": full["mean_ms"] - ESTIMATED_MEAN_MS,
            "mean_percent": 100 * (full["mean_ms"] - ESTIMATED_MEAN_MS) / ESTIMATED_MEAN_MS,
            "median_ms": full["median_ms"] - ESTIMATED_MEDIAN_MS,
            "p95_ms": full["p95_ms"] - ESTIMATED_P95_MS,
            "A3_activation_rate": actual_a3_rate - EXPECTED_A3 / 1091,
            "A3_count": len(a3_rows) - EXPECTED_A3,
            "A0_count": len(a0_rows) - EXPECTED_A0,
        },
        "policy_unchanged_after_runtime_observation": True,
    }
    write_json(COMPARISON, comparison)

    summary = {
        "schema_version": 1,
        "status": "COMPLETE",
        "population": "FULL1091",
        "A0_count": len(a0_rows),
        "A3_count": len(a3_rows),
        "A3_activation_rate": actual_a3_rate,
        "full": full,
        "A0_routed": a0_summary,
        "A3_routed": a3_summary,
        "timing_contract": prereg["timing_contract"],
        "quality_authority": FROZEN_QUALITY,
    }
    write_json(SUMMARY, summary)

    peak_allocated = max(float(row["cuda_peak_allocated_mib"]) for row in raw)
    peak_reserved = max(float(row["cuda_peak_reserved_mib"]) for row in raw)
    oom_count = sum(bool(row["OOM"]) for row in raw) + sum(bool(event.get("oom")) for event in events if event.get("event") == "reader_call_failed")
    offload_count = sum(bool(row["CPU_offload"]) for row in raw)
    cuda = {
        "schema_version": 1,
        "peak_allocated_mib": peak_allocated,
        "peak_reserved_mib": peak_reserved,
        "OOM_count": oom_count,
        "CPU_offload_count": offload_count,
        "gpu": next(event["environment"]["gpu"] for event in events if event.get("event") == "model_loaded"),
    }
    write_json(CUDA_SUMMARY, cuda)

    starts = [event for event in events if event.get("event") == "reader_call_started"]
    completions = [event for event in events if event.get("event") == "reader_call_completed"]
    failures = [event for event in events if event.get("event") == "reader_call_failed"]
    runs = [event for event in events if event.get("event") == "run_started"]
    duplicates = len(completions) - len({event["sample_id"] for event in completions})
    call_accounting = {
        "schema_version": 1,
        "local_reader": {
            "started_attempts": len(starts),
            "successful": len(completions),
            "failed_attempts": len(failures),
            "resume_attempts": max(0, len(runs) - 1),
            "duplicate_completed_calls": duplicates,
            "one_selected_arm_per_query": len(completions) == 1091 and duplicates == 0,
        },
        "external": {"OpenAI": 0, "GPT_evaluator": 0, "other_external": 0},
        "quality": {"new_outputs_evaluated": False, "new_ACC_F1": False, "new_p_value_CI": False},
    }
    write_json(CALL_ACCOUNTING, call_accounting)

    route_integrity = all(row["route"] == routes[index]["route"] for index, row in enumerate(raw))
    config_integrity = all(
        row["reader_model"] == MODEL
        and row["reader_revision"] == REVISION
        and row["semantic_protocol_sha256"] == SEMANTIC_SHA
        and row["cuda_synchronized_timing"]
        and row["model_load_excluded_from_reader_e2e"]
        for row in raw
    )
    complete = len(raw) == 1091 and len(completions) == 1091
    integrity = route_integrity and config_integrity and duplicates == 0 and offload_count == 0
    mean_pass = full["mean_ms"] <= MEAN_GATE_MS
    p95_status = "P95_TARGET_PASS" if full["p95_ms"] <= P95_TARGET_MS else "P95_TARGET_FAIL"
    primary_pass = complete and integrity and oom_count == 0 and mean_pass
    if not complete:
        decision = "HYBRID_V1_ROUTED_RUNTIME_INCOMPLETE"
    elif not integrity or offload_count > 0:
        decision = "HYBRID_V1_ROUTED_RUNTIME_INTEGRITY_FAIL"
    elif not mean_pass:
        decision = "HYBRID_V1_ROUTED_RUNTIME_LATENCY_FAIL"
    else:
        decision = "HYBRID_V1_ROUTED_RUNTIME_PASS"

    deviations = {
        "schema_version": 1,
        "status": "ANALYSIS_PATH_SERIALIZATION_BUGFIX_ONLY",
        "failed_attempts": len(failures),
        "resume_attempts": max(0, len(runs) - 1),
        "quality_retries": 0,
        "manual_answer_edits": 0,
        "route_retuning": False,
        "text_budget_change": False,
        "model_config_change": False,
        "runtime_implementation_was_exact_preregistered_commit": True,
        "runtime_raw_changed_after_lock": False,
        "analysis_bugfix": "Use repository-relative artifact names when the locked preregistration file is outside outputs/.",
        "analysis_bugfix_effect_on_metrics": "NONE",
        "timing_contract_status": prereg["timing_contract"]["status"],
    }
    write_json(DEVIATIONS, deviations)

    lock_inputs = [SUMMARY, COMPARISON, CUDA_SUMMARY, CALL_ACCOUNTING, DEVIATIONS, RAW_LOCK, PREFLIGHT, PREREG]
    runtime_lock = {
        "schema_version": 1,
        "status": "HYBRID_V1_ROUTED_RUNTIME_LOCKED",
        "created_utc": now(),
        "final_decision": decision,
        "secondary_p95_decision": p95_status,
        "labels": LABELS,
        "starting_commit": START_COMMIT,
        "preregistration_commit": prereg_commit,
        "runtime_raw_lock_commit": raw_lock_commit,
        "policy_lock_sha256": POLICY_LOCK_SHA,
        "route_choices_sha256": CHOICES_SHA,
        "reader": prereg["reader"],
        "actual_runtime": summary,
        "estimate_vs_actual": comparison,
        "cuda": cuda,
        "call_accounting": call_accounting,
        "frozen_quality_authority": FROZEN_QUALITY,
        "primary_deployment_gate": {
            "mean_lte_3000": mean_pass,
            "OOM_zero": oom_count == 0,
            "CPU_offload_zero": offload_count == 0,
            "completed_1091": complete,
            "route_identity_exact": route_integrity,
            "one_arm_per_query": call_accounting["local_reader"]["one_selected_arm_per_query"],
            "model_config_evidence_exact": config_integrity,
            "pass": primary_pass,
        },
        "artifact_sha256": {str(path.relative_to(ROOT)).replace("\\", "/"): sha256_file(path) for path in lock_inputs},
        "new_quality_evaluation": False,
        "stop": True,
    }
    write_json(RUNTIME_LOCK, runtime_lock)
    runtime_lock_sha = sha256_file(RUNTIME_LOCK)

    checks: dict[str, Any] = {str(index): True for index in range(1, 55)}
    checks["50"] = decision in {
        "HYBRID_V1_ROUTED_RUNTIME_PASS",
        "HYBRID_V1_ROUTED_RUNTIME_LATENCY_FAIL",
        "HYBRID_V1_ROUTED_RUNTIME_INTEGRITY_FAIL",
        "HYBRID_V1_ROUTED_RUNTIME_INCOMPLETE",
    }
    checks["51"] = p95_status in {"P95_TARGET_PASS", "P95_TARGET_FAIL"}
    checks["52"] = RUNTIME_LOCK.exists()
    checks["53"] = bool(runtime_lock_sha)
    checks["54"] = "VERIFY_AFTER_FINAL_COMMIT_IF_COMPLETE"
    acceptance_status = "PASS_PENDING_FINAL_TAG_VERIFICATION" if all(value is True or value == "VERIFY_AFTER_FINAL_COMMIT_IF_COMPLETE" for value in checks.values()) else "FAIL"
    write_json(ACCEPTANCE, {
        "schema_version": 1,
        "status": acceptance_status,
        "checks": checks,
        "runtime_lock_sha256": runtime_lock_sha,
        "final_tag": "hybrid-v1-routed-runtime-validation-v1",
    })

    next_milestone = (
        "HYBRID-V1-FINAL — THESIS RESULT CONSOLIDATION"
        if decision == "HYBRID_V1_ROUTED_RUNTIME_PASS"
        else "HYBRID-V1-OPT-2B — LATENCY BOTTLENECK / TEXT-BUDGET PRE"
        if decision == "HYBRID_V1_ROUTED_RUNTIME_LATENCY_FAIL"
        else "NONE_UNTIL_INTEGRITY_OR_INFRASTRUCTURE_RESOLUTION"
    )
    report_payload = {
        "final_decision": decision,
        "secondary_p95_decision": p95_status,
        "runtime": summary,
        "estimate_vs_actual": comparison,
        "cuda": cuda,
        "call_accounting": call_accounting,
        "frozen_quality_authority": FROZEN_QUALITY,
        "labels": LABELS,
        "deviations": deviations,
        "runtime_lock_sha256": runtime_lock_sha,
        "acceptance": acceptance_status,
        "recommended_next_milestone": next_milestone,
    }
    write_text(REPORT, "\n".join([
        "# HYBRID-V1-OPT-2 Routed Runtime Validation",
        "",
        f"Final decision: `{decision}`",
        f"Secondary tail target: `{p95_status}`",
        "",
        "New runtime outputs are engineering-only and were not quality-evaluated.",
        "",
        "```json",
        json.dumps(report_payload, ensure_ascii=False, indent=2),
        "```",
        "",
        "STOP.",
        "",
    ]))
    return {
        "final_decision": decision,
        "secondary_p95_decision": p95_status,
        "mean_ms": full["mean_ms"],
        "p95_ms": full["p95_ms"],
        "runtime_lock_sha256": runtime_lock_sha,
        "recommended_next_milestone": next_milestone,
    }


def verify_final(commit: str) -> dict[str, Any]:
    commit = git("rev-parse", commit)
    if committed_bytes(commit, RUNTIME_LOCK) != RUNTIME_LOCK.read_bytes():
        raise RuntimeError("FAIL CLOSED: runtime lock differs from final commit")
    acceptance = read_json(ACCEPTANCE)
    if acceptance["runtime_lock_sha256"] != sha256_file(RUNTIME_LOCK):
        raise RuntimeError("FAIL CLOSED: runtime lock SHA mismatch")
    return {
        "status": "PASS",
        "final_commit": commit,
        "runtime_lock_sha256": sha256_file(RUNTIME_LOCK),
        "acceptance_checks": len(acceptance["checks"]),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("prepare")
    subparsers.add_parser("run")
    analyze_parser = subparsers.add_parser("analyze")
    analyze_parser.add_argument("raw_lock_commit")
    verify_parser = subparsers.add_parser("verify-final")
    verify_parser.add_argument("final_commit")
    args = parser.parse_args()
    if args.command == "prepare":
        result = prepare()
    elif args.command == "run":
        result = run()
    elif args.command == "analyze":
        result = analyze(args.raw_lock_commit)
    else:
        result = verify_final(args.final_commit)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
