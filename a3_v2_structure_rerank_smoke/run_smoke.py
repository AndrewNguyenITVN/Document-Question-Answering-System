from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import statistics
import subprocess
import sys
import time
from collections import defaultdict
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
BRANCH = "a3-v2-structure-rerank-smoke"
START_COMMIT = "eb0e7b16b73011230ab7ba4d98fac2bde32860c8"
START_TAG = "hybrid-v2-text-p1e-ocr-rank-pre-headroom-audit-v1"
SEED = 20260904
SUBSET_N = 120
MAX_BLOCKS_PER_CHUNK = 4
MAX_BLOCK_CHARS = 1800
SIDE_CONTEXT_CHARS = 240
MAX_TEXT_TOKENS = 1024
RERANK_MAX_LENGTH = 512
RERANK_BATCH_SIZE = 8

RERANKER_MODEL = "BAAI/bge-reranker-v2-m3"
RERANKER_REVISION = "953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e"
BGE_MODEL = "BAAI/bge-m3"
BGE_REVISION = "5617a9f61b028005a4858fdac845db406aefb181"
QWEN_REVISION = "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b"

CANDIDATES = ROOT / "hybrid_v2_text_p1c/outputs/hybrid_v2_text_p1c_candidate_manifest.json"
PREPARED = ROOT / "hybrid_v1_p1/outputs/hybrid_v1_prepared_evidence.jsonl"
C3 = ROOT / "bfull_c3_full_v1/outputs/bfull_c3_page_inputs.jsonl"
AUDITED = ROOT / "hybrid_v2_text_p0/outputs/hybrid_v2_text_p0_audited_population.json"
BGE_MANIFEST = ROOT / "hybrid_v1_p1/outputs/hybrid_v1_bge_cache_manifest.json"
SAMPLES = ROOT / "b1_m3docrag_test/data/MMLongBench-Doc/samples.json"
BGE_CHUNK_CACHE = ROOT / "hybrid_v1_p1/cache/bge"
BGE_TEXT_CACHE = ROOT / "hybrid_v1_p1/cache/bge_text"

PREREG = HERE / "A3_V2_STRUCTURE_RERANK_SMOKE_PREREG.md"
SCRIPT = HERE / "run_smoke.py"
POPULATION = HERE / "population_manifest.json"
CONFIG = HERE / "config_manifest.json"
RAW = HERE / "raw_rerank_results.jsonl"
RAW_LOCK = HERE / "A3_V2_STRUCTURE_RERANK_RAW_LOCK.json"
METRICS = HERE / "retrieval_metrics.json"
DIAGNOSTICS = HERE / "retrieval_diagnostics.json"
REPORT = HERE / "A3_V2_STRUCTURE_RERANK_SMOKE_REPORT.md"
RESULT_LOCK = HERE / "A3_V2_STRUCTURE_RERANK_RESULT_LOCK.json"
ACCEPTANCE = HERE / "acceptance.json"

HF_HOME = Path.home() / ".cache/huggingface/hub"
RERANKER_SNAPSHOT = HF_HOME / "models--BAAI--bge-reranker-v2-m3/snapshots" / RERANKER_REVISION
BGE_SNAPSHOT = HF_HOME / "models--BAAI--bge-m3/snapshots" / BGE_REVISION
QWEN_SNAPSHOT = HF_HOME / "models--Qwen--Qwen3-VL-8B-Instruct/snapshots" / QWEN_REVISION

EXPECTED_SHA = {
    CANDIDATES: "62fd53ca302fbaf77260e0bee1dda8fef887b31f6db57b31830efc1cd4bdea33",
    PREPARED: "0520083b7ff3552c3b81800b5e303e25d73be8f0df053865818df68828a0b6d9",
    C3: "d8c8688f878d842568e6102a2fe4cd115c54406434195e1b28a03461bb468389",
    AUDITED: "72740fce0ee9355d91f5d4227b899b84f6b1ebeb03a8dbbfa756c777a7105b3b",
    BGE_MANIFEST: "ea9ffe0b78dffa4ebb7de953f58b611ddd6f2cb41c8588e58ce642549b213b25",
    SAMPLES: "764560ad7757d20e5d6cc1662cccc23cf6e1f83b4585d027bb335b3a007b4876",
}


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def canonical_sha(value: Any) -> str:
    return sha_bytes(canonical_bytes(value))


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    os.replace(temporary, path)


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    os.replace(temporary, path)


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def require(condition: bool, reason: str) -> None:
    if not condition:
        raise RuntimeError(reason)


def nearest_rank(values: list[float], proportion: float) -> float:
    require(bool(values), "Empty descriptive population")
    return sorted(values)[math.ceil(proportion * len(values)) - 1]


def describe(values: list[float]) -> dict[str, float | int]:
    require(bool(values), "Empty descriptive population")
    return {
        "n": len(values),
        "mean": statistics.fmean(values),
        "P50": statistics.median(values),
        "P95_nearest_rank": nearest_rank(values, 0.95),
        "max": max(values),
    }


def aggregate_files(paths: list[Path], base: Path) -> dict[str, Any]:
    rows = []
    for path in sorted(paths, key=lambda item: item.as_posix()):
        resolved = path.resolve(strict=True)
        rows.append({
            "path": path.relative_to(base).as_posix(),
            "bytes": resolved.stat().st_size,
            "sha256": sha_file(resolved),
        })
    return {
        "files": len(rows),
        "bytes": sum(row["bytes"] for row in rows),
        "aggregate_sha256": canonical_sha(rows),
    }


def verify_static_inputs() -> None:
    require(git("branch", "--show-current") == BRANCH, "Wrong branch")
    require(git("merge-base", "HEAD", START_COMMIT) == START_COMMIT, "Wrong starting ancestry")
    require(git("rev-list", "-n", "1", START_TAG) == START_COMMIT, "Starting tag drift")
    for path, expected in EXPECTED_SHA.items():
        require(path.is_file(), f"Missing frozen input: {path}")
        require(sha_file(path) == expected, f"Frozen input drift: {path}")
    require(RERANKER_SNAPSHOT.is_dir(), "Local reranker snapshot missing")
    require(BGE_SNAPSHOT.is_dir(), "Local BGE tokenizer snapshot missing")
    require(QWEN_SNAPSHOT.is_dir(), "Local Qwen tokenizer snapshot missing")
    candidates = read_json(CANDIDATES)
    require(candidates["audited_queries"] == 838, "Candidate population mismatch")
    require(candidates["candidate_K"] == 20, "Candidate K mismatch")
    require(candidates["total_candidate_rows"] == 12795, "Candidate row count mismatch")
    require(
        candidates["candidate_identity_sha256"]
        == "19a109d3bda36e44e7f6fac5cbb197ca19fe00594da7179fe56366356a1f3cb8",
        "Candidate identity mismatch",
    )
    bge = read_json(BGE_MANIFEST)
    require(bge["model"] == BGE_MODEL and bge["revision"] == BGE_REVISION, "BGE identity drift")


def committed_identity(path: Path) -> str:
    relative = path.relative_to(ROOT).as_posix()
    commit = git("log", "-1", "--format=%H", "--", relative)
    require(bool(commit), f"File is not committed: {relative}")
    committed = subprocess.check_output(["git", "show", f"{commit}:{relative}"], cwd=ROOT)
    require(sha_bytes(committed) == sha_file(path), f"Working file differs from commit: {relative}")
    return commit


