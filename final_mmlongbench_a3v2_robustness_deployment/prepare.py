from __future__ import annotations

import hashlib
import json
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
START_COMMIT = "cdb3e9c547a15c46584b84cbb00a5c3f5a9a51c7"
BRANCH = "final-mmlongbench-a3v2-robustness-deployment"
DATASET = ROOT / "b1_m3docrag_test" / "data" / "MMLongBench-Doc"
PDFS = DATASET / "documents"
SAMPLES = DATASET / "samples.json"
HISTORICAL_VERIFICATION = ROOT / "bfull_qwen3_c3_full_v1_robustness" / "outputs" / "bfull_q3_dataset_verification.json"
HISTORICAL_POPULATION = ROOT / "bfull_qwen3_c3_full_v1_robustness" / "outputs" / "bfull_q3_population_manifest.json"
C3 = ROOT / "bfull_c3_full_v1" / "outputs" / "bfull_c3_page_inputs.jsonl"
PREPARED = ROOT / "hybrid_v1_p1" / "outputs" / "hybrid_v1_prepared_evidence.jsonl"
BGE_CACHE = ROOT / "hybrid_v1_p1" / "cache"
BGE_MANIFEST = ROOT / "hybrid_v1_p1" / "outputs" / "hybrid_v1_bge_cache_manifest.json"
PREREG = HERE / "FINAL_MMLONGBENCH_PREREG.md"
MANIFEST = HERE / "FULL1091_POPULATION_MANIFEST.json"
AUDIT = HERE / "PREMODEL_ACCEPTANCE_AUDIT.json"
CONFIG = HERE / "FROZEN_EXECUTION_CONFIG.json"

