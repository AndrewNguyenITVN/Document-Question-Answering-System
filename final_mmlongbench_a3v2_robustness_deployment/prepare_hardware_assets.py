from __future__ import annotations

import hashlib
import json
import platform
import random
import subprocess
from collections import Counter, defaultdict
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

import psutil
import torch


ROOT = Path(__file__).resolve().parents[1]
OUT = Path(__file__).resolve().parent
POPULATION = OUT / "FULL1091_POPULATION_MANIFEST.json"
QA_TELEMETRY = OUT / "QA_GENERATION_TELEMETRY.json"
SEED = 20260904
TARGET = 100


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical_sha(value: object) -> str:
    payload = json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    return sha256_bytes(payload)


def package_version(name: str) -> str | None:
    try:
        return version(name)
    except PackageNotFoundError:
        return None


def run_text(args: list[str]) -> str | None:
    try:
        return subprocess.check_output(
            args, cwd=ROOT, text=True, stderr=subprocess.DEVNULL
        ).strip()
    except (OSError, subprocess.SubprocessError):
        return None


def subgroup(row: dict) -> tuple[str, str, str]:
    tags = set(row["subgroup_tags"])
    answerability = "answerable" if row["answerable"] else "unanswerable"
    if not row["answerable"]:
        return answerability, "not_applicable", "not_applicable"
    scope = (
        "cross_page"
        if "cross_page" in tags
        else "single_page"
        if "single_page" in tags
        else "other"
    )
    content = (
        "table"
        if "table" in tags
        else "chart_figure"
        if "chart_figure" in tags
        else "text_layout"
        if "text_layout" in tags
        else "other"
    )
    return answerability, scope, content


def allocate_largest_remainder(groups: dict[tuple[str, str, str], list[dict]]) -> dict:
    population_size = sum(len(rows) for rows in groups.values())
    exact = {key: TARGET * len(rows) / population_size for key, rows in groups.items()}
    allocation = {key: int(value) for key, value in exact.items()}
    remaining = TARGET - sum(allocation.values())
    order = sorted(
        groups,
        key=lambda key: (-(exact[key] - allocation[key]), key),
    )
    for key in order[:remaining]:
        allocation[key] += 1
    return allocation


def build_subset(population: dict) -> dict:
    groups: dict[tuple[str, str, str], list[dict]] = defaultdict(list)
    for row in population["rows"]:
        groups[subgroup(row)].append(row)

    allocation = allocate_largest_remainder(groups)
    rng = random.Random(SEED)
    selected: list[dict] = []
    for key in sorted(groups):
        candidates = sorted(groups[key], key=lambda row: row["sample_id"])
        rng.shuffle(candidates)
        for row in candidates[: allocation[key]]:
            selected.append(
                {
                    "sample_id": row["sample_id"],
                    "source_index": row["source_index"],
                    "doc_id": row["doc_id"],
                    "answerable": row["answerable"],
                    "subgroup_tags": row["subgroup_tags"],
                    "stratum": {
                        "answerability": key[0],
                        "page_scope": key[1],
                        "content_type": key[2],
                    },
                }
            )
    selected.sort(key=lambda row: row["source_index"])
    if len(selected) != TARGET or len({row["sample_id"] for row in selected}) != TARGET:
        raise RuntimeError("Benchmark selection is not exactly 100 unique samples")

    allocation_rows = []
    for key in sorted(groups):
        allocation_rows.append(
            {
                "answerability": key[0],
                "page_scope": key[1],
                "content_type": key[2],
                "population": len(groups[key]),
                "selected": allocation[key],
            }
        )
    identity = [row["sample_id"] for row in selected]
    return {
        "schema_version": 1,
        "status": "HARDWARE_BENCHMARK_SUBSET_FROZEN_BEFORE_RUN",
        "purpose": "ENGINEERING_ONLY_NO_QUALITY_EVALUATION",
        "selection": {
            "algorithm": "proportional_stratified_largest_remainder_then_seeded_sample",
            "seed": SEED,
            "target": TARGET,
            "strata": "answerability_x_page_scope_x_content_type",
            "success_or_failure_used": False,
        },
        "source_population_manifest_sha256": sha256_bytes(POPULATION.read_bytes()),
        "source_population_sample_list_sha256": population["sample_list_sha256"],
        "allocation": allocation_rows,
        "counts": {
            "samples": len(selected),
            "answerable": sum(row["answerable"] for row in selected),
            "unanswerable": sum(not row["answerable"] for row in selected),
            "tags_nonexclusive": dict(
                sorted(
                    Counter(
                        tag for row in selected for tag in row["subgroup_tags"]
                    ).items()
                )
            ),
        },
        "sample_id_order_sha256": canonical_sha(identity),
        "rows": selected,
    }


def cpu_name() -> str | None:
    command = [
        "powershell",
        "-NoProfile",
        "-Command",
        "(Get-ItemProperty -LiteralPath "
        "'HKLM:\\HARDWARE\\DESCRIPTION\\System\\CentralProcessor\\0').ProcessorNameString",
    ]
    return run_text(command)


def build_environment(qa_telemetry: dict) -> dict:
    gpu_line = run_text(
        [
            "nvidia-smi",
            "--query-gpu=name,memory.total,driver_version",
            "--format=csv,noheader,nounits",
        ]
    )
    gpu = None
    if gpu_line:
        name, memory_mib, driver = [part.strip() for part in gpu_line.split(",")]
        gpu = {
            "model": name,
            "vram_mib": int(memory_mib),
            "driver_version": driver,
        }
    return {
        "schema_version": 1,
        "status": "CURRENT_HARDWARE_ENVIRONMENT_RECORDED",
        "target": "NVIDIA RTX 3060 12 GB",
        "gpu": gpu,
        "software": {
            "python": platform.python_version(),
            "pytorch": torch.__version__,
            "cuda_runtime": torch.version.cuda,
            "transformers": package_version("transformers"),
            "bitsandbytes": package_version("bitsandbytes"),
            "accelerate": package_version("accelerate"),
            "flash_attn": package_version("flash-attn"),
            "attention_backend": qa_telemetry["environment"]["attention_backend"],
        },
        "os": {
            "platform": platform.platform(),
            "windows_release": platform.win32_ver()[0],
            "windows_version": platform.win32_ver()[1],
        },
        "cpu": {
            "model": cpu_name(),
            "physical_cores": psutil.cpu_count(logical=False),
            "logical_processors": psutil.cpu_count(logical=True),
        },
        "system_ram": {
            "bytes": psutil.virtual_memory().total,
            "gib": round(psutil.virtual_memory().total / (1024**3), 3),
        },
        "frozen_reader_environment": qa_telemetry["environment"],
    }


def main() -> None:
    population = json.loads(POPULATION.read_text(encoding="utf-8"))
    qa_telemetry = json.loads(QA_TELEMETRY.read_text(encoding="utf-8"))
    subset = build_subset(population)
    environment = build_environment(qa_telemetry)
    (OUT / "hardware_benchmark_100.json").write_text(
        json.dumps(subset, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (OUT / "HARDWARE_ENVIRONMENT.json").write_text(
        json.dumps(environment, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(
        json.dumps(
            {
                "subset_sha256": sha256_bytes(
                    (OUT / "hardware_benchmark_100.json").read_bytes()
                ),
                "environment_sha256": sha256_bytes(
                    (OUT / "HARDWARE_ENVIRONMENT.json").read_bytes()
                ),
                "counts": subset["counts"],
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
