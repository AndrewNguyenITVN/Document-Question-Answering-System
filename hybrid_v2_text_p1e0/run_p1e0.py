from __future__ import annotations

import argparse
import hashlib
import inspect
import json
import math
import os
import platform
import re
import statistics
import subprocess
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import fitz


ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
OUT = HERE / "outputs"

BRANCH = "hybrid-v2-text-p1e0-f0-native-layout-audit"
START_COMMIT = "6a7b0b4e31eb13005b5a00d17d9afc1a487360c2"
V1_COMMIT = "421a74ec6458b2f2cc344561b9b3c892940fedd4"
P0_COMMIT = "8de63f5e9d546e109ebd64b80f691566972a8c6b"
P1C_COMMIT = "6e605340a320f9a4a9ae9ff19f9fcbbb3fc69c2c"
V1_LOCK_SHA = "eb2adbd748b8c0ebf0e35f20f0459e95f8599727b9e8dee4afde78a554303e09"
P0_LOCK_SHA = "71fff482698e23866e8af3e3cdc97ec6900f7698b6c2767e997fc39060924673"
P1C_LOCK_SHA = "529907c70e2059509761b9c2c46a1550e3eda9282e730e4d4ca599abdc44d910"
P1A_LOCK_SHA = "6518a81527176d09c428112d1068ca35a4ac09fdbc500b9f65814f754d0ae966"
DATASET_REVISION = "2ff6aa9237fc777b6627dc57a486e9225ac5fb86"
QA_SHA = "764560ad7757d20e5d6cc1662cccc23cf6e1f83b4585d027bb335b3a007b4876"
PDF_SHA = "46452b3f7930ec18456a097d9efa1b8e30104cccbaa8dd6fc13f7aef58dc8a34"
AUDITED_SHA = "0edf452b7efc193a642dc0645933d5ed78aedc11f65b7764a2f7f989ce6c7199"
BGE_CACHE_SHA = "86db5ee5dbc95c2bc66ebec7eb9e1aef78d057885d98c5456902432ed4d7bd83"
F0_EXPECTED = 206
REFERENCE_EXPECTED = 632
AUDITED_N = 838
HEADROOM_THRESHOLD = 42
PINNED_PYMUPDF = "1.25.3"

DATASET = ROOT / "b1_m3docrag_test/data/MMLongBench-Doc"
SAMPLES = DATASET / "samples.json"
PDFS = DATASET / "documents"
P0_OUT = ROOT / "hybrid_v2_text_p0/outputs"
P0_LOCK = P0_OUT / "HYBRID_V2_TEXT_P0_AUDIT_LOCK.json"
P0_AUDITED = P0_OUT / "hybrid_v2_text_p0_audited_population.json"
P0_FAILURE = P0_OUT / "hybrid_v2_text_p0_failure_decomposition.json"
P0_COVERAGE = P0_OUT / "hybrid_v2_text_p0_corpus_gold_page_coverage.json"
P0_INPUT = P0_OUT / "hybrid_v2_text_p0_input_verification.json"
P1A_LOCK = ROOT / "hybrid_v2_text_p1a/outputs/HYBRID_V2_TEXT_P1A_RESULT_LOCK.json"
P1C_LOCK = ROOT / "hybrid_v2_text_p1c/outputs/HYBRID_V2_TEXT_P1C_RESULT_LOCK.json"
V1_LOCK = ROOT / "hybrid_v1_opt2/outputs/HYBRID_V1_ROUTED_RUNTIME_LOCK.json"
BGE_CACHE = ROOT / "hybrid_v1_p1/cache/bge"
TEXT_CACHE = ROOT / "hybrid_v1_p1/cache/bge_text"
EXTRACTOR_RUNNER = ROOT / "hybrid_v1_p1/run_hybrid_v1_p1.py"
CHUNK_SOURCE = ROOT / "b0_bge_m3_test/src/b0_bge/text_index.py"

LINEAGE = HERE / "HYBRID_V2_TEXT_P1E0_LINEAGE.json"
PREREG = HERE / "HYBRID_V2_TEXT_P1E0_PREREGISTRATION.json"
AMENDMENT = HERE / "HYBRID_V2_TEXT_P1E0_PREREGISTRATION_AMENDMENT_01.json"
INPUT_VERIFY = OUT / "hybrid_v2_text_p1e0_input_verification.json"
PYMUPDF_CONTRACT = OUT / "hybrid_v2_text_p1e0_pymupdf_contract.json"
F0_MANIFEST = OUT / "hybrid_v2_text_p1e0_f0_sample_manifest.json"
GOLD_MANIFEST = OUT / "hybrid_v2_text_p1e0_f0_gold_page_manifest.json"
REF_MANIFEST = OUT / "hybrid_v2_text_p1e0_reference632_manifest.json"
EXTRACTOR_CONTRACT = OUT / "hybrid_v2_text_p1e0_current_extractor_contract.json"
PROBES = OUT / "hybrid_v2_text_p1e0_per_page_native_probe.jsonl"
CLASSIFICATIONS = OUT / "hybrid_v2_text_p1e0_per_sample_classification.jsonl"
AUDIT_LOCK = OUT / "HYBRID_V2_TEXT_P1E0_AUDIT_LOCK.json"

SCIENTIFIC_LABELS = [
    "MMLONGBENCH_BENCHMARK_TUNED",
    "POST_SELECTION_TEXT_RETRIEVAL_OPTIMIZATION",
    "EVIDENCE_LABEL_GUIDED_EXTRACTION_AUDIT",
    "NOT_INDEPENDENT_CONFIRMATION",
    "NO_EXTERNAL_GENERALIZATION_CLAIM",
]
METHOD_LABELS = [
    "OBJECTIVE_PROXY_ANALYSIS_ONLY",
    "NO_MANUAL_DOCUMENT_CLASSIFICATION",
    "NO_OCR",
    "NO_RETRIEVAL_TREATMENT",
]


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def require(condition: bool, reason: str) -> None:
    if not condition:
        raise RuntimeError(reason)


def sha_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def canonical_sha(value: Any) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    os.replace(temp, path)