EXPECTED_FILES = {
    HISTORICAL_POPULATION: "897a5d0ba1590121726d362c1f9d83d9cb29e5d804e53274aa3643020d022409",
    C3: "d8c8688f878d842568e6102a2fe4cd115c54406434195e1b28a03461bb468389",
    PREPARED: "0520083b7ff3552c3b81800b5e303e25d73be8f0df053865818df68828a0b6d9",
    ROOT / "bfull_qwen3_c3_full_v1_robustness" / "outputs" / "bfull_q3_raw_predictions.jsonl": "da698a5778699fc38758dc10cdef415cb1beec943f55a613c3754687c52f6f76",
    ROOT / "bfull_qwen3_c3_full_v1_robustness" / "outputs" / "bfull_q3_evaluated_predictions.jsonl": "308ac58b7acddd4f470706d40eebc960090a16d0a63974eb47c613dbe121d64b",
    ROOT / "hybrid_v1_p1" / "outputs" / "hybrid_v1_a3_raw.jsonl": "927817fa1d4e63c6dcddb517ede62e59375a1e21c96dd3961a87eebadd39437e",
    ROOT / "hybrid_v1_p1_stage_b" / "outputs" / "hybrid_v1_a3_official_evaluated.jsonl": "0025b45f18656764732923769fce706689dad8a15e4c5757e2b0d46c93fa7967",
    ROOT / "qwen3_reader_upgrade" / "outputs" / "qwen3_model_verification.json": "e6e1bd8aa3ee605dcd05d404d5de8be21f623e36f8a73788f184471495e56ccd",
    ROOT / "a3_v2_independent_confirmation" / "run_retrieval.py": "618ee94c1306ff2e9e35b6f8dbd7b92ea2e764aafc9e16a0b2eb628f5bac2f06",
    ROOT / "a3_v2_independent_confirmation" / "evaluate_retrieval.py": "f4c6ce72a0ba4a052f66ee39c376337a221365157677e13c003923561e6c83e5",
    ROOT / "a3_v2_structure_rerank_smoke" / "run_smoke.py": "c3c0379dcc644018a6c6433e04df613f404667c2da26c0d66c1b31d3e5c668c3",
    ROOT / "hybrid_v1_p1" / "core.py": "b38a2c34da848e4a1570ccaf8c70df76540122d658dd74b400812919b9f786ae",
    ROOT / "a3_v2_independent_confirmation" / "run_qa.py": "931d52be0cd47b0edf80bdb35aeb25f9428d967fb4f2ca79c14d190328416a54",
}


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def require(condition: bool, message: str) -> None:
    if not condition:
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
    with path.open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def main() -> None:
    require(git("branch", "--show-current") == BRANCH, "Wrong branch")
    require(git("merge-base", "HEAD", START_COMMIT) == START_COMMIT, "Starting lock is not an ancestor")
    prereg_commit = git("log", "-1", "--format=%H", "--", PREREG.relative_to(ROOT).as_posix())
    committed_prereg = subprocess.check_output(
        ["git", "show", f"{prereg_commit}:{PREREG.relative_to(ROOT).as_posix()}"], cwd=ROOT
    )
    require(committed_prereg == PREREG.read_bytes(), "Preregistration is not committed byte-for-byte")

    file_checks = {}
    for path, expected in EXPECTED_FILES.items():
        actual = sha_file(path)
        require(actual == expected, f"Frozen file drift: {path}")
        file_checks[path.relative_to(ROOT).as_posix()] = actual

    verification = read_json(HISTORICAL_VERIFICATION)
    require(sha_file(SAMPLES) == verification["qa_sha256"], "MMLongBench samples.json drift")
    actual_pdfs = {path.name: sha_file(path) for path in sorted(PDFS.glob("*.pdf"))}
    require(actual_pdfs == verification["pdf_sha256"], "MMLongBench PDF population drift")

    population = read_json(HISTORICAL_POPULATION)
    c3_rows = read_jsonl(C3)
    prepared_rows = read_jsonl(PREPARED)
    require(
        (population["samples"], population["documents"], population["answerable"], population["unanswerable"])
        == (1091, 135, 847, 244),
        "Historical population counts changed",
    )
    require(len(population["rows"]) == len(c3_rows) == len(prepared_rows) == 1091, "Input row count mismatch")
    require(len({row["sample_id"] for row in population["rows"]}) == 1091, "Duplicate population sample ID")

    output_rows = []
    image_references = 0
    for pop, c3, prepared in zip(population["rows"], c3_rows, prepared_rows):
        require(pop["sample_id"] == c3["sample_id"] == prepared["sample_id"], "Sample alignment failure")
        require(pop["source_index"] == c3["source_index"] == prepared["source_index"], "Source-index alignment failure")
        require(pop["question_hash"] == c3["question_hash"] == prepared["question_hash"], "Question identity failure")
        require(pop["ordered_pages"] == c3["ordered_pages"] == prepared["ordered_pages"], "C3 page identity failure")
        require(len(c3["ordered_png_paths"]) == len(c3["page_image_sha256"]) == 3, "C3 image count failure")
        for image_path, expected_sha in zip(c3["ordered_png_paths"], c3["page_image_sha256"]):
            require(Path(image_path).is_file(), f"Missing frozen C3 image: {image_path}")
            require(sha_file(Path(image_path)) == expected_sha, f"Frozen C3 image drift: {image_path}")
            image_references += 1
        output_rows.append({
            "sample_id": pop["sample_id"],
            "source_index": pop["source_index"],
            "doc_id": pop["doc_id"],
            "question_sha256": pop["question_hash"],
            "answerable": pop["answerable"],
            "subgroup_tags": pop["subgroup_tags"],
            "c3_page_indices_0_based": pop["ordered_pages"],
            "c3_image_sha256": pop["page_image_sha256"],
            "c3_page_set_sha256": pop["page_set_sha256"],
        })

    bge_manifest = read_json(BGE_MANIFEST)
    require(bge_manifest["cache_aggregate_sha256"] == "86db5ee5dbc95c2bc66ebec7eb9e1aef78d057885d98c5456902432ed4d7bd83", "BGE cache identity mismatch")
    require(len(bge_manifest["cache_file_manifest"]) == 675, "BGE cache file count mismatch")
    for entry in bge_manifest["cache_file_manifest"]:
        path = BGE_CACHE / entry["relative_path"]
        require(path.is_file() and sha_file(path) == entry["sha256"], f"BGE cache drift: {path}")

    hf = Path.home() / ".cache" / "huggingface" / "hub"
    snapshots = {
        "qwen": hf / "models--Qwen--Qwen3-VL-8B-Instruct" / "snapshots" / "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b",
        "bge": hf / "models--BAAI--bge-m3" / "snapshots" / "5617a9f61b028005a4858fdac845db406aefb181",
        "reranker": hf / "models--BAAI--bge-reranker-v2-m3" / "snapshots" / "953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e",
        "colpali_backbone": hf / "models--vidore--colpaligemma-3b-pt-448-base" / "snapshots" / "30ab955d073de4a91dc5a288e8c97226647e3e5a",
        "colpali_adapter_actual": hf / "models--vidore--colpali-v1.2" / "snapshots" / "6e6cf48566f6fbb8eb429a4bf90f39006d703317",
    }
    require(all(path.is_dir() for path in snapshots.values()), "A frozen model snapshot is unavailable")

    manifest = {
        "schema_version": 1,
        "status": "FULL1091_POPULATION_FROZEN_BEFORE_MODEL_OUTPUT",
        "created_utc": now(),
        "dataset": "mayubo2333/MMLongBench-Doc",
        "version": "V1",
        "revision": verification["revision"],
        "samples": 1091,
        "documents": 135,
        "answerable": 847,
        "unanswerable": 244,
        "samples_json_sha256": verification["qa_sha256"],
        "pdf_aggregate_sha256": verification["pdf_aggregate_sha256"],
        "historical_population_manifest_sha256": sha_file(HISTORICAL_POPULATION),
        "historical_sample_order_sha256": population["sample_order_sha256"],
        "sample_list_sha256": canonical_sha([row["sample_id"] for row in output_rows]),
        "gold_answer_fields_present": False,
        "gold_evidence_fields_present": False,
        "rows": output_rows,
    }
    write_json(MANIFEST, manifest)

    config = {
        "schema_version": 1,
        "status": "FROZEN_BEFORE_NEW_MODEL_OUTPUT",
        "created_utc": now(),
        "branch": BRANCH,
        "starting_commit": START_COMMIT,
        "preregistration_commit": prereg_commit,
        "preregistration_sha256": sha_file(PREREG),
        "population_manifest_sha256": sha_file(MANIFEST),
        "dataset": {
            "revision": verification["revision"],
            "samples_json_sha256": verification["qa_sha256"],
            "pdf_aggregate_sha256": verification["pdf_aggregate_sha256"],
            "samples": 1091,
            "documents": 135,
            "answerable": 847,
            "unanswerable": 244,
            "status": "REUSED_EXPOSED",
        },
        "frozen_inputs": file_checks,
        "c3": {"rerun": False, "input_sha256": sha_file(C3), "image_references_verified": image_references},
        "bge": {
            "rerun": False,
            "model": "BAAI/bge-m3",
            "revision": "5617a9f61b028005a4858fdac845db406aefb181",
            "top_k": 20,
            "chunk_tokens": 512,
            "overlap_tokens": 64,
            "cache_aggregate_sha256": bge_manifest["cache_aggregate_sha256"],
        },
        "a3_v2": {
            "span_and_pack_implementation": "imported_from_frozen_files",
            "reranker": "BAAI/bge-reranker-v2-m3",
            "reranker_revision": "953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e",
            "pair_max_length": 512,
            "batch_size": 8,
            "cuda_dtype": "float16",
            "text_content_token_cap": 1024,
        },
        "reader": {
            "model": "Qwen/Qwen3-VL-8B-Instruct",
            "revision": "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b",
            "load_in_4bit": True,
            "quant_type": "nf4",
            "double_quantization": True,
            "compute_dtype": "bfloat16",
            "attention": "sdpa",
            "processor_min_pixels": 200704,
            "processor_max_pixels": 401408,
            "max_new_tokens": 64,
            "do_sample": False,
            "calls_per_query": 1,
        },
        "adapter_metadata_defect": {
            "recorded_39_character_revision": "6e6cf48566f6bb8eb429a4bf90f39006d703317",
            "available_40_character_snapshot": "6e6cf48566f6fbb8eb429a4bf90f39006d703317",
            "execution_impact": "NONE_C3_INPUTS_REUSED_NO_COLPALI_RERUN",
        },
        "comparators": {
            "A0_full_raw_reused": True,
            "A3_full_raw_reused": True,
            "A0_A3_full_generation_rerun": False,
        },
        "firewall": {
            "gold_answers_loaded": False,
            "gold_evidence_loaded": False,
            "external_calls_authorized": False,
            "quality_tuning": False,
        },
        "execution_adapters": {
            "prepare.py_sha256": sha_file(Path(__file__)),
            "run_retrieval.py_sha256": sha_file(HERE / "run_retrieval.py"),
        },
    }
    write_json(CONFIG, config)

    audit = {
        "schema_version": 1,
        "status": "ALL_PREMODEL_INPUTS_VERIFIED",
        "created_utc": now(),
        "branch": BRANCH,
        "head": git("rev-parse", "HEAD"),
        "starting_tag_commit": git("rev-parse", "a3-v2-independent-confirmed-v1^{}"),
        "preregistration_commit": prereg_commit,
        "population": {"qa": 1091, "documents": 135, "answerable": 847, "unanswerable": 244},
        "dataset_pdfs_verified": len(actual_pdfs),
        "c3_rows_verified": len(c3_rows),
        "c3_image_references_verified": image_references,
        "bge_cache_files_verified": len(bge_manifest["cache_file_manifest"]),
        "historical_A0_raw_and_evaluated_verified": True,
        "historical_A3_raw_and_evaluated_verified": True,
        "frozen_code_hashes_verified": True,
        "model_snapshots_available": {key: str(path) for key, path in snapshots.items()},
        "adapter_metadata_defect_disclosed": True,
        "gold_loaded": False,
        "Qwen_calls": 0,
        "external_calls": 0,
        "platform": platform.platform(),
        "python": sys.version,
    }
    write_json(AUDIT, audit)
    print(json.dumps({
        "status": audit["status"],
        "population_manifest_sha256": sha_file(MANIFEST),
        "execution_config_sha256": sha_file(CONFIG),
        "preregistration_commit": prereg_commit,
    }, indent=2))


if __name__ == "__main__":
    main()