def verify_preregistered() -> str:
    verify_static_inputs()
    prereg_commit = committed_identity(PREREG)
    require(git("merge-base", "HEAD", prereg_commit) == prereg_commit, "Preregistration is not an ancestor")
    for path in (SCRIPT, POPULATION, CONFIG):
        require(committed_identity(path) == prereg_commit, f"Not frozen in prereg commit: {path.name}")
    population = read_json(POPULATION)
    require(population["status"] == "FROZEN_BEFORE_RERANK", "Population is not frozen")
    require(population["n"] == SUBSET_N and population["documents"] == SUBSET_N, "Subset contract mismatch")
    require(len({row["sample_id"] for row in population["rows"]}) == SUBSET_N, "Duplicate sample")
    require(len({row["doc_id"] for row in population["rows"]}) == SUBSET_N, "Document diversity mismatch")
    config = read_json(CONFIG)
    require(config["status"] == "FROZEN_BEFORE_RERANK", "Config is not frozen")
    require(config["script_sha256"] == sha_file(SCRIPT), "Script drift")
    require(config["prereg_sha256"] == sha_file(PREREG), "Prereg drift")
    return prereg_commit


def prepare() -> None:
    verify_static_inputs()
    require(git("rev-parse", "HEAD") == START_COMMIT, "Prepare must occur at untouched starting HEAD")
    manifest = read_json(CANDIDATES)
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in manifest["rows"]:
        groups[str(row["doc_id"])].append(row)
    require(len(groups) == 135, "Expected 135 documents")

    def digest(label: str, value: str) -> str:
        return sha_bytes(f"{SEED}|{label}|{value}".encode("utf-8"))

    selected_docs = sorted(groups, key=lambda doc: (digest("doc", doc), doc))[:SUBSET_N]
    rows = []
    for order, doc_id in enumerate(selected_docs, start=1):
        chosen = min(
            groups[doc_id],
            key=lambda row: (digest("sample", str(row["sample_id"])), str(row["sample_id"])),
        )
        rows.append({
            "selection_order": order,
            "sample_id": chosen["sample_id"],
            "source_index": int(chosen["source_index"]),
            "doc_id": chosen["doc_id"],
            "question_hash": chosen["question_hash"],
            "candidate_count": int(chosen["candidate_count"]),
            "document_order_hash": digest("doc", doc_id),
            "within_document_sample_hash": digest("sample", str(chosen["sample_id"])),
        })
    require(len(rows) == SUBSET_N and len({row["doc_id"] for row in rows}) == SUBSET_N, "Selection failed")
    population = {
        "schema_version": 1,
        "status": "FROZEN_BEFORE_RERANK",
        "scientific_status": [
            "EXPLORATORY_SMOKE_ONLY",
            "REUSED_EXPOSED_POPULATION",
            "NO_NEW_SCIENTIFIC_CLAIM",
        ],
        "seed": SEED,
        "method": "SHA256 document ordering then one SHA256-selected QA per document",
        "uses_gold_for_selection": False,
        "uses_answer_outcomes_for_selection": False,
        "source_population_n": 838,
        "n": len(rows),
        "documents": len({row["doc_id"] for row in rows}),
        "rows": rows,
    }
    population["sample_list_sha256"] = canonical_sha([row["sample_id"] for row in rows])
    write_json(POPULATION, population)

    reranker_files = aggregate_files(list(RERANKER_SNAPSHOT.iterdir()), RERANKER_SNAPSHOT)
    native_files = aggregate_files(
        list(BGE_TEXT_CACHE.glob("*/pages.jsonl")) + list(BGE_TEXT_CACHE.glob("*/metadata.json")),
        ROOT,
    )
    chunk_files = aggregate_files(
        list(BGE_CHUNK_CACHE.glob("*/chunks.jsonl")) + list(BGE_CHUNK_CACHE.glob("*/metadata.json")),
        ROOT,
    )
    config = {
        "schema_version": 1,
        "status": "FROZEN_BEFORE_RERANK",
        "created_utc": now(),
        "branch": BRANCH,
        "starting_commit": START_COMMIT,
        "starting_tag": START_TAG,
        "scientific_status": [
            "EXPLORATORY_SMOKE_ONLY",
            "REUSED_EXPOSED_POPULATION",
            "NO_NEW_SCIENTIFIC_CLAIM",
        ],
        "population": {
            "n": SUBSET_N,
            "documents": SUBSET_N,
            "seed": SEED,
            "manifest_sha256": sha_file(POPULATION),
        },
        "frozen_inputs": {path.relative_to(ROOT).as_posix(): expected for path, expected in EXPECTED_SHA.items()},
        "cache_fingerprints": {"native_text": native_files, "chunks": chunk_files},
        "span_construction": {
            "blank_line_blocks": True,
            "types": [
                "heading_plus_paragraph",
                "plain_paragraph",
                "table_like_block",
                "list_block",
                "caption_plus_nearby",
            ],
            "heading_gap_chars": 400,
            "caption_gap_chars": 250,
            "max_block_chars": MAX_BLOCK_CHARS,
            "side_context_chars": SIDE_CONTEXT_CHARS,
            "max_blocks_per_candidate_chunk": MAX_BLOCKS_PER_CHUNK,
            "fallback": "exact frozen chunk text",
        },
        "reranker": {
            "model": RERANKER_MODEL,
            "revision": RERANKER_REVISION,
            "snapshot": str(RERANKER_SNAPSHOT),
            "snapshot_fingerprint": reranker_files,
            "fine_tuned": False,
            "max_length": RERANK_MAX_LENGTH,
            "batch_size": RERANK_BATCH_SIZE,
            "score": "single sequence-classification logit",
            "cuda_dtype": "float16",
            "cpu_dtype": "float32",
        },
        "packing": {
            "qwen_tokenizer_revision": QWEN_REVISION,
            "max_content_tokens": MAX_TEXT_TOKENS,
            "exact_dedup": True,
            "same_page_near_duplicate_word_jaccard": 0.90,
            "same_page_containment_ratio": 0.90,
            "last_span_prefix_truncation": True,
        },
        "firewall": {
            "Qwen_calls": 0,
            "OpenAI_GPT_external_calls": 0,
            "ColPali_reruns": 0,
            "BGE_retrieval_reruns": 0,
            "OCR_calls": 0,
            "PDF_renders": 0,
            "gold_available_before_raw_lock": False,
        },
        "environment": {
            "python": sys.version,
            "torch": version("torch"),
            "transformers": version("transformers"),
            "sentence_transformers": version("sentence-transformers"),
        },
        "script_sha256": sha_file(SCRIPT),
        "prereg_sha256": sha_file(PREREG),
    }
    write_json(CONFIG, config)
    print(json.dumps({
        "status": "PREPARED_NOT_RUN",
        "n": SUBSET_N,
        "documents": SUBSET_N,
        "population_sha256": sha_file(POPULATION),
        "config_sha256": sha_file(CONFIG),
    }, indent=2))


def load_selected_chunks(selected_ids: set[str]) -> dict[str, dict[str, Any]]:
    chunks: dict[str, dict[str, Any]] = {}
    for path in sorted(BGE_CHUNK_CACHE.glob("*/chunks.jsonl")):
        for row in read_jsonl(path):
            if row["chunk_id"] in selected_ids:
                require(row["chunk_id"] not in chunks, "Duplicate chunk ID")
                chunks[row["chunk_id"]] = row
    require(chunks.keys() == selected_ids, "Could not load all frozen candidate chunks")
    return chunks


def load_selected_pages(selected_docs: set[str]) -> dict[tuple[str, int], str]:
    pages: dict[tuple[str, int], str] = {}
    seen_docs: set[str] = set()
    for metadata_path in sorted(BGE_TEXT_CACHE.glob("*/metadata.json")):
        metadata = read_json(metadata_path)
        doc_id = str(metadata["doc_id"])
        if doc_id not in selected_docs:
            continue
        seen_docs.add(doc_id)
        for row in read_jsonl(metadata_path.parent / "pages.jsonl"):
            pages[(doc_id, int(row["page_idx"]))] = str(row["text"])
    require(seen_docs == selected_docs, "Missing frozen native text cache")
    return pages