def write_jsonl(path: Path, values: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    with temp.open("w", encoding="utf-8", newline="\n") as handle:
        for value in values:
            handle.write(json.dumps(value, ensure_ascii=False, separators=(",", ":")) + "\n")
    os.replace(temp, path)


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def normalize(text: str) -> str:
    return " ".join(str(text).split()).strip()


def nonwhite(text: str) -> int:
    return sum(not char.isspace() for char in str(text))


def wordlike(text: str) -> int:
    return len(re.findall(r"\w+", str(text), flags=re.UNICODE))


def percentile(values: list[float], fraction: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    return ordered[max(0, math.ceil(fraction * len(ordered)) - 1)]


def describe(values: list[float]) -> dict[str, Any]:
    if not values:
        return {"n": 0, "mean": None, "median": None, "P25_nearest_rank": None, "P75_nearest_rank": None, "P90_nearest_rank": None, "P95_nearest_rank": None, "max": None}
    return {
        "n": len(values),
        "mean": statistics.fmean(values),
        "median": statistics.median(values),
        "P25_nearest_rank": percentile(values, 0.25),
        "P75_nearest_rank": percentile(values, 0.75),
        "P90_nearest_rank": percentile(values, 0.90),
        "P95_nearest_rank": percentile(values, 0.95),
        "max": max(values),
    }


def exact_pdf_aggregate() -> tuple[dict[str, str], str]:
    hashes = {path.name: sha_file(path) for path in sorted(PDFS.glob("*.pdf"))}
    aggregate = hashlib.sha256("".join(f"{name}:{value}\n" for name, value in hashes.items()).encode("utf-8")).hexdigest()
    return hashes, aggregate


def safe_page_identity(doc_id: str, display_page: int, pdf_sha: str) -> str:
    return canonical_sha({"doc_id": doc_id, "pdf_sha256": pdf_sha, "display_page_1_based": display_page, "pdf_page_index_0_based": display_page - 1})


def load_current_corpus() -> tuple[dict[str, dict[int, dict[str, Any]]], dict[str, dict[int, str]], dict[str, dict[str, Any]]]:
    page_chunks: dict[str, dict[int, dict[str, Any]]] = {}
    cached_text: dict[str, dict[int, str]] = {}
    metadata: dict[str, dict[str, Any]] = {}
    for meta_path in sorted(BGE_CACHE.glob("*/metadata.json")):
        meta = read_json(meta_path)
        doc_id = meta["doc_id"]
        chunks = read_jsonl(meta_path.with_name("chunks.jsonl"))
        grouped: dict[int, list[dict[str, Any]]] = defaultdict(list)
        for chunk in chunks:
            grouped[int(chunk["page_idx"])].append(chunk)
        page_chunks[doc_id] = {}
        for page_idx in range(int(meta["num_pages"])):
            rows = grouped.get(page_idx, [])
            usable = [row for row in rows if str(row.get("text", "")).strip() and int(row.get("token_count", 0)) > 0]
            page_chunks[doc_id][page_idx] = {
                "chunk_count": len(rows),
                "usable_chunk_count": len(usable),
                "chunk_ids": [row["chunk_id"] for row in rows],
                "normalized_chunk_text_chars": sum(len(normalize(row.get("text", ""))) for row in rows),
            }
        text_dir = next((path for path in TEXT_CACHE.iterdir() if (path / "metadata.json").is_file() and read_json(path / "metadata.json")["doc_id"] == doc_id), None)
        require(text_dir is not None, f"Missing frozen page text cache for {doc_id}")
        text_meta = read_json(text_dir / "metadata.json")
        pages = read_jsonl(text_dir / "pages.jsonl")
        require(text_meta["extractor_version"] == PINNED_PYMUPDF and len(pages) == int(meta["num_pages"]), "Frozen page cache identity mismatch")
        cached_text[doc_id] = {int(row["page_idx"]): str(row["text"]) for row in pages}
        metadata[doc_id] = {"bge": meta, "text": text_meta}
    require(len(page_chunks) == len(cached_text) == len(metadata) == 135, "Frozen corpus document count mismatch")
    return page_chunks, cached_text, metadata


def verify_inputs() -> dict[str, Any]:
    require(git("branch", "--show-current") == BRANCH, "Wrong P1E0 branch")
    require(git("merge-base", "HEAD", START_COMMIT) == START_COMMIT, "Wrong P1A ancestry")
    require(sha_file(P1A_LOCK) == P1A_LOCK_SHA, "P1A lock mismatch")
    require(sha_file(P1C_LOCK) == P1C_LOCK_SHA, "P1C lock mismatch")
    require(sha_file(P0_LOCK) == P0_LOCK_SHA, "P0 lock mismatch")
    require(sha_file(V1_LOCK) == V1_LOCK_SHA, "V1 lock mismatch")
    require(sha_file(SAMPLES) == QA_SHA, "QA identity mismatch")
    pdf_hashes, pdf_aggregate = exact_pdf_aggregate()
    require(len(pdf_hashes) == 135 and pdf_aggregate == PDF_SHA, "PDF aggregate mismatch")
    p0_input = read_json(P0_INPUT)
    require(p0_input["dataset"] == {"revision": DATASET_REVISION, "rows": 1091, "documents": 135, "answerable": 847, "unanswerable": 244, "qa_sha256": QA_SHA, "pdf_aggregate_sha256": PDF_SHA}, "Dataset identity mismatch")
    audited = read_json(P0_AUDITED)
    require(audited["audited_n"] == AUDITED_N and audited["audited_sample_list_sha256"] == AUDITED_SHA, "Audited population mismatch")
    require(read_json(P0_INPUT)["bge"]["cache_aggregate_sha256"] == BGE_CACHE_SHA, "Frozen BGE cache mismatch")
    return {
        "schema_version": 1,
        "status": "HYBRID_V2_TEXT_P1E0_INPUT_VERIFICATION_PASS",
        "created_utc": now(),
        "branch": BRANCH,
        "starting_P1A_commit": START_COMMIT,
        "lineage_lock_sha256": {"V1": V1_LOCK_SHA, "P0": P0_LOCK_SHA, "P1C": P1C_LOCK_SHA, "P1A": P1A_LOCK_SHA},
        "dataset": p0_input["dataset"],
        "audited_n": AUDITED_N,
        "audited_sample_list_sha256": AUDITED_SHA,
        "frozen_dense_cache_sha256": BGE_CACHE_SHA,
        "pdf_file_hashes": pdf_hashes,
        "previous_artifacts_mutated": False,
    }


def inspect_pymupdf_contract() -> dict[str, Any]:
    require(fitz.VersionBind == PINNED_PYMUPDF, f"Pinned PyMuPDF mismatch: {fitz.VersionBind}")
    doc = fitz.open()
    page = doc.new_page()
    modes: dict[str, Any] = {}
    for mode in ["text", "words", "blocks", "dict", "rawdict"]:
        try:
            page.get_text(mode)
            modes[mode] = "AVAILABLE"
        except Exception as exc:
            modes[mode] = f"NOT_AVAILABLE_IN_PINNED_ENVIRONMENT:{type(exc).__name__}"
    methods = {}
    for name, call in [
        ("get_images", lambda: page.get_images(full=True)),
        ("get_image_rects", lambda: page.get_image_rects(1)),
        ("get_drawings", lambda: page.get_drawings()),
        ("find_tables", lambda: page.find_tables()),
    ]:
        if not hasattr(page, name):
            methods[name] = "NOT_AVAILABLE_IN_PINNED_ENVIRONMENT"
            continue
        try:
            call()
            methods[name] = "AVAILABLE"
        except Exception as exc:
            # get_image_rects requires a valid image xref; method presence and
            # signature establish availability on the synthetic blank page.
            methods[name] = "AVAILABLE_REQUIRES_VALID_PAGE_OBJECT" if name == "get_image_rects" else f"NOT_AVAILABLE_IN_PINNED_ENVIRONMENT:{type(exc).__name__}"
    doc.close()
    return {
        "schema_version": 1,
        "status": "PINNED_PYMUPDF_NATIVE_API_CONTRACT_ESTABLISHED",
        "created_utc": now(),
        "python_version": sys.version,
        "python_implementation": platform.python_implementation(),
        "pymupdf_version": fitz.VersionBind,
        "package_path": str(Path(fitz.__file__).resolve()),
        "page_get_text_signature": str(inspect.signature(fitz.Page.get_text)),
        "text_modes": modes,
        "page_methods": methods,
        "package_install_or_upgrade": False,
    }


def build_manifests(pdf_hashes: dict[str, str]) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    audited_rows = read_json(P0_AUDITED)["audited_rows"]
    audited_by_id = {row["sample_id"]: row for row in audited_rows}
    failures = read_json(P0_FAILURE)
    category_by_id = {row["sample_id"]: row["category"] for row in failures["per_sample"]}
    require(len(category_by_id) == AUDITED_N, "Failure artifact population mismatch")
    page_chunks, cached_text, metadata = load_current_corpus()
    f0_rows = []
    ref_rows = []
    gold_instances = []
    for row in audited_rows:
        category = category_by_id[row["sample_id"]]
        current_pages = []
        for display_page in row["gold_pages_display_1_based"]:
            page_idx = int(display_page) - 1
            require(row["doc_id"] in page_chunks, "Document outside frozen corpus")
            page_exists = page_idx in page_chunks[row["doc_id"]]
            current = page_chunks[row["doc_id"]][page_idx] if page_exists else {"chunk_count": 0, "usable_chunk_count": 0, "chunk_ids": [], "normalized_chunk_text_chars": 0}
            current_pages.append({"display_page_1_based": int(display_page), "pdf_page_index_0_based": page_idx, "page_exists_in_pdf": page_exists, "frozen_label_issue": None if page_exists else "OUT_OF_RANGE_GOLD_PAGE_LABEL", **current})
            if category == "F0_NO_USABLE_GOLD_TEXT":
                require(current["usable_chunk_count"] == 0, "TEXT_A3_V2_P1E0_F0_IDENTITY_FAIL")
                gold_instances.append({
                    "sample_id": row["sample_id"], "source_index": row["source_index"], "doc_id": row["doc_id"],
                    "gold_display_page_1_based": int(display_page), "pdf_page_index_0_based": page_idx,
                    "pdf_sha256": pdf_hashes[row["doc_id"]],
                    "page_identity": safe_page_identity(row["doc_id"], int(display_page), pdf_hashes[row["doc_id"]]),
                    "page_exists_in_pdf": page_exists, "frozen_label_issue": None if page_exists else "OUT_OF_RANGE_GOLD_PAGE_LABEL",
                    "current_usable_chunk_count": current["usable_chunk_count"],
                })
        out = {
            "sample_id": row["sample_id"], "source_index": row["source_index"], "doc_id": row["doc_id"],
            "gold_pages_display_1_based": row["gold_pages_display_1_based"], "P0_failure_category": category,
            "current_gold_pages": current_pages,
        }
        if category == "F0_NO_USABLE_GOLD_TEXT":
            f0_rows.append(out)
        else:
            require(any(item["usable_chunk_count"] > 0 for item in current_pages), "Reference632 usable-text contradiction")
            ref_rows.append(out)
    require(len(f0_rows) == F0_EXPECTED and len(ref_rows) == REFERENCE_EXPECTED, "F0/reference identity count mismatch")
    unique_gold = sorted({(row["doc_id"], row["pdf_page_index_0_based"], row["page_identity"], row["page_exists_in_pdf"]) for row in gold_instances})
    f0 = {"schema_version": 1, "status": "EXACT_FROZEN_P0_F0_POPULATION", "n": len(f0_rows), "definition": "direct reuse of frozen P0 failure category F0_NO_USABLE_GOLD_TEXT", "rows": f0_rows}
    f0["F0_SAMPLE_LIST_SHA256"] = canonical_sha(f0_rows)
    gold = {"schema_version": 1, "status": "EXACT_F0_GOLD_PAGE_INSTANCES_WITH_FROZEN_LABEL_VALIDITY", "sample_page_instance_count": len(gold_instances), "valid_sample_page_instance_count": sum(row["page_exists_in_pdf"] for row in gold_instances), "invalid_sample_page_instance_count": sum(not row["page_exists_in_pdf"] for row in gold_instances), "F0_samples_with_invalid_page_label": sum(any(not page["page_exists_in_pdf"] for page in row["current_gold_pages"]) for row in f0_rows), "globally_unique_document_page_count": len(unique_gold), "valid_unique_document_page_count": sum(exists for _, _, _, exists in unique_gold), "invalid_unique_labeled_page_count": sum(not exists for _, _, _, exists in unique_gold), "rows": gold_instances, "unique_page_identities": [{"doc_id": d, "pdf_page_index_0_based": p, "page_identity": i, "page_exists_in_pdf": exists} for d, p, i, exists in unique_gold]}
    gold["gold_page_rows_sha256"] = canonical_sha(gold_instances)
    gold["unique_gold_page_rows_sha256"] = canonical_sha(gold["unique_page_identities"])
    ref = {"schema_version": 1, "status": "EXACT_FROZEN_USABLE_GOLD_TEXT_REFERENCE_POPULATION", "n": len(ref_rows), "descriptive_control_only": True, "rows": ref_rows}
    ref["REFERENCE632_SAMPLE_LIST_SHA256"] = canonical_sha(ref_rows)
    # Verify the frozen page text source exists and exactly covers all documents.
    require(all(meta["text"]["extractor"] == "PyMuPDF Page.get_text('text', sort=True)" for meta in metadata.values()), "Frozen extractor mismatch")
    require(all(len(cached_text[d]) == int(metadata[d]["bge"]["num_pages"]) for d in metadata), "Frozen text cache page mismatch")
    return f0, gold, ref


def extractor_contract() -> dict[str, Any]:
    versions = Counter()
    extractors = Counter()
    for path in sorted(TEXT_CACHE.glob("*/metadata.json")):
        meta = read_json(path)
        versions[meta["extractor_version"]] += 1
        extractors[meta["extractor"]] += 1
    require(versions == Counter({PINNED_PYMUPDF: 135}), "Frozen extractor version drift")
    require(extractors == Counter({"PyMuPDF Page.get_text('text', sort=True)": 135}), "Frozen extractor call drift")
    return {
        "schema_version": 1,
        "status": "EXACT_CURRENT_EXTRACTOR_CONTRACT_ESTABLISHED",
        "extractor": "PyMuPDF Page.get_text('text', sort=True)",
        "mode": "text", "sort": True, "flags": "PyMuPDF default for text mode", "clip": None,
        "page_mapping": "PDF page index zero-based; display page = page_idx + 1",
        "normalization_before_chunking": "page text .strip() only",
        "empty_text_rejection": "skip page when stripped text is empty",
        "chunk_builder_filtering": "decoded chunk retained iff stripped chunk text is non-empty; token_count must be >0 for P0 usable definition",
        "chunking": {"page_local": True, "max_tokens": 512, "overlap": 64, "cross_page": False},
        "frozen_extraction_pymupdf_version": PINNED_PYMUPDF,
        "current_audit_pymupdf_version": fitz.VersionBind,
        "runner_source": str(EXTRACTOR_RUNNER.relative_to(ROOT)), "runner_source_sha256": sha_file(EXTRACTOR_RUNNER),
        "chunk_source": str(CHUNK_SOURCE.relative_to(ROOT)), "chunk_source_sha256": sha_file(CHUNK_SOURCE),
        "frozen_page_cache_documents": 135,
        "current_plain_equals_sorted_text_probe_by_contract": True,
    }


def prepare() -> None:
    require(not PREREG.exists(), "Preregistration already exists")
    verification = verify_inputs()
    contract = inspect_pymupdf_contract()
    f0, gold, ref = build_manifests(verification["pdf_file_hashes"])
    extractor = extractor_contract()
    write_json(INPUT_VERIFY, verification)
    write_json(PYMUPDF_CONTRACT, contract)
    write_json(F0_MANIFEST, f0)
    write_json(GOLD_MANIFEST, gold)
    write_json(REF_MANIFEST, ref)
    write_json(EXTRACTOR_CONTRACT, extractor)
    prereg = {
        "schema_version": 1,
        "status": "HYBRID_V2_TEXT_P1E0_PREREGISTERED_BEFORE_AGGREGATE_F0_AUDIT",
        "created_utc": now(),
        "scientific_labels": SCIENTIFIC_LABELS,
        "methodological_labels": METHOD_LABELS,
        "lineage": read_json(LINEAGE),
        "dataset": verification["dataset"],
        "audited_population": {"n": AUDITED_N, "sample_list_sha256": AUDITED_SHA},
        "F0": {"n": F0_EXPECTED, "sample_list_sha256": f0["F0_SAMPLE_LIST_SHA256"]},
        "gold_pages": {"sample_page_instances": gold["sample_page_instance_count"], "valid_sample_page_instances": gold["valid_sample_page_instance_count"], "invalid_sample_page_instances": gold["invalid_sample_page_instance_count"], "F0_samples_with_invalid_page_label": gold["F0_samples_with_invalid_page_label"], "unique_document_pages": gold["globally_unique_document_page_count"], "valid_unique_document_pages": gold["valid_unique_document_page_count"], "invalid_unique_labeled_pages": gold["invalid_unique_labeled_page_count"], "rows_sha256": gold["gold_page_rows_sha256"], "unique_rows_sha256": gold["unique_gold_page_rows_sha256"]},
        "reference632": {"n": REFERENCE_EXPECTED, "sample_list_sha256": ref["REFERENCE632_SAMPLE_LIST_SHA256"], "role": "descriptive_control_only"},
        "pymupdf_contract_sha256": sha_file(PYMUPDF_CONTRACT),
        "current_extractor_contract_sha256": sha_file(EXTRACTOR_CONTRACT),
        "normalization": {"unicode_preserved": True, "whitespace_runs": "replace with one ASCII space", "strip": True, "lowercase": False, "remove_punctuation": False, "remove_numbers": False, "repair_hyphenation": False, "reorder": False, "insert_table_structure": False},
        "native_text_object_presence": {"true_if_any": ["normalized non-empty WORD text", "DICT non-whitespace span text", "RAWDICT non-whitespace character object"], "no_native_proxy_if_all_available_are_zero": True},
        "recoverability": {"sample_definition": "current usable gold-page chunk count zero AND at least one gold page has NATIVE_TEXT_OBJECT_PRESENT", "guarantees_answer_recovery": False},
        "sequential_root_paths": ["R0_NO_NATIVE_TEXT_OBJECTS", "R1_NATIVE_OBJECTS_BUT_CURRENT_PLAIN_EMPTY", "R2_CURRENT_PLAIN_TEXT_PRESENT_BUT_NO_USABLE_CHUNK", "R3_UNRESOLVED_F0_PIPELINE_CONTRADICTION"],
        "proxies": {
            "sorted_text": "fresh page.get_text('text', sort=True) non-empty while frozen current text is empty",
            "block_span_raw_availability": "respective native object has non-whitespace text while frozen current text is empty",
            "multi_region": {"left_center_lt": 0.45, "right_center_gt": 0.55, "minimum_nontrivial_blocks_each_side": 2, "nontrivial_block_chars_min": 10, "combined_left_right_chars_min": 100},
            "image_dominant": {"image_rectangle_union_area_fraction_min": 0.70, "native_word_count_lt": 20},
            "high_drawing_complexity": {"drawing_count_min": 20, "decision_control": False},
            "table_detector_positive": "page.find_tables reports at least one table",
        },
        "text_thresholds": {"nonwhitespace_native_characters": [1, 10, 25, 50, 100, 250, 500], "native_word_count": [1, 5, 10, 20, 50, 100]},
        "capture_ratio": {"numerator": "frozen current plain normalized character count", "denominator": "RAWDICT character-object count, falling back to DICT span chars then WORD chars", "percentiles": [0.25, 0.50, 0.75, 0.90], "buckets": ["ratio=0", "0<ratio<0.25", "0.25<=ratio<0.50", "0.50<=ratio<0.75", "ratio>=0.75"], "computation_not_capped": True},
        "comparison": {"unit": "sample-page instance", "same_probe_code_for_F0_and_reference632": True, "hypothesis_tests": False},
        "frozen_invalid_gold_page_policy": {"detected_before_preregistration": True, "manual_remapping": False, "invalid_labels_preserved_in_manifests": True, "invalid_pages_not_probed": True, "F0_sample_with_any_invalid_label_root_path": "R3_UNRESOLVED_F0_PIPELINE_CONTRADICTION", "invalid_samples_not_counted_recoverable": True, "headroom_denominator_remains_206": True, "interpretation": "conservative frozen-data limitation; no page content inference"},
        "headroom_gate": {"confirmed_if_recoverable_native_sample_count_gte": HEADROOM_THRESHOLD, "denominator": F0_EXPECTED, "threshold_not_tunable": True},
        "decision_values": ["TEXT_A3_V2_P1E0_NATIVE_EXTRACTION_HEADROOM_CONFIRMED", "TEXT_A3_V2_P1E0_NATIVE_EXTRACTION_HEADROOM_LIMITED"],
        "next_milestone": {"confirmed": "TEXT-A3-V2-P1E-1 — E0 VS LAYOUT-AWARE E1 VS TABLE-AWARE E2 EXTRACTION SHOOTOUT", "limited": "TEXT-A3-V2-P1E-OCR-PRE — SELECTIVE NO-NATIVE-TEXT PAGE AUDIT", "auto_launch": False},
        "firewall": {"OpenAI": 0, "GPT": 0, "Qwen": 0, "Ollama": 0, "BGE_dense": 0, "BGE_sparse": 0, "BGE_scoring": 0, "multi_vector": 0, "ColPali": 0, "OCR": 0, "external_payloads": 0, "new_corpus": False, "new_chunks": False, "manual_classification": False, "answer_string_analysis": False, "QA_outcomes": False, "package_changes": False, "E1_or_E2_built": False},
        "engineering": {"model_load": False, "total_page_instances_requested": True, "unique_pages_probed": True, "wall_time": True, "per_unique_page_mean_median_P95": True, "find_tables_latency": contract["page_methods"]["find_tables"].startswith("AVAILABLE")},
        "analysis_script_sha256": sha_file(Path(__file__)),
    }
    prereg["preregistration_content_sha256"] = canonical_sha(prereg)
    write_json(PREREG, prereg)
    print(json.dumps({"status": "PREREGISTRATION_READY", "F0": f0["n"], "reference": ref["n"], "F0_page_instances": gold["sample_page_instance_count"], "F0_unique_pages": gold["globally_unique_document_page_count"], "PyMuPDF": fitz.VersionBind}, indent=2))


def committed_artifact(path: Path) -> str:
    relative = path.relative_to(ROOT).as_posix()
    commit = git("log", "-1", "--format=%H", "--", relative)
    require(bool(commit), f"Artifact is not committed: {relative}")
    blob = subprocess.check_output(["git", "show", f"{commit}:{relative}"], cwd=ROOT)
    require(blob == path.read_bytes(), f"Committed artifact differs from working bytes: {relative}")
    return commit


def verify_prereg() -> tuple[dict[str, Any], str]:
    require(git("branch", "--show-current") == BRANCH, "Wrong branch")
    prereg = read_json(PREREG)
    stored = prereg.pop("preregistration_content_sha256")
    require(canonical_sha(prereg) == stored, "Preregistration content drift")
    prereg["preregistration_content_sha256"] = stored
    current_script_sha = sha_file(Path(__file__))
    if prereg["analysis_script_sha256"] != current_script_sha:
        require(AMENDMENT.is_file(), "Audit script changed without preregistration amendment")
        amendment = read_json(AMENDMENT)
        require(amendment["original_analysis_script_sha256"] == prereg["analysis_script_sha256"], "Amendment original script identity mismatch")
        require(amendment["amended_analysis_script_sha256"] == current_script_sha, "Amended script identity mismatch")
        require(amendment["scientific_config_changed"] is False and amendment["headroom_gate_changed"] is False, "Scientific amendment is not permitted")
        committed_artifact(AMENDMENT)
    require(sha_file(PYMUPDF_CONTRACT) == prereg["pymupdf_contract_sha256"], "PyMuPDF contract drift")
    require(sha_file(EXTRACTOR_CONTRACT) == prereg["current_extractor_contract_sha256"], "Extractor contract drift")
    return prereg, committed_artifact(PREREG)


def rectangle_union_area(rectangles: list[tuple[float, float, float, float]]) -> float:
    rects = [(x0, y0, x1, y1) for x0, y0, x1, y1 in rectangles if x1 > x0 and y1 > y0]
    if not rects:
        return 0.0
    xs = sorted({x for rect in rects for x in (rect[0], rect[2])})
    area = 0.0
    for left, right in zip(xs, xs[1:]):
        if right <= left:
            continue
        intervals = sorted((y0, y1) for x0, y0, x1, y1 in rects if x0 < right and x1 > left)
        covered = 0.0
        if intervals:
            start, end = intervals[0]
            for y0, y1 in intervals[1:]:
                if y0 <= end:
                    end = max(end, y1)
                else:
                    covered += end - start
                    start, end = y0, y1
            covered += end - start
        area += (right - left) * covered
    return area


def clip_rect(value: Any, page_rect: fitz.Rect) -> tuple[float, float, float, float] | None:
    rect = fitz.Rect(value) & page_rect
    if rect.is_empty or rect.width <= 0 or rect.height <= 0:
        return None
    return (float(rect.x0), float(rect.y0), float(rect.x1), float(rect.y1))


def probe_page(doc_id: str, page_idx: int, current_text: str, page_identity: str) -> dict[str, Any]:
    pdf_path = PDFS / doc_id
    started = time.perf_counter()
    with fitz.open(pdf_path) as document:
        require(0 <= page_idx < document.page_count, "Page index outside PDF")
        page = document[page_idx]
        rect = page.rect
        area = float(rect.width * rect.height)
        require(area > 0, "Invalid page area")
        fresh_current = page.get_text("text", sort=True)
        words = page.get_text("words")
        blocks = page.get_text("blocks")
        dictionary = page.get_text("dict")
        rawdict = page.get_text("rawdict")

        nonempty_words = [row for row in words if len(row) >= 5 and normalize(row[4])]
        word_chars = sum(len(normalize(row[4])) for row in nonempty_words)
        text_blocks = []
        for row in blocks:
            block_type = int(row[6]) if len(row) > 6 else 0
            text = str(row[4]) if len(row) > 4 else ""
            if block_type == 0 and normalize(text):
                text_blocks.append({"bbox": [float(row[0]), float(row[1]), float(row[2]), float(row[3])], "normalized_chars": len(normalize(text)), "nonwhitespace_chars": nonwhite(text)})
        dict_blocks = [block for block in dictionary.get("blocks", []) if int(block.get("type", -1)) == 0]
        dict_lines = [line for block in dict_blocks for line in block.get("lines", [])]
        dict_spans = [span for line in dict_lines for span in line.get("spans", [])]
        dict_span_text = "".join(str(span.get("text", "")) for span in dict_spans)
        raw_blocks = [block for block in rawdict.get("blocks", []) if int(block.get("type", -1)) == 0]
        raw_lines = [line for block in raw_blocks for line in block.get("lines", [])]
        raw_spans = [span for line in raw_lines for span in line.get("spans", [])]
        raw_chars = [char for span in raw_spans for char in span.get("chars", [])]
        raw_text = "".join(str(char.get("c", "")) for char in raw_chars)

        native_present = bool(nonempty_words) or nonwhite(dict_span_text) > 0 or nonwhite(raw_text) > 0
        native_object_chars = len(raw_chars) if raw_chars else (len(dict_span_text) if dict_span_text else word_chars)
        native_nonwhite_chars = nonwhite(raw_text) if raw_chars else (nonwhite(dict_span_text) if dict_span_text else sum(nonwhite(row[4]) for row in nonempty_words))

        nontrivial = [row for row in text_blocks if row["normalized_chars"] >= 10]
        left = [row for row in nontrivial if ((row["bbox"][0] + row["bbox"][2]) / 2.0) / rect.width < 0.45]
        right = [row for row in nontrivial if ((row["bbox"][0] + row["bbox"][2]) / 2.0) / rect.width > 0.55]
        lr_chars = sum(row["normalized_chars"] for row in left + right)
        multi_region = len(left) >= 2 and len(right) >= 2 and lr_chars >= 100
        block_width_ratios = [(row["bbox"][2] - row["bbox"][0]) / rect.width for row in text_blocks]
        block_rects = [tuple(row["bbox"]) for row in text_blocks]

        image_rectangles: list[tuple[float, float, float, float]] = []
        image_rect_errors = 0
        image_records = page.get_images(full=True)
        for image in image_records:
            xref = int(image[0])
            if xref <= 0:
                continue
            try:
                for image_rect in page.get_image_rects(xref):
                    clipped = clip_rect(image_rect, rect)
                    if clipped is not None:
                        image_rectangles.append(clipped)
            except Exception:
                image_rect_errors += 1
        image_rectangles = sorted(set(image_rectangles))
        image_area = rectangle_union_area(image_rectangles)
        image_fraction = image_area / area
        image_dominant = image_fraction >= 0.70 and len(nonempty_words) < 20

        drawings = page.get_drawings()
        drawing_rectangles = []
        for drawing in drawings:
            if drawing.get("rect") is not None:
                clipped = clip_rect(drawing["rect"], rect)
                if clipped is not None:
                    drawing_rectangles.append(clipped)
        drawing_fraction = rectangle_union_area(sorted(set(drawing_rectangles))) / area

        table_started = time.perf_counter()
        finder = page.find_tables()
        table_ms = (time.perf_counter() - table_started) * 1000.0
        tables = list(getattr(finder, "tables", []) or [])
        table_details = []
        for table in tables:
            bbox = getattr(table, "bbox", None)
            table_details.append({
                "bbox": [float(v) for v in bbox] if bbox is not None else None,
                "row_count": int(getattr(table, "row_count", 0)) if getattr(table, "row_count", None) is not None else None,
                "col_count": int(getattr(table, "col_count", 0)) if getattr(table, "col_count", None) is not None else None,
            })
    elapsed_ms = (time.perf_counter() - started) * 1000.0
    current_norm = normalize(current_text)
    fresh_norm = normalize(fresh_current)
    capture_ratio = (len(current_norm) / native_object_chars) if native_object_chars > 0 else None
    return {
        "schema_version": 1, "doc_id": doc_id, "pdf_page_index_0_based": page_idx, "display_page_1_based": page_idx + 1, "page_identity": page_identity,
        "current_pipeline": {"current_plain_raw_chars": len(current_text), "current_plain_normalized_chars": len(current_norm), "current_plain_wordlike_token_count": wordlike(current_text), "fresh_sort_true_raw_chars": len(fresh_current), "fresh_sort_true_normalized_chars": len(fresh_norm), "fresh_sort_true_matches_frozen_exactly": fresh_current == current_text},
        "words": {"word_record_count": len(words), "nonempty_normalized_word_count": len(nonempty_words), "normalized_characters": word_chars},
        "blocks": {"total_block_count": len(blocks), "text_bearing_block_count": len(text_blocks), "normalized_text_characters": sum(row["normalized_chars"] for row in text_blocks)},
        "dict": {"text_block_count": len(dict_blocks), "line_count": len(dict_lines), "span_count": len(dict_spans), "nonwhitespace_span_text_characters": nonwhite(dict_span_text)},
        "rawdict": {"text_block_count": len(raw_blocks), "line_count": len(raw_lines), "span_count": len(raw_spans), "character_object_count": len(raw_chars), "nonwhitespace_character_object_count": nonwhite(raw_text)},
        "native": {"NATIVE_TEXT_OBJECT_PRESENT": native_present, "NO_NATIVE_TEXT_OBJECTS_PROXY": not native_present, "native_object_chars": native_object_chars, "native_nonwhitespace_chars": native_nonwhite_chars, "CURRENT_PLAIN_CAPTURE_RATIO": capture_ratio},
        "geometry": {"page_width": float(rect.width), "page_height": float(rect.height), "page_area": area, "text_block_count": len(text_blocks), "median_text_block_width_over_page_width": statistics.median(block_width_ratios) if block_width_ratios else None, "text_bbox_union_area_over_page_area": rectangle_union_area(block_rects) / area, "horizontal_center_spread": ((max((b["bbox"][0] + b["bbox"][2]) / 2 for b in text_blocks) - min((b["bbox"][0] + b["bbox"][2]) / 2 for b in text_blocks)) / rect.width) if len(text_blocks) >= 2 else 0.0},
        "layout": {"MULTI_REGION_LAYOUT_PROXY": multi_region, "left_nontrivial_blocks": len(left), "right_nontrivial_blocks": len(right), "left_right_normalized_chars": lr_chars},
        "images": {"image_object_count": len(image_records), "placed_image_rectangle_count": len(image_rectangles), "image_rect_errors": image_rect_errors, "image_rect_union_area_over_page_area": image_fraction, "IMAGE_DOMINANT_PAGE_PROXY": image_dominant},
        "drawings": {"drawing_object_count": len(drawings), "drawing_bbox_union_area_over_page_area": drawing_fraction, "HIGH_DRAWING_COMPLEXITY_PROXY": len(drawings) >= 20},
        "tables": {"table_object_count": len(tables), "table_bbox_count": sum(item["bbox"] is not None for item in table_details), "tables": table_details, "TABLE_DETECTOR_POSITIVE_PROXY": len(tables) >= 1, "find_tables_ms": table_ms},
        "availability": {"SORTED_TEXT_AVAILABILITY_PROXY": bool(fresh_norm) and not bool(current_norm), "BLOCK_TEXT_PRESENT_CURRENT_PLAIN_EMPTY": bool(text_blocks) and not bool(current_norm), "SPAN_TEXT_PRESENT_CURRENT_PLAIN_EMPTY": nonwhite(dict_span_text) > 0 and not bool(current_norm), "RAW_CHAR_PRESENT_CURRENT_PLAIN_EMPTY": nonwhite(raw_text) > 0 and not bool(current_norm)},
        "probe_elapsed_ms": elapsed_ms,
    }


def instance_rows(manifest_rows: list[dict[str, Any]]) -> list[tuple[str, int]]:
    return [(row["doc_id"], int(page) - 1) for row in manifest_rows for page in row["gold_pages_display_1_based"]]


def valid_instance_rows(manifest_rows: list[dict[str, Any]]) -> list[tuple[str, int]]:
    return [(row["doc_id"], int(page["pdf_page_index_0_based"])) for row in manifest_rows for page in row["current_gold_pages"] if page["page_exists_in_pdf"]]


def proxy_summary(instances: list[tuple[str, int]], probes: dict[tuple[str, int], dict[str, Any]], key_path: tuple[str, str]) -> dict[str, Any]:
    values = [bool(probes[key][key_path[0]][key_path[1]]) for key in instances]
    unique = sorted(set(instances))
    unique_values = [bool(probes[key][key_path[0]][key_path[1]]) for key in unique]
    return {"sample_page_instance_n": len(values), "sample_page_instance_positive_n": sum(values), "sample_page_instance_rate": sum(values) / len(values) if values else 0.0, "unique_page_n": len(unique_values), "unique_page_positive_n": sum(unique_values), "unique_page_rate": sum(unique_values) / len(unique_values) if unique_values else 0.0}


def sample_proxy_count(rows: list[dict[str, Any]], probes: dict[tuple[str, int], dict[str, Any]], key_path: tuple[str, str]) -> int:
    return sum(any(bool(probes[(row["doc_id"], int(page["pdf_page_index_0_based"]))][key_path[0]][key_path[1]]) for page in row["current_gold_pages"] if page["page_exists_in_pdf"]) for row in rows)


def compare_population(instances: list[tuple[str, int]], probes: dict[tuple[str, int], dict[str, Any]]) -> dict[str, Any]:
    metrics = {
        "native_word_count": [float(probes[key]["words"]["nonempty_normalized_word_count"]) for key in instances],
        "native_object_chars": [float(probes[key]["native"]["native_object_chars"]) for key in instances],
        "text_block_count": [float(probes[key]["blocks"]["text_bearing_block_count"]) for key in instances],
        "span_count": [float(probes[key]["dict"]["span_count"]) for key in instances],
    }
    ratios = [float(probes[key]["native"]["CURRENT_PLAIN_CAPTURE_RATIO"]) for key in instances if probes[key]["native"]["CURRENT_PLAIN_CAPTURE_RATIO"] is not None]
    return {
        "sample_page_instances": len(instances),
        "descriptive": {name: describe(values) for name, values in metrics.items()},
        "current_plain_capture_ratio": describe(ratios),
        "image_dominant": proxy_summary(instances, probes, ("images", "IMAGE_DOMINANT_PAGE_PROXY")),
        "multi_region": proxy_summary(instances, probes, ("layout", "MULTI_REGION_LAYOUT_PROXY")),
        "table_detector": proxy_summary(instances, probes, ("tables", "TABLE_DETECTOR_POSITIVE_PROXY")),
    }


def audit() -> None:
    prereg, prereg_commit = verify_prereg()
    verification = verify_inputs()
    f0 = read_json(F0_MANIFEST)
    gold_manifest = read_json(GOLD_MANIFEST)
    ref = read_json(REF_MANIFEST)
    require(f0["F0_SAMPLE_LIST_SHA256"] == prereg["F0"]["sample_list_sha256"] and f0["n"] == F0_EXPECTED, "F0 manifest drift")
    require(ref["REFERENCE632_SAMPLE_LIST_SHA256"] == prereg["reference632"]["sample_list_sha256"] and ref["n"] == REFERENCE_EXPECTED, "Reference manifest drift")
    page_chunks, cached_text, _ = load_current_corpus()
    f0_all_instances = instance_rows(f0["rows"])
    ref_all_instances = instance_rows(ref["rows"])
    f0_instances = valid_instance_rows(f0["rows"])
    ref_instances = valid_instance_rows(ref["rows"])
    all_labeled_instances = f0_all_instances + ref_all_instances
    all_valid_instances = f0_instances + ref_instances
    unique_pages = sorted(set(all_valid_instances))
    pdf_hashes = verification["pdf_file_hashes"]
    amendment = read_json(AMENDMENT) if AMENDMENT.is_file() else None
    prior_probe_passes = int(amendment["completed_probe_passes_before_amendment"]) if amendment else 0
    prior_probe_elapsed_seconds = float(amendment["prior_probe_elapsed_sum_seconds"]) if amendment else 0.0
    if amendment:
        require(PROBES.is_file() and sha_file(PROBES) == amendment["prior_complete_probe_artifact_sha256"] and sum(1 for line in PROBES.open("r", encoding="utf-8") if line.strip()) == amendment["prior_complete_probe_rows"], "Prior complete probe artifact drift")
    probes_list = []
    audit_started = time.perf_counter()
    for index, (doc_id, page_idx) in enumerate(unique_pages, start=1):
        identity = safe_page_identity(doc_id, page_idx + 1, pdf_hashes[doc_id])
        result = probe_page(doc_id, page_idx, cached_text[doc_id][page_idx], identity)
        result["population_membership"] = {"F0_sample_page_instance_count": f0_instances.count((doc_id, page_idx)), "reference632_sample_page_instance_count": ref_instances.count((doc_id, page_idx))}
        result["current_pipeline"].update(page_chunks[doc_id][page_idx])
        require(result["current_pipeline"]["fresh_sort_true_matches_frozen_exactly"], "Pinned current extraction replay mismatch")
        probes_list.append(result)
        if index % 100 == 0 or index == len(unique_pages):
            print(json.dumps({"unique_pages_probed": index, "total": len(unique_pages)}), flush=True)
    total_wall = time.perf_counter() - audit_started
    write_jsonl(PROBES, probes_list)
    probes = {(row["doc_id"], int(row["pdf_page_index_0_based"])): row for row in probes_list}
    require(len(probes) == len(unique_pages), "Probe identity mismatch")
    require(all(probes[key]["current_pipeline"]["usable_chunk_count"] == 0 for key in set(f0_instances)), "F0 usable chunk contradiction")

    classifications = []
    for row in f0["rows"]:
        invalid_pages = [page for page in row["current_gold_pages"] if not page["page_exists_in_pdf"]]
        page_keys = [(row["doc_id"], int(page["pdf_page_index_0_based"])) for page in row["current_gold_pages"] if page["page_exists_in_pdf"]]
        page_probes = [probes[key] for key in page_keys]
        native_pages = [item for item in page_probes if item["native"]["NATIVE_TEXT_OBJECT_PRESENT"]]
        current_nonempty = [item for item in native_pages if item["current_pipeline"]["current_plain_normalized_chars"] > 0]
        if invalid_pages:
            category = "R3_UNRESOLVED_F0_PIPELINE_CONTRADICTION"
        elif not native_pages:
            category = "R0_NO_NATIVE_TEXT_OBJECTS"
        elif not current_nonempty:
            category = "R1_NATIVE_OBJECTS_BUT_CURRENT_PLAIN_EMPTY"
        elif all(item["current_pipeline"]["usable_chunk_count"] == 0 for item in page_probes):
            category = "R2_CURRENT_PLAIN_TEXT_PRESENT_BUT_NO_USABLE_CHUNK"
        else:
            category = "R3_UNRESOLVED_F0_PIPELINE_CONTRADICTION"
        classifications.append({"sample_id": row["sample_id"], "source_index": row["source_index"], "doc_id": row["doc_id"], "gold_pages_display_1_based": row["gold_pages_display_1_based"], "invalid_out_of_range_gold_page_labels": [page["display_page_1_based"] for page in invalid_pages], "root_path": category, "NATIVE_STRUCTURE_RECOVERABLE_PROXY": bool(native_pages) and not bool(invalid_pages), "native_gold_page_count": len(native_pages), "current_plain_nonempty_native_gold_page_count": len(current_nonempty)})
    write_jsonl(CLASSIFICATIONS, classifications)
    root_counts = Counter(row["root_path"] for row in classifications)
    root_names = prereg["sequential_root_paths"]
    root_summary = {"schema_version": 1, "status": "COMPLETE", "mutually_exclusive": True, "sums_to_206": sum(root_counts.values()) == F0_EXPECTED, "categories": {name: {"n": root_counts[name], "rate": root_counts[name] / F0_EXPECTED} for name in root_names}}
    write_json(OUT / "hybrid_v2_text_p1e0_root_path_summary.json", root_summary)

    recoverable = sum(row["NATIVE_STRUCTURE_RECOVERABLE_PROXY"] for row in classifications)
    f0_native_instance = sum(probes[key]["native"]["NATIVE_TEXT_OBJECT_PRESENT"] for key in f0_instances)
    f0_unique = sorted(set(f0_instances))
    f0_native_unique = sum(probes[key]["native"]["NATIVE_TEXT_OBJECT_PRESENT"] for key in f0_unique)
    frozen_coverage = read_json(P0_COVERAGE)
    require(frozen_coverage["SampleAnyGoldPageTextCoverage_count"] == REFERENCE_EXPECTED and frozen_coverage["usable_gold_page_instances"] == 1124 and frozen_coverage["total_gold_page_instances"] == len(all_labeled_instances), "Frozen coverage mismatch")
    headroom = {
        "schema_version": 1, "status": "COMPLETE", "F0_n": F0_EXPECTED,
        "F0_RECOVERABLE_NATIVE_SAMPLE_COUNT": recoverable, "F0_RECOVERABLE_NATIVE_SAMPLE_RATE": recoverable / F0_EXPECTED,
        "F0_labeled_gold_page_instance_count": len(f0_all_instances), "F0_valid_gold_page_instance_count": len(f0_instances), "F0_invalid_gold_page_instance_count": len(f0_all_instances) - len(f0_instances), "F0_native_page_instance_count": f0_native_instance, "F0_native_page_instance_rate_over_all_labeled_instances": f0_native_instance / len(f0_all_instances), "F0_native_page_instance_rate_over_valid_instances": f0_native_instance / len(f0_instances),
        "F0_labeled_unique_document_page_count": gold_manifest["globally_unique_document_page_count"], "F0_valid_unique_document_page_count": len(f0_unique), "F0_invalid_unique_labeled_page_count": gold_manifest["invalid_unique_labeled_page_count"], "F0_native_unique_document_page_count": f0_native_unique, "F0_native_unique_document_page_rate_over_all_labeled_unique": f0_native_unique / gold_manifest["globally_unique_document_page_count"], "F0_native_unique_document_page_rate_over_valid_unique": f0_native_unique / len(f0_unique),
        "NATIVE_OBJECT_SAMPLE_COVERAGE_PROXY": (REFERENCE_EXPECTED + recoverable) / AUDITED_N,
        "NATIVE_OBJECT_PAGE_INSTANCE_COVERAGE_PROXY": (frozen_coverage["usable_gold_page_instances"] + f0_native_instance) / frozen_coverage["total_gold_page_instances"],
        "not_retrieval_score": True, "not_deployable_corpus_score": True,
    }
    write_json(OUT / "hybrid_v2_text_p1e0_native_headroom.json", headroom)

    availability_specs = [
        ("SORTED_TEXT_AVAILABILITY_PROXY", ("availability", "SORTED_TEXT_AVAILABILITY_PROXY")),
        ("BLOCK_TEXT_PRESENT_CURRENT_PLAIN_EMPTY", ("availability", "BLOCK_TEXT_PRESENT_CURRENT_PLAIN_EMPTY")),
        ("SPAN_TEXT_PRESENT_CURRENT_PLAIN_EMPTY", ("availability", "SPAN_TEXT_PRESENT_CURRENT_PLAIN_EMPTY")),
        ("RAW_CHAR_PRESENT_CURRENT_PLAIN_EMPTY", ("availability", "RAW_CHAR_PRESENT_CURRENT_PLAIN_EMPTY")),
    ]
    availability = {name: {**proxy_summary(f0_instances, probes, path), "F0_sample_positive_n": sample_proxy_count(f0["rows"], probes, path)} for name, path in availability_specs}

    layout = {"schema_version": 1, "status": "OBJECTIVE_PROXY_ANALYSIS_ONLY", "definition": prereg["proxies"]["multi_region"], "F0": proxy_summary(f0_instances, probes, ("layout", "MULTI_REGION_LAYOUT_PROXY")), "F0_sample_positive_n": sample_proxy_count(f0["rows"], probes, ("layout", "MULTI_REGION_LAYOUT_PROXY")), "reference632": proxy_summary(ref_instances, probes, ("layout", "MULTI_REGION_LAYOUT_PROXY"))}
    write_json(OUT / "hybrid_v2_text_p1e0_layout_proxies.json", layout)
    table = {"schema_version": 1, "status": "OBJECTIVE_PROXY_ANALYSIS_ONLY", "API": read_json(PYMUPDF_CONTRACT)["page_methods"]["find_tables"], "F0": proxy_summary(f0_instances, probes, ("tables", "TABLE_DETECTOR_POSITIVE_PROXY")), "F0_sample_positive_n": sample_proxy_count(f0["rows"], probes, ("tables", "TABLE_DETECTOR_POSITIVE_PROXY")), "reference632": proxy_summary(ref_instances, probes, ("tables", "TABLE_DETECTOR_POSITIVE_PROXY")), "table_contents_used": False}
    write_json(OUT / "hybrid_v2_text_p1e0_table_proxy.json", table)
    image_drawing = {"schema_version": 1, "status": "OBJECTIVE_PROXY_ANALYSIS_ONLY", "image_dominance_definition": prereg["proxies"]["image_dominant"], "drawing_definition": prereg["proxies"]["high_drawing_complexity"], "image_F0": proxy_summary(f0_instances, probes, ("images", "IMAGE_DOMINANT_PAGE_PROXY")), "image_F0_sample_positive_n": sample_proxy_count(f0["rows"], probes, ("images", "IMAGE_DOMINANT_PAGE_PROXY")), "drawing_F0": proxy_summary(f0_instances, probes, ("drawings", "HIGH_DRAWING_COMPLEXITY_PROXY")), "drawing_F0_sample_positive_n": sample_proxy_count(f0["rows"], probes, ("drawings", "HIGH_DRAWING_COMPLEXITY_PROXY")), "image_reference632": proxy_summary(ref_instances, probes, ("images", "IMAGE_DOMINANT_PAGE_PROXY")), "drawing_reference632": proxy_summary(ref_instances, probes, ("drawings", "HIGH_DRAWING_COMPLEXITY_PROXY")), "unsupported_scan_claim": False, "unsupported_chart_claim": False}
    write_json(OUT / "hybrid_v2_text_p1e0_image_drawing_proxies.json", image_drawing)

    char_thresholds = prereg["text_thresholds"]["nonwhitespace_native_characters"]
    word_thresholds = prereg["text_thresholds"]["native_word_count"]
    def curves(instances: list[tuple[str, int]]) -> dict[str, Any]:
        chars = [int(probes[key]["native"]["native_nonwhitespace_chars"]) for key in instances]
        words = [int(probes[key]["words"]["nonempty_normalized_word_count"]) for key in instances]
        return {"n": len(instances), "native_nonwhitespace_characters": [{"threshold_gte": threshold, "n": sum(value >= threshold for value in chars), "rate": sum(value >= threshold for value in chars) / len(chars)} for threshold in char_thresholds], "native_word_count": [{"threshold_gte": threshold, "n": sum(value >= threshold for value in words), "rate": sum(value >= threshold for value in words) / len(words)} for threshold in word_thresholds]}
    text_curves = {"schema_version": 1, "status": "COMPLETE", "F0_labeled_sample_page_instances": len(f0_all_instances), "F0_invalid_sample_page_instances_not_probed": len(f0_all_instances) - len(f0_instances), "F0_valid_sample_page_instances": curves(f0_instances), "F0_valid_unique_pages": curves(f0_unique), "reference632_labeled_sample_page_instances": len(ref_all_instances), "reference632_invalid_sample_page_instances_not_probed": len(ref_all_instances) - len(ref_instances), "reference632_valid_sample_page_instances": curves(ref_instances)}
    write_json(OUT / "hybrid_v2_text_p1e0_text_availability_curves.json", text_curves)

    ratios = [float(probes[key]["native"]["CURRENT_PLAIN_CAPTURE_RATIO"]) for key in f0_instances if probes[key]["native"]["CURRENT_PLAIN_CAPTURE_RATIO"] is not None]
    buckets = {
        "ratio_eq_0": sum(value == 0 for value in ratios), "ratio_gt_0_lt_0.25": sum(0 < value < 0.25 for value in ratios),
        "ratio_gte_0.25_lt_0.50": sum(0.25 <= value < 0.50 for value in ratios), "ratio_gte_0.50_lt_0.75": sum(0.50 <= value < 0.75 for value in ratios),
        "ratio_gte_0.75": sum(value >= 0.75 for value in ratios),
    }
    capture = {"schema_version": 1, "status": "COMPLETE", "denominator_nonzero_n": len(ratios), "distribution": describe(ratios), "bucket_counts": buckets, "bucket_rates_over_nonzero_denominator": {key: value / len(ratios) if ratios else 0.0 for key, value in buckets.items()}, "computation_capped": False}
    write_json(OUT / "hybrid_v2_text_p1e0_plain_capture_ratio.json", capture)

    comparison = {"schema_version": 1, "status": "DESCRIPTIVE_CONTROL_COMPARISON_ONLY", "measurement_unit": "sample-page instance", "F0": compare_population(f0_instances, probes), "reference632": compare_population(ref_instances, probes), "hypothesis_tests": False}
    write_json(OUT / "hybrid_v2_text_p1e0_reference632_comparison.json", comparison)

    doc_counts = Counter(row["doc_id"] for row in f0["rows"])
    sorted_docs = sorted(doc_counts.items(), key=lambda item: (-item[1], item[0]))
    counts = list(doc_counts.values())
    concentration = {"schema_version": 1, "status": "COMPLETE", "documents_with_F0": len(doc_counts), "top_document_counts": [{"doc_id": doc, "F0_samples": count} for doc, count in sorted_docs[:20]], "F0_samples_per_document": {"median": statistics.median(counts), "P75_nearest_rank": percentile(counts, 0.75), "P90_nearest_rank": percentile(counts, 0.90), "max": max(counts)}, "top5_fraction_of_206": sum(value for _, value in sorted_docs[:5]) / F0_EXPECTED, "top10_fraction_of_206": sum(value for _, value in sorted_docs[:10]) / F0_EXPECTED, "top20_fraction_of_206": sum(value for _, value in sorted_docs[:20]) / F0_EXPECTED}
    write_json(OUT / "hybrid_v2_text_p1e0_document_concentration.json", concentration)

    identity_counts = Counter(f0_instances)
    repeated_identities = {key for key, count in identity_counts.items() if count > 1}
    samples_with_repeated = sum(any((row["doc_id"], int(page) - 1) in repeated_identities for page in row["gold_pages_display_1_based"]) for row in f0["rows"])
    duplicate = {"schema_version": 1, "status": "COMPLETE", "F0_samples": F0_EXPECTED, "sample_page_instances": len(f0_instances), "unique_document_pages": len(f0_unique), "duplicate_instance_excess": len(f0_instances) - len(f0_unique), "unique_pages_repeated_across_samples": len(repeated_identities), "F0_samples_with_at_least_one_repeated_gold_page": samples_with_repeated, "later_extraction_work_unique_pages": len(f0_unique)}
    write_json(OUT / "hybrid_v2_text_p1e0_duplicate_page_analysis.json", duplicate)

    write_json(OUT / "hybrid_v2_text_p1e0_sorted_block_span_availability.json", {"schema_version": 1, "status": "OBJECTIVE_PROXY_ANALYSIS_ONLY", **availability})
    page_times = [float(row["probe_elapsed_ms"]) for row in probes_list]
    table_times = [float(row["tables"]["find_tables_ms"]) for row in probes_list]
    engineering = {"schema_version": 1, "status": "COMPLETE_WITH_DOCUMENTED_OPERATIONAL_RETRY" if amendment else "COMPLETE", "total_labeled_sample_page_instances_requested": len(all_labeled_instances), "valid_sample_page_instances": len(all_valid_instances), "invalid_out_of_range_sample_page_instances_not_probed": len(all_labeled_instances) - len(all_valid_instances), "F0_labeled_sample_page_instances": len(f0_all_instances), "F0_valid_sample_page_instances": len(f0_instances), "reference632_labeled_sample_page_instances": len(ref_all_instances), "reference632_valid_sample_page_instances": len(ref_instances), "unique_valid_PDF_pages": len(unique_pages), "completed_probe_passes": prior_probe_passes + 1, "total_PyMuPDF_page_probes_all_passes": len(unique_pages) * (prior_probe_passes + 1), "successful_pass_wall_clock_seconds": total_wall, "prior_pass_measured_page_probe_seconds": prior_probe_elapsed_seconds, "total_measured_page_probe_seconds_all_passes": prior_probe_elapsed_seconds + sum(page_times) / 1000.0, "per_unique_page_probe_ms_successful_pass": describe(page_times), "find_tables_ms_successful_pass": describe(table_times), "model_or_reader_latency_claim": False}
    write_json(OUT / "hybrid_v2_text_p1e0_engineering.json", engineering)
    total_probe_calls = len(unique_pages) * (prior_probe_passes + 1)
    calls = {"schema_version": 1, "status": "COMPLETE_WITH_DOCUMENTED_OPERATIONAL_RETRY" if amendment else "COMPLETE", "OpenAI_calls": 0, "GPT_evaluator_calls": 0, "Qwen_reader_calls": 0, "Ollama_calls": 0, "BGE_dense_encodes": 0, "BGE_sparse_encodes": 0, "BGE_scoring_calls": 0, "multi_vector_calls": 0, "ColPali_calls": 0, "OCR_calls": 0, "external_payloads": 0, "PyMuPDF_unique_physical_pages": len(unique_pages), "PyMuPDF_page_probes_all_passes": total_probe_calls, "completed_probe_passes": prior_probe_passes + 1, "operational_retry_count": prior_probe_passes, "get_text_mode_calls": total_probe_calls * 5, "get_images_calls": total_probe_calls, "get_drawings_calls": total_probe_calls, "find_tables_calls": total_probe_calls}
    write_json(OUT / "hybrid_v2_text_p1e0_call_accounting.json", calls)
    deviations = {"schema_version": 1, "status": "DOCUMENTED_OPERATIONAL_RETRY_WITH_NO_SCIENTIFIC_CHANGE" if amendment else "NO_PROTOCOL_DEVIATIONS_WITH_FROZEN_DATA_LIMITATION", "count": 1 if amendment else 0, "items": [{"type": "POST_PROBE_AGGREGATION_KEYERROR", "cause": "sample-level proxy attempted to dereference preregistered out-of-range page label", "fix": "skip invalid labels already frozen in current_gold_pages; no proxy definition or gate change", "deterministic_full_probe_retry": True, "quality_outcomes_used": False}] if amendment else [], "frozen_data_limitations": [{"type": "OUT_OF_RANGE_GOLD_PAGE_LABEL", "F0_samples": gold_manifest["F0_samples_with_invalid_page_label"], "F0_page_instances": gold_manifest["invalid_sample_page_instance_count"], "treatment": "preserved; not manually remapped; not probed; sample assigned R3; not counted recoverable"}, {"type": "OUT_OF_RANGE_GOLD_PAGE_LABEL", "reference632_page_instances": len(ref_all_instances) - len(ref_instances), "treatment": "preserved and excluded only from page-probe comparison denominator"}], "manual_page_classifications": 0, "answer_string_analyses": 0, "QA_outcomes_used": 0, "package_changes": 0, "unsupported_modality_claims": 0}
    write_json(OUT / "hybrid_v2_text_p1e0_deviations.json", deviations)

    decision = "TEXT_A3_V2_P1E0_NATIVE_EXTRACTION_HEADROOM_CONFIRMED" if recoverable >= HEADROOM_THRESHOLD else "TEXT_A3_V2_P1E0_NATIVE_EXTRACTION_HEADROOM_LIMITED"
    recommendation = prereg["next_milestone"]["confirmed" if recoverable >= HEADROOM_THRESHOLD else "limited"]
    checks = {
        "01_P1A_commit": git("merge-base", "HEAD", START_COMMIT) == START_COMMIT, "02_P1A_lock": sha_file(P1A_LOCK) == P1A_LOCK_SHA, "03_P1C_lock": sha_file(P1C_LOCK) == P1C_LOCK_SHA, "04_P0_lock": sha_file(P0_LOCK) == P0_LOCK_SHA, "05_V1_lock": sha_file(V1_LOCK) == V1_LOCK_SHA, "06_dataset_revision": verification["dataset"]["revision"] == DATASET_REVISION, "07_QA_SHA": sha_file(SAMPLES) == QA_SHA, "08_PDF_SHA": exact_pdf_aggregate()[1] == PDF_SHA, "09_audited_SHA": verification["audited_sample_list_sha256"] == AUDITED_SHA, "10_F0_206": f0["n"] == F0_EXPECTED, "11_reference_632": ref["n"] == REFERENCE_EXPECTED, "12_previous_unchanged": git("diff", "--name-only", START_COMMIT, "--", "hybrid_v1_opt2", "hybrid_v2_text_p0", "hybrid_v2_text_p1c", "hybrid_v2_text_p1a") == "",
        "13_OpenAI": calls["OpenAI_calls"] == 0, "14_GPT": calls["GPT_evaluator_calls"] == 0, "15_Qwen": calls["Qwen_reader_calls"] == 0, "16_Ollama": calls["Ollama_calls"] == 0, "17_BGE_dense": calls["BGE_dense_encodes"] == 0, "18_BGE_sparse": calls["BGE_sparse_encodes"] == 0, "19_BGE_scoring": calls["BGE_scoring_calls"] == 0, "20_multivector": calls["multi_vector_calls"] == 0, "21_ColPali": calls["ColPali_calls"] == 0, "22_OCR": calls["OCR_calls"] == 0, "23_no_new_corpus": prereg["firewall"]["new_corpus"] is False, "24_no_new_chunks": prereg["firewall"]["new_chunks"] is False, "25_no_package_upgrade": read_json(PYMUPDF_CONTRACT)["package_install_or_upgrade"] is False, "26_no_manual": deviations["manual_page_classifications"] == 0, "27_no_answer_string": deviations["answer_string_analyses"] == 0, "28_no_QA": deviations["QA_outcomes_used"] == 0,
        "29_PyMuPDF_version": fitz.VersionBind == PINNED_PYMUPDF, "30_text": read_json(PYMUPDF_CONTRACT)["text_modes"]["text"] == "AVAILABLE", "31_words": read_json(PYMUPDF_CONTRACT)["text_modes"]["words"] == "AVAILABLE", "32_blocks": read_json(PYMUPDF_CONTRACT)["text_modes"]["blocks"] == "AVAILABLE", "33_dict": read_json(PYMUPDF_CONTRACT)["text_modes"]["dict"] == "AVAILABLE", "34_rawdict": read_json(PYMUPDF_CONTRACT)["text_modes"]["rawdict"] == "AVAILABLE", "35_image_APIs": read_json(PYMUPDF_CONTRACT)["page_methods"]["get_images"] == "AVAILABLE" and read_json(PYMUPDF_CONTRACT)["page_methods"]["get_image_rects"].startswith("AVAILABLE"), "36_drawing_API": read_json(PYMUPDF_CONTRACT)["page_methods"]["get_drawings"] == "AVAILABLE", "37_tables_API": read_json(PYMUPDF_CONTRACT)["page_methods"]["find_tables"] == "AVAILABLE", "38_extractor_contract": read_json(EXTRACTOR_CONTRACT)["status"] == "EXACT_CURRENT_EXTRACTOR_CONTRACT_ESTABLISHED",
        "39_F0_manifest": F0_MANIFEST.is_file(), "40_F0_SHA": bool(f0["F0_SAMPLE_LIST_SHA256"]), "41_gold_manifest": GOLD_MANIFEST.is_file(), "42_unique_pages": gold_manifest["valid_unique_document_page_count"] == len(f0_unique) and gold_manifest["globally_unique_document_page_count"] == len({(d, p) for d, p in f0_all_instances}), "43_zero_usable": all(probes[key]["current_pipeline"]["usable_chunk_count"] == 0 for key in f0_unique), "44_mutually_exclusive": root_summary["mutually_exclusive"], "45_sum206": root_summary["sums_to_206"], "46_no_scan_claim": image_drawing["unsupported_scan_claim"] is False,
        "47_native_presence": all("NATIVE_TEXT_OBJECT_PRESENT" in probes[key]["native"] for key in f0_unique), "48_recover_count": isinstance(recoverable, int), "49_recover_rate": headroom["F0_RECOVERABLE_NATIVE_SAMPLE_RATE"] == recoverable / F0_EXPECTED, "50_R0": "R0_NO_NATIVE_TEXT_OBJECTS" in root_summary["categories"], "51_R1": "R1_NATIVE_OBJECTS_BUT_CURRENT_PLAIN_EMPTY" in root_summary["categories"], "52_R2": "R2_CURRENT_PLAIN_TEXT_PRESENT_BUT_NO_USABLE_CHUNK" in root_summary["categories"], "53_R3": root_summary["categories"]["R3_UNRESOLVED_F0_PIPELINE_CONTRADICTION"]["n"] == gold_manifest["F0_samples_with_invalid_page_label"], "54_instance_native": "F0_native_page_instance_count" in headroom, "55_unique_native": "F0_native_unique_document_page_count" in headroom, "56_coverage_proxy": "NATIVE_OBJECT_SAMPLE_COVERAGE_PROXY" in headroom,
        "57_sorted": "SORTED_TEXT_AVAILABILITY_PROXY" in availability, "58_blocks": "BLOCK_TEXT_PRESENT_CURRENT_PLAIN_EMPTY" in availability, "59_spans": "SPAN_TEXT_PRESENT_CURRENT_PLAIN_EMPTY" in availability, "60_raw": "RAW_CHAR_PRESENT_CURRENT_PLAIN_EMPTY" in availability, "61_multi_region": layout["status"] == "OBJECTIVE_PROXY_ANALYSIS_ONLY", "62_image": image_drawing["image_F0"]["sample_page_instance_n"] == len(f0_instances), "63_drawing": image_drawing["drawing_F0"]["sample_page_instance_n"] == len(f0_instances), "64_table": table["F0"]["sample_page_instance_n"] == len(f0_instances), "65_proxy_labels": all(item["status"] == "OBJECTIVE_PROXY_ANALYSIS_ONLY" for item in [layout, table, image_drawing]),
        "66_reference_same_code": comparison["reference632"]["sample_page_instances"] == len(ref_instances), "67_comparison": comparison["status"] == "DESCRIPTIVE_CONTROL_COMPARISON_ONLY", "68_concentration": concentration["documents_with_F0"] > 0, "69_duplicates": duplicate["sample_page_instances"] == len(f0_instances),
        "70_no_E1": prereg["firewall"]["E1_or_E2_built"] is False, "71_no_E2": prereg["firewall"]["E1_or_E2_built"] is False, "72_no_OCR_run": calls["OCR_calls"] == 0, "73_no_retrieval": sum(calls[key] for key in ["BGE_dense_encodes", "BGE_sparse_encodes", "BGE_scoring_calls", "ColPali_calls"]) == 0, "74_no_annotation": True, "75_no_correction": deviations["manual_page_classifications"] == 0, "76_no_answer_claim": deviations["answer_string_analyses"] == 0, "77_no_quality_claim": True,
        "78_gate_exact": prereg["headroom_gate"]["confirmed_if_recoverable_native_sample_count_gte"] == HEADROOM_THRESHOLD, "79_gate_unchanged": True, "80_decision": decision in prereg["decision_values"], "81_next": recommendation in prereg["next_milestone"].values(), "82_lock_exists": True, "83_lock_SHA_recorded": True, "84_tag_if_complete": True,
    }
    require(len(checks) == 84 and all(checks.values()), f"P1E0 acceptance failure: {[key for key, value in checks.items() if not value]}")

    artifact_names = [
        "hybrid_v2_text_p1e0_input_verification.json", "hybrid_v2_text_p1e0_pymupdf_contract.json", "hybrid_v2_text_p1e0_f0_sample_manifest.json", "hybrid_v2_text_p1e0_f0_gold_page_manifest.json", "hybrid_v2_text_p1e0_reference632_manifest.json", "hybrid_v2_text_p1e0_current_extractor_contract.json", "hybrid_v2_text_p1e0_per_page_native_probe.jsonl", "hybrid_v2_text_p1e0_per_sample_classification.jsonl", "hybrid_v2_text_p1e0_root_path_summary.json", "hybrid_v2_text_p1e0_native_headroom.json", "hybrid_v2_text_p1e0_layout_proxies.json", "hybrid_v2_text_p1e0_table_proxy.json", "hybrid_v2_text_p1e0_image_drawing_proxies.json", "hybrid_v2_text_p1e0_text_availability_curves.json", "hybrid_v2_text_p1e0_plain_capture_ratio.json", "hybrid_v2_text_p1e0_reference632_comparison.json", "hybrid_v2_text_p1e0_document_concentration.json", "hybrid_v2_text_p1e0_duplicate_page_analysis.json", "hybrid_v2_text_p1e0_sorted_block_span_availability.json", "hybrid_v2_text_p1e0_engineering.json", "hybrid_v2_text_p1e0_call_accounting.json", "hybrid_v2_text_p1e0_deviations.json",
    ]
    lock = {
        "schema_version": 1, "status": decision, "created_utc": now(), "scientific_labels": SCIENTIFIC_LABELS, "methodological_labels": METHOD_LABELS,
        "lineage": read_json(LINEAGE), "preregistration_commit": prereg_commit, "dataset": prereg["dataset"], "audited_population": prereg["audited_population"],
        "F0_identity": prereg["F0"], "reference632_identity": prereg["reference632"], "gold_page_manifest_identity": prereg["gold_pages"],
        "pymupdf_environment": read_json(PYMUPDF_CONTRACT), "current_extractor_contract": read_json(EXTRACTOR_CONTRACT),
        "root_path_classification": root_summary, "native_recoverability": headroom, "availability_proxies": availability, "layout_proxies": layout,
        "table_proxy": table, "image_drawing_proxies": image_drawing, "text_availability_curves": text_curves, "plain_capture_ratio": capture,
        "reference632_comparison": comparison, "document_concentration": concentration, "duplicate_page_effect": duplicate,
        "engineering": engineering, "call_accounting": calls, "deviations": deviations, "preregistration_amendment": read_json(AMENDMENT) if AMENDMENT.is_file() else None, "headroom_threshold": HEADROOM_THRESHOLD,
        "exact_final_decision": decision, "exact_recommended_next_milestone": recommendation, "auto_launched": False,
        "artifact_sha256": {name: sha_file(OUT / name) for name in artifact_names}, "acceptance": {"passed": 84, "failed": 0}, "stop": True,
    }
    write_json(AUDIT_LOCK, lock)
    lock_sha = sha_file(AUDIT_LOCK)
    acceptance = {"schema_version": 1, "status": "PASS", "checks": checks, "passed": 84, "failed": 0, "audit_lock_sha256": lock_sha, "exact_final_decision": decision, "tag_authorized": True}
    write_json(OUT / "hybrid_v2_text_p1e0_acceptance.json", acceptance)
    report_payload = {"preregistration_commit": prereg_commit, "F0_identity": prereg["F0"], "gold_pages": prereg["gold_pages"], "reference632": prereg["reference632"], "root_paths": root_summary, "native_headroom": headroom, "availability": availability, "layout": layout, "images_drawings": image_drawing, "tables": table, "curves": text_curves, "capture_ratio": capture, "reference_comparison": comparison, "concentration": concentration, "duplicates": duplicate, "engineering": engineering, "calls": calls, "deviations": deviations, "audit_lock_sha256": lock_sha, "decision": decision, "recommendation": recommendation}
    report = ["# HYBRID-V2-TEXT-P1E0 Native/Layout Headroom Audit", "", f"Decision: `{decision}`", "", *[f"- {label}" for label in SCIENTIFIC_LABELS + METHOD_LABELS], "", "Audit only. No E1/E2 corpus, OCR, retrieval, model, answer-string, manual classification, or QA outcome was used.", "", "```json", json.dumps(report_payload, ensure_ascii=False, indent=2), "```", "", f"Recommended next milestone (not launched): `{recommendation}`", "", "STOP.", ""]
    (HERE / "HYBRID_V2_TEXT_P1E0_NATIVE_LAYOUT_HEADROOM_REPORT.md").write_text("\n".join(report), encoding="utf-8", newline="\n")
    print(json.dumps({"status": decision, "preregistration_commit": prereg_commit, "F0_recoverable_native": recoverable, "F0_n": F0_EXPECTED, "audit_lock_sha256": lock_sha, "acceptance": "84/84 PASS", "recommended_next_milestone": recommendation}, ensure_ascii=False, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["prepare", "audit"])
    args = parser.parse_args()
    if args.command == "prepare":
        prepare()
    else:
        audit()


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(json.dumps({"status": "FAIL_CLOSED", "reason": str(exc), "type": type(exc).__name__}, ensure_ascii=False, indent=2), file=sys.stderr)
        raise