def blocks_with_offsets(text: str) -> list[dict[str, Any]]:
    blocks = []
    cursor = 0
    for match in re.finditer(r"\n[ \t]*\n+", text):
        segment = text[cursor:match.start()]
        leading = len(segment) - len(segment.lstrip())
        trailing = len(segment.rstrip())
        if segment.strip():
            blocks.append({
                "start": cursor + leading,
                "end": cursor + trailing,
                "text": segment.strip(),
            })
        cursor = match.end()
    segment = text[cursor:]
    leading = len(segment) - len(segment.lstrip())
    trailing = len(segment.rstrip())
    if segment.strip():
        blocks.append({
            "start": cursor + leading,
            "end": cursor + trailing,
            "text": segment.strip(),
        })
    return blocks


def classify_block(text: str) -> str:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    compact = " ".join(lines)
    lower = compact.casefold()
    if re.match(r"^(figure|fig\.?|table|chart|exhibit|source|note)\s*[:.#\d]", lower):
        return "caption"
    bullet = re.compile(r"^(?:[-*•▪◦]|\(?\d+[.)]|[a-zA-Z][.)])\s+")
    if sum(bool(bullet.match(line)) for line in lines) >= 2:
        return "list"
    table_signals = sum(bool(re.search(r"\S\s{2,}\S|\|", line)) for line in lines)
    numeric_lines = sum(bool(re.search(r"\d", line)) for line in lines)
    if len(lines) >= 2 and (table_signals >= 2 or (table_signals >= 1 and numeric_lines >= 2)):
        return "table"
    letters = "".join(character for character in compact if character.isalpha())
    uppercase_ratio = sum(character.isupper() for character in letters) / max(len(letters), 1)
    words = compact.split()
    title_ratio = sum(word[:1].isupper() for word in words) / max(len(words), 1)
    short = len(compact) <= 160 and len(words) <= 20
    no_sentence_end = not bool(re.search(r"""[.!?]["')\]]?$""", compact))
    numbered = bool(re.match(r"^(?:\d+(?:\.\d+)*|[IVXLC]+)[.)]?\s+", compact))
    if short and no_sentence_end and (
        uppercase_ratio >= 0.60
        or title_ratio >= 0.75
        or numbered
        or compact.endswith(":")
    ):
        return "heading"
    return "paragraph"


def clipped_source(
    block: dict[str, Any],
    candidate_start: int,
    candidate_end: int,
    page_text: str,
) -> tuple[int, int, str]:
    start, end = int(block["start"]), int(block["end"])
    if end - start <= MAX_BLOCK_CHARS:
        return start, end, page_text[start:end].strip()
    clipped_start = max(start, candidate_start - SIDE_CONTEXT_CHARS)
    clipped_end = min(end, candidate_end + SIDE_CONTEXT_CHARS)
    if clipped_end - clipped_start > MAX_BLOCK_CHARS:
        center = (max(start, candidate_start) + min(end, candidate_end)) // 2
        clipped_start = max(start, center - MAX_BLOCK_CHARS // 2)
        clipped_end = min(end, clipped_start + MAX_BLOCK_CHARS)
        clipped_start = max(start, clipped_end - MAX_BLOCK_CHARS)
    return clipped_start, clipped_end, page_text[clipped_start:clipped_end].strip()


def span_normalized(value: str) -> str:
    return " ".join(value.casefold().split())


def build_spans_for_candidate(
    candidate: dict[str, Any],
    chunk: dict[str, Any],
    page_text: str,
    bge_tokenizer: Any,
) -> list[dict[str, Any]]:
    stripped = page_text.strip()
    base = {
        "doc_id": chunk["doc_id"],
        "page_idx": int(chunk["page_idx"]),
        "display_page": int(chunk["page_idx"]) + 1,
        "source_chunk_ids": [chunk["chunk_id"]],
        "source_bge_ranks": [int(candidate["original_dense_rank"])],
        "source_bge_scores": [float(candidate["original_dense_score"])],
        "best_bge_rank": int(candidate["original_dense_rank"]),
        "best_bge_score": float(candidate["original_dense_score"]),
    }
    try:
        encoded = bge_tokenizer(
            stripped,
            add_special_tokens=False,
            return_offsets_mapping=True,
        )
        offsets = encoded["offset_mapping"]
        token_start = int(chunk["content_token_start"])
        token_end = int(chunk["content_token_end"])
        require(0 <= token_start < token_end <= len(offsets), "Frozen token window outside page")
        candidate_start = int(offsets[token_start][0])
        candidate_end = int(offsets[token_end - 1][1])
        require(candidate_end > candidate_start, "Empty mapped candidate window")
        blocks = blocks_with_offsets(stripped)
        for block in blocks:
            block["type"] = classify_block(block["text"])
        intersecting = [
            (
                index,
                block,
                max(
                    0,
                    min(block["end"], candidate_end)
                    - max(block["start"], candidate_start),
                ),
            )
            for index, block in enumerate(blocks)
            if block["end"] > candidate_start and block["start"] < candidate_end
        ]
        require(bool(intersecting), "No native block intersects candidate")
        chosen = sorted(
            intersecting,
            key=lambda item: (-item[2], item[1]["start"], item[0]),
        )[:MAX_BLOCKS_PER_CHUNK]
        chosen.sort(key=lambda item: (item[1]["start"], item[0]))
        spans = []
        for index, block, overlap in chosen:
            start, end, raw = clipped_source(
                block,
                candidate_start,
                candidate_end,
                stripped,
            )
            span_type = {
                "paragraph": "plain_paragraph",
                "table": "table_like_block",
                "list": "list_block",
                "caption": "caption_plus_nearby",
                "heading": "plain_paragraph",
            }[block["type"]]
            attached_heading = False
            attached_caption_neighbor = False
            if block["type"] in {"paragraph", "table", "list"} and index > 0:
                previous = blocks[index - 1]
                if previous["type"] == "heading" and start - previous["end"] <= 400:
                    start = previous["start"]
                    raw = stripped[start:end].strip()
                    span_type = "heading_plus_paragraph"
                    attached_heading = True
            if block["type"] == "caption" and index + 1 < len(blocks):
                following = blocks[index + 1]
                if following["start"] - end <= 250:
                    end = min(following["end"], start + MAX_BLOCK_CHARS)
                    raw = stripped[start:end].strip()
                    attached_caption_neighbor = True
            require(bool(raw), "Empty structured span")
            span_id = "span-" + canonical_sha({
                "doc": chunk["doc_id"],
                "page": chunk["page_idx"],
                "start": start,
                "end": end,
                "text": span_normalized(raw),
            })[:20]
            spans.append({
                **base,
                "span_id": span_id,
                "char_start": start,
                "char_end": end,
                "span_type": span_type,
                "raw_source_text": raw,
                "raw_source_text_sha256": sha_bytes(raw.encode("utf-8")),
                "normalized_text_sha256": sha_bytes(
                    span_normalized(raw).encode("utf-8")
                ),
                "candidate_overlap_chars": overlap,
                "attached_heading": attached_heading,
                "attached_caption_neighbor": attached_caption_neighbor,
                "offset_fallback": False,
            })
        return spans
    except Exception:
        raw = str(chunk["text"]).strip()
        require(bool(raw), "Frozen fallback chunk is empty")
        span_id = "span-" + canonical_sha({
            "chunk": chunk["chunk_id"],
            "text": span_normalized(raw),
        })[:20]
        return [{
            **base,
            "span_id": span_id,
            "char_start": None,
            "char_end": None,
            "span_type": "plain_paragraph",
            "raw_source_text": raw,
            "raw_source_text_sha256": sha_bytes(raw.encode("utf-8")),
            "normalized_text_sha256": sha_bytes(
                span_normalized(raw).encode("utf-8")
            ),
            "candidate_overlap_chars": None,
            "attached_heading": False,
            "attached_caption_neighbor": False,
            "offset_fallback": True,
        }]


def merge_exact_spans(spans: list[dict[str, Any]]) -> list[dict[str, Any]]:
    merged: dict[tuple[Any, ...], dict[str, Any]] = {}
    for span in spans:
        key = (
            span["doc_id"],
            span["page_idx"],
            span["char_start"],
            span["char_end"],
            span["normalized_text_sha256"],
        )
        if key not in merged:
            merged[key] = dict(span)
            continue
        target = merged[key]
        target["source_chunk_ids"] = sorted(
            set(target["source_chunk_ids"]) | set(span["source_chunk_ids"])
        )
        target["source_bge_ranks"] = sorted(
            set(target["source_bge_ranks"]) | set(span["source_bge_ranks"])
        )
        target["source_bge_scores"] = sorted(
            set(target["source_bge_scores"]) | set(span["source_bge_scores"]),
            reverse=True,
        )
        target["best_bge_rank"] = min(target["source_bge_ranks"])
        target["best_bge_score"] = max(target["source_bge_scores"])
    return list(merged.values())


def word_set(value: str) -> set[str]:
    return set(re.findall(r"\w+", value.casefold(), flags=re.UNICODE))


def near_duplicate(left: dict[str, Any], right: dict[str, Any]) -> bool:
    if (
        left["doc_id"] != right["doc_id"]
        or left["page_idx"] != right["page_idx"]
    ):
        return False
    a = span_normalized(left["raw_source_text"])
    b = span_normalized(right["raw_source_text"])
    if a == b:
        return True
    longer = max(len(a), len(b))
    if (
        longer
        and (a in b or b in a)
        and min(len(a), len(b)) / longer >= 0.90
    ):
        return True
    aw, bw = word_set(a), word_set(b)
    return (
        bool(aw or bw)
        and len(aw & bw) / max(len(aw | bw), 1) >= 0.90
    )


def truncate_prefix(
    tokenizer: Any,
    text: str,
    limit: int,
) -> tuple[str, int, int]:
    ids = tokenizer.encode(text, add_special_tokens=False)
    original = len(ids)
    kept = ids[:limit]
    value = tokenizer.decode(kept, skip_special_tokens=True).strip()
    retained = (
        len(tokenizer.encode(value, add_special_tokens=False))
        if value
        else 0
    )
    while retained > limit and kept:
        kept = kept[:-1]
        value = tokenizer.decode(kept, skip_special_tokens=True).strip()
        retained = (
            len(tokenizer.encode(value, add_special_tokens=False))
            if value
            else 0
        )
    return value, original, retained


def pack_spans(
    ranked: list[dict[str, Any]],
    qwen_tokenizer: Any,
) -> dict[str, Any]:
    accepted = []
    records = []
    remaining = MAX_TEXT_TOKENS
    for rank, span in enumerate(ranked, start=1):
        record = {
            key: value
            for key, value in span.items()
            if key != "raw_source_text"
        }
        record.update({
            "reranked_rank": rank,
            "accepted": False,
            "dedup_reason": None,
        })
        duplicate = next(
            (prior for prior in accepted if near_duplicate(span, prior)),
            None,
        )
        if duplicate is not None:
            record["dedup_reason"] = "EXACT_OR_STRONG_NEAR_DUPLICATE"
            records.append(record)
            continue
        if remaining <= 0:
            record["dedup_reason"] = "TOKEN_CAP_REACHED"
            records.append(record)
            continue
        retained, original_tokens, retained_tokens = truncate_prefix(
            qwen_tokenizer,
            span["raw_source_text"].strip(),
            remaining,
        )
        if retained_tokens <= 0:
            record["dedup_reason"] = "EMPTY_AFTER_TOKENIZATION"
            records.append(record)
            continue
        record.update({
            "accepted": True,
            "original_qwen_token_count": original_tokens,
            "retained_qwen_token_count": retained_tokens,
            "truncated": retained_tokens < original_tokens,
        })
        accepted.append({
            **span,
            **record,
            "text": retained,
        })
        records.append(record)
        remaining -= retained_tokens
    retained_total = sum(
        item["retained_qwen_token_count"] for item in accepted
    )
    require(retained_total <= MAX_TEXT_TOKENS, "Packing budget violation")
    return {
        "accepted": accepted,
        "records": records,
        "accepted_spans": len(accepted),
        "retained_qwen_content_tokens": retained_total,
    }


def raw_run() -> None:
    prereg_commit = verify_preregistered()
    require(
        not RAW.exists() and not RAW_LOCK.exists(),
        "Raw outputs already exist; quality rerun is prohibited",
    )
    candidate_rows = {
        row["sample_id"]: row
        for row in read_json(CANDIDATES)["rows"]
    }
    population = read_json(POPULATION)["rows"]
    selected_candidates = [
        candidate_rows[row["sample_id"]] for row in population
    ]
    selected_ids = {
        candidate["chunk_id"]
        for row in selected_candidates
        for candidate in row["candidates"]
    }
    chunks = load_selected_chunks(selected_ids)
    pages = load_selected_pages({row["doc_id"] for row in population})
    samples = read_json(SAMPLES)
    prepared = read_jsonl(PREPARED)
    c3_rows = read_jsonl(C3)
    for row in population:
        source_index = int(row["source_index"])
        require(
            prepared[source_index]["sample_id"] == row["sample_id"],
            "Prepared alignment mismatch",
        )
        require(
            c3_rows[source_index]["sample_id"] == row["sample_id"],
            "C3 alignment mismatch",
        )
        require(
            sha_bytes(
                str(samples[source_index]["question"]).encode("utf-8")
            ) == row["question_hash"],
            "Question drift",
        )

    import torch
    from transformers import (
        AutoModelForSequenceClassification,
        AutoTokenizer,
    )

    torch.manual_seed(SEED)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(SEED)
        torch.cuda.empty_cache()
        torch.cuda.reset_peak_memory_stats()
    torch.backends.cuda.matmul.allow_tf32 = False
    bge_tokenizer = AutoTokenizer.from_pretrained(
        str(BGE_SNAPSHOT),
        local_files_only=True,
        use_fast=True,
    )
    require(
        bool(getattr(bge_tokenizer, "is_fast", False)),
        "BGE fast tokenizer required for offsets",
    )
    qwen_tokenizer = AutoTokenizer.from_pretrained(
        str(QWEN_SNAPSHOT),
        local_files_only=True,
        use_fast=True,
    )
    reranker_tokenizer = AutoTokenizer.from_pretrained(
        str(RERANKER_SNAPSHOT),
        local_files_only=True,
        use_fast=True,
    )
    device = torch.device(
        "cuda:0" if torch.cuda.is_available() else "cpu"
    )
    dtype = torch.float16 if device.type == "cuda" else torch.float32
    load_started = time.perf_counter()
    model = AutoModelForSequenceClassification.from_pretrained(
        str(RERANKER_SNAPSHOT),
        local_files_only=True,
        dtype=dtype,
        trust_remote_code=False,
    )
    model.to(device)
    model.eval()
    model_load_ms = (time.perf_counter() - load_started) * 1000

    results = []
    span_build_times = []
    score_times = []
    pack_times = []
    total_times = []
    for position, (pop, candidate_row) in enumerate(
        zip(population, selected_candidates),
        start=1,
    ):
        query_started = time.perf_counter()
        source_index = int(pop["source_index"])
        question = str(samples[source_index]["question"])
        build_started = time.perf_counter()
        constructed = []
        for candidate in candidate_row["candidates"]:
            chunk = chunks[candidate["chunk_id"]]
            constructed.extend(
                build_spans_for_candidate(
                    candidate,
                    chunk,
                    pages[(pop["doc_id"], int(chunk["page_idx"]))],
                    bge_tokenizer,
                )
            )
        spans = merge_exact_spans(constructed)
        span_build_ms = (
            time.perf_counter() - build_started
        ) * 1000

        score_started = time.perf_counter()
        scores: list[float] = []
        with torch.inference_mode():
            for offset in range(
                0,
                len(spans),
                RERANK_BATCH_SIZE,
            ):
                batch = spans[
                    offset:offset + RERANK_BATCH_SIZE
                ]
                encoded = reranker_tokenizer(
                    [question] * len(batch),
                    [
                        span["raw_source_text"]
                        for span in batch
                    ],
                    padding=True,
                    truncation=True,
                    max_length=RERANK_MAX_LENGTH,
                    return_tensors="pt",
                )
                encoded = {
                    key: value.to(device)
                    for key, value in encoded.items()
                }
                logits = (
                    model(**encoded, return_dict=True)
                    .logits.view(-1)
                    .float()
                    .cpu()
                    .tolist()
                )
                scores.extend(float(score) for score in logits)
        if device.type == "cuda":
            torch.cuda.synchronize()
        score_ms = (
            time.perf_counter() - score_started
        ) * 1000
        require(
            len(scores) == len(spans),
            "Score alignment mismatch",
        )
        ranked = [
            {**span, "reranker_score": score}
            for span, score in zip(spans, scores)
        ]
        ranked.sort(
            key=lambda span: (
                -span["reranker_score"],
                -span["best_bge_score"],
                span["best_bge_rank"],
                span["display_page"],
                (
                    -1
                    if span["char_start"] is None
                    else span["char_start"]
                ),
                span["span_id"],
            )
        )

        pack_started = time.perf_counter()
        packed = pack_spans(ranked, qwen_tokenizer)
        pack_ms = (
            time.perf_counter() - pack_started
        ) * 1000
        total_ms = (
            time.perf_counter() - query_started
        ) * 1000
        frozen = prepared[source_index]["a1_a3"]
        frozen_accepted = frozen["accepted"]
        require(
            int(frozen["retained_qwen_content_tokens"])
            <= MAX_TEXT_TOKENS,
            "Frozen A3 budget drift",
        )
        c3_zero = [
            int(page)
            for page in c3_rows[source_index]["ordered_pages"]
        ]
        result = {
            "schema_version": 1,
            "status": "RAW_RETRIEVAL_ONLY_NO_GOLD",
            "sample_id": pop["sample_id"],
            "source_index": source_index,
            "doc_id": pop["doc_id"],
            "question_hash": pop["question_hash"],
            "candidate_count": int(
                candidate_row["candidate_count"]
            ),
            "constructed_span_count_before_exact_merge": len(
                constructed
            ),
            "reranked_span_count": len(ranked),
            "offset_fallback_span_count": sum(
                bool(span["offset_fallback"])
                for span in ranked
            ),
            "frozen_c3_pages_zero_based": c3_zero,
            "frozen_c3_pages_display": [
                page + 1 for page in c3_zero
            ],
            "A3_TEXT_FROZEN": {
                "accepted": frozen_accepted,
                "accepted_pages_display": sorted({
                    int(item["page_idx"]) + 1
                    for item in frozen_accepted
                }),
                "retained_qwen_content_tokens": int(
                    frozen["retained_qwen_content_tokens"]
                ),
                "packed_content_sha256": canonical_sha([
                    {
                        "page": int(item["page_idx"]) + 1,
                        "text": item["text"],
                    }
                    for item in frozen_accepted
                ]),
            },
            "A3_V2_RERANK": {
                "reranked_spans": ranked,
                "packing_records": packed["records"],
                "accepted": packed["accepted"],
                "accepted_pages_display": sorted({
                    int(item["display_page"])
                    for item in packed["accepted"]
                }),
                "accepted_spans": packed["accepted_spans"],
                "retained_qwen_content_tokens": packed[
                    "retained_qwen_content_tokens"
                ],
                "packed_content_sha256": canonical_sha([
                    {
                        "page": item["display_page"],
                        "text": item["text"],
                    }
                    for item in packed["accepted"]
                ]),
            },
            "latency_ms": {
                "span_build": span_build_ms,
                "reranker_scoring": score_ms,
                "packing": pack_ms,
                "total_query_side": total_ms,
            },
        }
        results.append(result)
        span_build_times.append(span_build_ms)
        score_times.append(score_ms)
        pack_times.append(pack_ms)
        total_times.append(total_ms)
        if position % 10 == 0 or position == SUBSET_N:
            print(json.dumps({
                "completed": position,
                "total": SUBSET_N,
                "last_total_ms": round(total_ms, 2),
            }), flush=True)

    write_jsonl(RAW, results)
    try:
        import psutil

        cpu_rss_mb = (
            psutil.Process().memory_info().rss / 1024**2
        )
    except Exception:
        cpu_rss_mb = None
    lock = {
        "schema_version": 1,
        "status": "A3_V2_STRUCTURE_RERANK_RAW_LOCKED_NO_GOLD",
        "created_utc": now(),
        "scientific_status": [
            "EXPLORATORY_SMOKE_ONLY",
            "REUSED_EXPOSED_POPULATION",
            "NO_NEW_SCIENTIFIC_CLAIM",
        ],
        "prereg_commit": prereg_commit,
        "population_manifest_sha256": sha_file(POPULATION),
        "config_manifest_sha256": sha_file(CONFIG),
        "raw_path": RAW.relative_to(ROOT).as_posix(),
        "raw_sha256": sha_file(RAW),
        "rows": len(results),
        "unique_samples": len({
            row["sample_id"] for row in results
        }),
        "unique_documents": len({
            row["doc_id"] for row in results
        }),
        "reranker": {
            "model": RERANKER_MODEL,
            "revision": RERANKER_REVISION,
            "device": str(device),
            "dtype": str(dtype),
            "model_load_ms": model_load_ms,
        },
        "latency_ms": {
            "span_build": describe(span_build_times),
            "reranker_scoring": describe(score_times),
            "packing": describe(pack_times),
            "total_query_side": describe(total_times),
        },
        "memory": {
            "CUDA_peak_allocated_mb": (
                torch.cuda.max_memory_allocated() / 1024**2
                if device.type == "cuda"
                else 0.0
            ),
            "CUDA_peak_reserved_mb": (
                torch.cuda.max_memory_reserved() / 1024**2
                if device.type == "cuda"
                else 0.0
            ),
            "CPU_RSS_mb_at_end": cpu_rss_mb,
            "OOM": 0,
            "CPU_offload": device.type != "cuda",
        },
        "call_accounting": {
            "Qwen3": 0,
            "OpenAI_GPT_external": 0,
            "ColPali": 0,
            "BGE_retrieval": 0,
            "OCR": 0,
            "PDF_render": 0,
            "cross_encoder_query_batches": sum(
                math.ceil(
                    row["reranked_span_count"]
                    / RERANK_BATCH_SIZE
                )
                for row in results
            ),
        },
        "gold_labels_loaded": False,
        "ACC_F1_calculated": False,
        "quality_retry": 0,
    }
    require(
        lock["rows"]
        == lock["unique_samples"]
        == lock["unique_documents"]
        == SUBSET_N,
        "Raw population mismatch",
    )
    require(
        all(
            row["A3_V2_RERANK"][
                "retained_qwen_content_tokens"
            ] <= MAX_TEXT_TOKENS
            for row in results
        ),
        "Raw token violation",
    )
    write_json(RAW_LOCK, lock)
    print(json.dumps({
        "status": lock["status"],
        "raw_sha256": lock["raw_sha256"],
        "mean_total_ms": lock["latency_ms"][
            "total_query_side"
        ]["mean"],
        "P95_total_ms": lock["latency_ms"][
            "total_query_side"
        ]["P95_nearest_rank"],
    }, indent=2))


def retrieval_metric(
    golds: list[set[int]],
    predictions: list[set[int]],
) -> dict[str, Any]:
    require(
        len(golds) == len(predictions) == SUBSET_N,
        "Metric population mismatch",
    )
    hits = [
        bool(gold & predicted)
        for gold, predicted in zip(golds, predictions)
    ]
    recalls = [
        len(gold & predicted) / len(gold)
        for gold, predicted in zip(golds, predictions)
    ]
    complete = [
        gold <= predicted
        for gold, predicted in zip(golds, predictions)
    ]
    return {
        "n": SUBSET_N,
        "EvidenceHit": sum(hits) / SUBSET_N,
        "EvidenceRecall": sum(recalls) / SUBSET_N,
        "AllEvidenceRecall": sum(complete) / SUBSET_N,
        "hit_count": sum(hits),
        "recall_sum": sum(recalls),
        "all_count": sum(complete),
        "per_sample_hit": hits,
        "per_sample_recall": recalls,
        "per_sample_complete": complete,
    }


def public_metric(metric: dict[str, Any]) -> dict[str, Any]:
    return {
        key: metric[key]
        for key in (
            "n",
            "EvidenceHit",
            "EvidenceRecall",
            "AllEvidenceRecall",
            "hit_count",
            "recall_sum",
            "all_count",
        )
    }


def metric_delta(
    candidate: dict[str, Any],
    baseline: dict[str, Any],
) -> dict[str, float]:
    return {
        key: candidate[key] - baseline[key]
        for key in (
            "EvidenceHit",
            "EvidenceRecall",
            "AllEvidenceRecall",
        )
    }


def paired_hits(
    candidate: dict[str, Any],
    baseline: dict[str, Any],
) -> dict[str, int]:
    rescues = sum(
        new and not old
        for new, old in zip(
            candidate["per_sample_hit"],
            baseline["per_sample_hit"],
        )
    )
    regressions = sum(
        old and not new
        for new, old in zip(
            candidate["per_sample_hit"],
            baseline["per_sample_hit"],
        )
    )
    return {
        "rescues": rescues,
        "regressions": regressions,
        "net_rescues": rescues - regressions,
    }


def evaluate() -> None:
    verify_preregistered()
    require(
        RAW.is_file() and RAW_LOCK.is_file(),
        "Raw artifacts missing",
    )
    raw_commit = committed_identity(RAW)
    require(
        committed_identity(RAW_LOCK) == raw_commit,
        "Raw and lock were not frozen together",
    )
    require(
        git("merge-base", "HEAD", raw_commit) == raw_commit,
        "Raw lock commit is not ancestor",
    )
    raw_lock = read_json(RAW_LOCK)
    require(
        raw_lock["status"]
        == "A3_V2_STRUCTURE_RERANK_RAW_LOCKED_NO_GOLD",
        "Raw status mismatch",
    )
    require(
        raw_lock["raw_sha256"] == sha_file(RAW),
        "Raw SHA mismatch",
    )
    require(
        raw_lock["gold_labels_loaded"] is False
        and raw_lock["ACC_F1_calculated"] is False,
        "Raw firewall mismatch",
    )
    require(
        raw_lock["call_accounting"]["Qwen3"] == 0
        and raw_lock["call_accounting"][
            "OpenAI_GPT_external"
        ] == 0,
        "Forbidden call detected",
    )

    population = read_json(POPULATION)["rows"]
    raw = read_jsonl(RAW)
    require(
        [row["sample_id"] for row in raw]
        == [row["sample_id"] for row in population],
        "Raw/population order mismatch",
    )
    audited_rows = {
        row["sample_id"]: row
        for row in read_json(AUDITED)["audited_rows"]
    }
    golds = [
        set(
            int(page)
            for page in audited_rows[row["sample_id"]][
                "gold_pages_display_1_based"
            ]
        )
        for row in raw
    ]
    require(all(gold for gold in golds), "Empty gold set")
    baseline_text_pages = [
        set(
            int(page)
            for page in row["A3_TEXT_FROZEN"][
                "accepted_pages_display"
            ]
        )
        for row in raw
    ]
    candidate_text_pages = [
        set(
            int(page)
            for page in row["A3_V2_RERANK"][
                "accepted_pages_display"
            ]
        )
        for row in raw
    ]
    c3_pages = [
        set(
            int(page)
            for page in row["frozen_c3_pages_display"]
        )
        for row in raw
    ]
    baseline_union_pages = [
        visual | text
        for visual, text in zip(c3_pages, baseline_text_pages)
    ]
    candidate_union_pages = [
        visual | text
        for visual, text in zip(c3_pages, candidate_text_pages)
    ]

    baseline_text = retrieval_metric(golds, baseline_text_pages)
    candidate_text = retrieval_metric(golds, candidate_text_pages)
    baseline_union = retrieval_metric(golds, baseline_union_pages)
    candidate_union = retrieval_metric(
        golds,
        candidate_union_pages,
    )
    visual = retrieval_metric(golds, c3_pages)
    text_pairs = paired_hits(candidate_text, baseline_text)
    union_pairs = paired_hits(candidate_union, baseline_union)
    text_delta = metric_delta(candidate_text, baseline_text)
    union_delta = metric_delta(candidate_union, baseline_union)
    baseline_tokens = [
        int(
            row["A3_TEXT_FROZEN"][
                "retained_qwen_content_tokens"
            ]
        )
        for row in raw
    ]
    candidate_tokens = [
        int(
            row["A3_V2_RERANK"][
                "retained_qwen_content_tokens"
            ]
        )
        for row in raw
    ]
    changed = [
        row["A3_TEXT_FROZEN"]["packed_content_sha256"]
        != row["A3_V2_RERANK"]["packed_content_sha256"]
        for row in raw
    ]

    baseline_text_miss_v2_hit = sum(
        not bool(gold & old) and bool(gold & new)
        for gold, old, new in zip(
            golds,
            baseline_text_pages,
            candidate_text_pages,
        )
    )
    baseline_text_hit_v2_miss = sum(
        bool(gold & old) and not bool(gold & new)
        for gold, old, new in zip(
            golds,
            baseline_text_pages,
            candidate_text_pages,
        )
    )
    c3_miss_union_rescue = sum(
        not bool(gold & visual_pages)
        and not bool(gold & old_union)
        and bool(gold & new_union)
        for gold, visual_pages, old_union, new_union in zip(
            golds,
            c3_pages,
            baseline_union_pages,
            candidate_union_pages,
        )
    )
    c3_hit_incomplete_v2_complete = sum(
        bool(gold & visual_pages)
        and not gold <= visual_pages
        and not gold <= old_union
        and gold <= new_union
        for gold, visual_pages, old_union, new_union in zip(
            golds,
            c3_pages,
            baseline_union_pages,
            candidate_union_pages,
        )
    )

    latency = raw_lock["latency_ms"]["total_query_side"]
    strong = (
        (
            union_delta["EvidenceHit"] >= 0.015
            or union_delta["EvidenceRecall"] >= 0.020
            or union_delta["AllEvidenceRecall"] >= 0.020
        )
        and union_pairs["net_rescues"] >= 2
        and min(union_delta.values()) >= -0.010
        and latency["mean"] <= 1000
        and latency["P95_nearest_rank"] <= 2000
    )
    no_signal = (
        all(value <= 0 for value in union_delta.values())
        or (
            union_pairs["regressions"]
            >= union_pairs["rescues"]
            and union_delta["EvidenceRecall"] < 0.020
            and union_delta["AllEvidenceRecall"] < 0.020
        )
        or union_delta["AllEvidenceRecall"] < -0.010
        or latency["mean"] > 3000
    )
    if strong:
        decision = (
            "STRONG_SIGNAL_OPEN_INDEPENDENT_A3_V2_MILESTONE"
        )
    elif no_signal:
        decision = "NO_SIGNAL_STOP_A3_V2"
    else:
        decision = "WEAK_SIGNAL_STOP_A3_V2"

    metrics = {
        "schema_version": 1,
        "status": "COMPLETE_RETRIEVAL_ONLY",
        "scientific_status": [
            "EXPLORATORY_SMOKE_ONLY",
            "REUSED_EXPOSED_POPULATION",
            "NO_NEW_SCIENTIFIC_CLAIM",
        ],
        "population_n": SUBSET_N,
        "frozen_C3": public_metric(visual),
        "A3_TEXT_FROZEN": {
            "text": public_metric(baseline_text),
            "C3_union": public_metric(baseline_union),
            "packed_tokens": describe(baseline_tokens),
        },
        "A3_V2_RERANK": {
            "text": public_metric(candidate_text),
            "C3_union": public_metric(candidate_union),
            "packed_tokens": describe(candidate_tokens),
        },
        "delta_candidate_minus_baseline": {
            "text": text_delta,
            "C3_union": union_delta,
        },
        "paired_EvidenceHit": {
            "text": text_pairs,
            "C3_union": union_pairs,
        },
        "changed_packed_evidence": {
            "count": sum(changed),
            "rate": sum(changed) / SUBSET_N,
        },
        "engineering": {
            "latency_ms": raw_lock["latency_ms"],
            "reranker": raw_lock["reranker"],
            "memory": raw_lock["memory"],
        },
        "decision": decision,
    }
    write_json(METRICS, metrics)

    categories: dict[str, list[dict[str, Any]]] = defaultdict(list)
    per_sample = []
    for index, row in enumerate(raw):
        old_hit = baseline_text["per_sample_hit"][index]
        new_hit = candidate_text["per_sample_hit"][index]
        old_union_hit = baseline_union["per_sample_hit"][index]
        new_union_hit = candidate_union["per_sample_hit"][index]
        if not old_union_hit and new_union_hit:
            category = "C3_UNION_RESCUE"
        elif old_union_hit and not new_union_hit:
            category = "C3_UNION_REGRESSION"
        elif not old_hit and new_hit:
            category = "TEXT_RESCUE_NO_UNION_CHANGE"
        elif old_hit and not new_hit:
            category = "TEXT_REGRESSION_NO_UNION_CHANGE"
        else:
            category = "NO_HIT_STATE_CHANGE"
        item = {
            "sample_id": row["sample_id"],
            "doc_id": row["doc_id"],
            "category": category,
            "gold_pages_display": sorted(golds[index]),
            "C3_pages_display": sorted(c3_pages[index]),
            "baseline_text_pages_display": sorted(
                baseline_text_pages[index]
            ),
            "candidate_text_pages_display": sorted(
                candidate_text_pages[index]
            ),
            "baseline_text_hit": old_hit,
            "candidate_text_hit": new_hit,
            "baseline_union_hit": old_union_hit,
            "candidate_union_hit": new_union_hit,
        }
        per_sample.append(item)
        categories[category].append(item)
    examples = {
        category: sorted(
            items,
            key=lambda item: item["sample_id"],
        )[:3]
        for category, items in sorted(categories.items())
        if items
    }
    diagnostics = {
        "schema_version": 1,
        "status": "DESCRIPTIVE_ONLY_NO_TUNING",
        "baseline_text_miss_to_V2_hit": (
            baseline_text_miss_v2_hit
        ),
        "baseline_text_hit_to_V2_miss": (
            baseline_text_hit_v2_miss
        ),
        "C3_miss_to_union_V2_rescue": (
            c3_miss_union_rescue
        ),
        "C3_hit_incomplete_to_V2_union_complete": (
            c3_hit_incomplete_v2_complete
        ),
        "category_counts": {
            category: len(items)
            for category, items in sorted(categories.items())
        },
        "representative_examples_deterministic": examples,
        "per_sample": per_sample,
    }
    write_json(DIAGNOSTICS, diagnostics)

    write_report(
        decision=decision,
        raw_lock=raw_lock,
        raw_commit=raw_commit,
        baseline_text=baseline_text,
        candidate_text=candidate_text,
        baseline_union=baseline_union,
        candidate_union=candidate_union,
        text_delta=text_delta,
        union_delta=union_delta,
        text_pairs=text_pairs,
        union_pairs=union_pairs,
        baseline_tokens=baseline_tokens,
        candidate_tokens=candidate_tokens,
        changed_count=sum(changed),
        baseline_text_miss_v2_hit=baseline_text_miss_v2_hit,
        baseline_text_hit_v2_miss=baseline_text_hit_v2_miss,
        c3_miss_union_rescue=c3_miss_union_rescue,
        c3_hit_incomplete_v2_complete=(
            c3_hit_incomplete_v2_complete
        ),
    )

    checks = {
        "exploratory_labels_present": True,
        "population_120_documents_120": (
            len(raw)
            == len({row["doc_id"] for row in raw})
            == SUBSET_N
        ),
        "raw_committed_before_evaluation": bool(raw_commit),
        "raw_sha_matches_lock": (
            raw_lock["raw_sha256"] == sha_file(RAW)
        ),
        "token_cap_respected": (
            max(candidate_tokens) <= MAX_TEXT_TOKENS
        ),
        "Qwen_calls_zero": (
            raw_lock["call_accounting"]["Qwen3"] == 0
        ),
        "external_calls_zero": (
            raw_lock["call_accounting"][
                "OpenAI_GPT_external"
            ] == 0
        ),
        "BGE_retrieval_reruns_zero": (
            raw_lock["call_accounting"]["BGE_retrieval"] == 0
        ),
        "OCR_and_render_zero": (
            raw_lock["call_accounting"]["OCR"] == 0
            and raw_lock["call_accounting"]["PDF_render"] == 0
        ),
        "metrics_retrieval_only": True,
        "decision_allowed": decision in {
            "STRONG_SIGNAL_OPEN_INDEPENDENT_A3_V2_MILESTONE",
            "WEAK_SIGNAL_STOP_A3_V2",
            "NO_SIGNAL_STOP_A3_V2",
        },
    }
    acceptance = {
        "schema_version": 1,
        "status": "PASS" if all(checks.values()) else "FAIL",
        "passed": sum(checks.values()),
        "total": len(checks),
        "checks": checks,
    }
    write_json(ACCEPTANCE, acceptance)
    require(acceptance["status"] == "PASS", "Acceptance failed")
    result_lock = {
        "schema_version": 1,
        "status": "A3_V2_STRUCTURE_RERANK_SMOKE_LOCKED_STOP",
        "scientific_status": [
            "EXPLORATORY_SMOKE_ONLY",
            "REUSED_EXPOSED_POPULATION",
            "NO_NEW_SCIENTIFIC_CLAIM",
        ],
        "decision": decision,
        "raw_commit": raw_commit,
        "artifacts": {
            path.name: sha_file(path)
            for path in (
                POPULATION,
                CONFIG,
                RAW,
                RAW_LOCK,
                METRICS,
                DIAGNOSTICS,
                REPORT,
                ACCEPTANCE,
            )
        },
        "call_accounting": raw_lock["call_accounting"],
        "QA_stage_authorized": False,
        "STOP": True,
    }
    write_json(RESULT_LOCK, result_lock)
    print(json.dumps({
        "status": result_lock["status"],
        "decision": decision,
        "baseline_union": public_metric(baseline_union),
        "candidate_union": public_metric(candidate_union),
        "delta": union_delta,
        "paired": union_pairs,
    }, indent=2))


def write_report(
    *,
    decision: str,
    raw_lock: dict[str, Any],
    raw_commit: str,
    baseline_text: dict[str, Any],
    candidate_text: dict[str, Any],
    baseline_union: dict[str, Any],
    candidate_union: dict[str, Any],
    text_delta: dict[str, float],
    union_delta: dict[str, float],
    text_pairs: dict[str, int],
    union_pairs: dict[str, int],
    baseline_tokens: list[int],
    candidate_tokens: list[int],
    changed_count: int,
    baseline_text_miss_v2_hit: int,
    baseline_text_hit_v2_miss: int,
    c3_miss_union_rescue: int,
    c3_hit_incomplete_v2_complete: int,
) -> None:
    percentage = lambda value: f"{100 * value:.2f}%"
    pp = lambda value: f"{100 * value:+.2f} pp"
    latency = raw_lock["latency_ms"]["total_query_side"]
    lines = [
        "THIS IS AN EXPLORATORY SMOKE TEST ON A REUSED POPULATION. IT DOES NOT CREATE A NEW CONFIRMATORY CLAIM.",
        "",
        "# A3-V2 Structure-Aware Evidence Span + Cross-Encoder Rerank Smoke Report",
        "",
        "## Status",
        "",
        "- STATUS = EXPLORATORY_SMOKE_ONLY",
        "- POPULATION = REUSED / EXPOSED",
        "- NO_NEW_SCIENTIFIC_CLAIM",
        f"- Decision: {decision}",
        "- Retrieval-only; no Qwen3 generation and no external evaluator/API.",
        "",
        "## Exact baseline and candidate",
        "",
        "- Comparator A3_TEXT_FROZEN: frozen independent BGE-M3 top-3 text packing, maximum three chunks, 1,024 Qwen content tokens.",
        f"- Candidate A3_V2_RERANK: frozen dense top-20, deterministic native-text spans, {RERANKER_MODEL} revision {RERANKER_REVISION}, fixed 1,024-token packing.",
        "- Frozen C3 pages are unchanged and are used only for union metrics.",
        "",
        "## Population",
        "",
        f"- {SUBSET_N} answerable QA from {SUBSET_N} distinct documents.",
        f"- Seed {SEED}; deterministic SHA-256 document-balanced sampling.",
        "- No gold label, answer outcome, hit/miss state, or known failure was used for selection.",
        f"- Population manifest SHA-256: {sha_file(POPULATION)}.",
        "",
        "## Structure-aware implementation",
        "",
        "Native page text came from the frozen PyMuPDF cache. Frozen BGE token offsets were mapped to native character windows. Blank-line blocks were classified by fixed surface rules as heading, paragraph, table-like, list, or caption. Nearby heading/caption context could be attached under the frozen distance rules; long blocks were candidate-centered clipped; failures fell back to exact frozen chunk text. Up to four blocks per candidate were created and exact overlap duplicates were merged. No semantic parser, OCR, VLM, gold evidence, or answer text was used.",
        "",
        "## Retrieval results",
        "",
        "| Arm | Text Hit | Text Recall | Text AllRecall | C3-union Hit | C3-union Recall | C3-union AllRecall |",
        "|---|---:|---:|---:|---:|---:|---:|",
        (
            f"| A3_TEXT_FROZEN | {percentage(baseline_text['EvidenceHit'])} | "
            f"{percentage(baseline_text['EvidenceRecall'])} | "
            f"{percentage(baseline_text['AllEvidenceRecall'])} | "
            f"{percentage(baseline_union['EvidenceHit'])} | "
            f"{percentage(baseline_union['EvidenceRecall'])} | "
            f"{percentage(baseline_union['AllEvidenceRecall'])} |"
        ),
        (
            f"| A3_V2_RERANK | {percentage(candidate_text['EvidenceHit'])} | "
            f"{percentage(candidate_text['EvidenceRecall'])} | "
            f"{percentage(candidate_text['AllEvidenceRecall'])} | "
            f"{percentage(candidate_union['EvidenceHit'])} | "
            f"{percentage(candidate_union['EvidenceRecall'])} | "
            f"{percentage(candidate_union['AllEvidenceRecall'])} |"
        ),
        (
            f"| Delta | {pp(text_delta['EvidenceHit'])} | "
            f"{pp(text_delta['EvidenceRecall'])} | "
            f"{pp(text_delta['AllEvidenceRecall'])} | "
            f"{pp(union_delta['EvidenceHit'])} | "
            f"{pp(union_delta['EvidenceRecall'])} | "
            f"{pp(union_delta['AllEvidenceRecall'])} |"
        ),
        "",
        f"- Text EvidenceHit rescues/regressions/net: {text_pairs['rescues']} / {text_pairs['regressions']} / {text_pairs['net_rescues']}.",
        f"- C3-union EvidenceHit rescues/regressions/net: {union_pairs['rescues']} / {union_pairs['regressions']} / {union_pairs['net_rescues']}.",
        f"- Packed evidence changed for {changed_count}/{SUBSET_N} queries.",
        "",
        "## Packing and engineering",
        "",
        "| Measure | A3 frozen | A3-V2 |",
        "|---|---:|---:|",
        f"| Mean packed tokens | {statistics.fmean(baseline_tokens):.2f} | {statistics.fmean(candidate_tokens):.2f} |",
        f"| P50 packed tokens | {statistics.median(baseline_tokens):.2f} | {statistics.median(candidate_tokens):.2f} |",
        f"| P95 packed tokens | {nearest_rank(baseline_tokens, 0.95):.2f} | {nearest_rank(candidate_tokens, 0.95):.2f} |",
        "",
        f"- Reranker model load: {raw_lock['reranker']['model_load_ms']:.2f} ms.",
        f"- Mean/P95 span build: {raw_lock['latency_ms']['span_build']['mean']:.2f} / {raw_lock['latency_ms']['span_build']['P95_nearest_rank']:.2f} ms.",
        f"- Mean/P95 reranker scoring: {raw_lock['latency_ms']['reranker_scoring']['mean']:.2f} / {raw_lock['latency_ms']['reranker_scoring']['P95_nearest_rank']:.2f} ms.",
        f"- Mean/P95 packing: {raw_lock['latency_ms']['packing']['mean']:.2f} / {raw_lock['latency_ms']['packing']['P95_nearest_rank']:.2f} ms.",
        f"- Mean/P95 total query-side latency after model load: {latency['mean']:.2f} / {latency['P95_nearest_rank']:.2f} ms.",
        f"- CUDA peak allocated/reserved: {raw_lock['memory']['CUDA_peak_allocated_mb']:.2f} / {raw_lock['memory']['CUDA_peak_reserved_mb']:.2f} MB.",
        f"- OOM: {raw_lock['memory']['OOM']}; CPU offload: {raw_lock['memory']['CPU_offload']}.",
        "",
        "## Frozen diagnostics — not used for tuning",
        "",
        f"- Baseline text miss to V2 text hit: {baseline_text_miss_v2_hit}.",
        f"- Baseline text hit to V2 text miss: {baseline_text_hit_v2_miss}.",
        f"- Baseline C3-union miss to V2 union hit: {c3_miss_union_rescue}.",
        f"- C3 hit-but-incomplete and baseline-union incomplete to V2-union complete: {c3_hit_incomplete_v2_complete}.",
        "- Representative examples are selected deterministically by category then sample ID in retrieval_diagnostics.json. No post-result change was made.",
        "",
        "## Provenance and lifecycle",
        "",
        f"- Preregistration was committed before scoring: {raw_lock['prereg_commit']}.",
        f"- Raw retrieval and raw lock were committed before evaluation: {raw_commit}.",
        f"- Raw SHA-256: {raw_lock['raw_sha256']}.",
        "- Qwen3/OpenAI/GPT/ColPali/BGE-retrieval/OCR/PDF-render calls: 0/0/0/0/0/0/0.",
        "",
        "## Interpretation and decision",
        "",
        f"The preregistered exploratory routing heuristic produced {decision}. This result is limited to a reused/exposed 120-query smoke subset. It does not alter A0/A3, reopen any closed Hybrid-V2 branch, establish deployment value, or support external generalization.",
        "",
        "No QA stage is authorized by this report. If the signal is strong, the only next step is to propose an independently preregistered, document-disjoint milestone and wait for human authorization. If weak/no-signal, this branch stops and frozen A0/A3 remain unchanged.",
        "",
    ]
    REPORT.write_text(
        "\n".join(lines),
        encoding="utf-8",
        newline="\n",
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "stage",
        choices=["prepare", "run", "evaluate"],
    )
    args = parser.parse_args()
    if args.stage == "prepare":
        prepare()
    elif args.stage == "run":
        raw_run()
    else:
        evaluate()


if __name__ == "__main__":
    main()
