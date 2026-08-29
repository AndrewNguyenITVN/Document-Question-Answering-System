from __future__ import annotations

import hashlib
import json
import random
import subprocess
from pathlib import Path

from .config import (
    OUTPUTS,
    PROJECT,
    ROOT,
    SCREEN_MAX_NEW_TOKENS,
    SCREEN_PROMPT,
    SEED,
    STARTING_COMMIT,
    TECHNICAL_N,
    reader_config,
    sha256_text,
)
from .io_utils import now_utc, read_json, read_jsonl, sha256_file, write_json


CATEGORIES = ("single_page", "cross_page", "table", "chart_figure", "text_layout")
MIN_PER_CATEGORY = 4


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def _safe_population_rows(path: Path) -> dict[str, dict]:
    rows = read_json(path)
    safe: dict[str, dict] = {}
    for row in rows:
        # Explicit whitelist: answer and gold/evidence-page fields are never retained.
        safe[row["sample_id"]] = {
            "sample_id": row["sample_id"],
            "doc_id": row["doc_id"],
            "question": row["question"],
            "category_tags": list(row["category_tags"]),
        }
    return safe


def _choose(rows: list[dict]) -> list[dict]:
    rng = random.Random(SEED)
    shuffled = list(rows)
    rng.shuffle(shuffled)
    chosen: list[dict] = []
    chosen_ids: set[str] = set()
    counts = {category: 0 for category in CATEGORIES}

    while any(counts[category] < MIN_PER_CATEGORY for category in CATEGORIES):
        progress = False
        for row in shuffled:
            if row["sample_id"] in chosen_ids:
                continue
            tags = set(row["category_tags"])
            if any(category in tags and counts[category] < MIN_PER_CATEGORY for category in CATEGORIES):
                chosen.append(row)
                chosen_ids.add(row["sample_id"])
                for category in CATEGORIES:
                    if category in tags:
                        counts[category] += 1
                progress = True
                break
        if not progress:
            raise RuntimeError(f"unable to satisfy category coverage: {counts}")

    for row in shuffled:
        if len(chosen) == TECHNICAL_N:
            break
        if row["sample_id"] not in chosen_ids:
            chosen.append(row)
            chosen_ids.add(row["sample_id"])
    if len(chosen) != TECHNICAL_N:
        raise RuntimeError(f"expected {TECHNICAL_N} unique cases, got {len(chosen)}")
    return chosen


def prepare() -> dict:
    if git("rev-parse", "HEAD") != STARTING_COMMIT:
        raise RuntimeError("starting HEAD does not match frozen R3C failure commit")
    if git("branch", "--show-current") != "r4-sleuth-lite-technical-gate":
        raise RuntimeError("R4.0 must run on isolated technical branch")

    r4_pre = ROOT / "R4_SLEUTH_LITE_DESIGN_REVIEW.md"
    c5_inputs = ROOT / "f12_final_reader64_test" / "outputs" / "f12_c5_page_inputs.jsonl"
    c5_rankings = ROOT / "f11_final_retrieval_test" / "outputs" / "f11_c5_pages.jsonl"
    expected_c5_sha = "b0e1bf539e108cc642f523e8f2661bad9f9e0a74d858aff2d930773f1339c772"
    if sha256_file(c5_inputs) != expected_c5_sha:
        raise RuntimeError("persisted final150 C5 input SHA mismatch")

    validation_population_path = ROOT / "validation_population_test" / "outputs" / "validation150_population.json"
    validation_rankings_path = ROOT / "validation_retrieval_v11_test" / "outputs" / "b1_colpali_full_rankings.jsonl"
    validation_pages_root = ROOT / "validation_retrieval_v11_test" / "cache" / "b1_pages"
    safe_population = _safe_population_rows(validation_population_path)
    rankings = {row["sample_id"]: row for row in read_jsonl(validation_rankings_path)}
    final_rows = read_jsonl(c5_inputs)
    final_ids = {row["sample_id"] for row in final_rows}
    final_docs = {row["doc_id"] for row in final_rows}

    candidates: list[dict] = []
    for sample_id, safe in safe_population.items():
        ranking = rankings[sample_id]
        if sample_id in final_ids or safe["doc_id"] in final_docs:
            raise RuntimeError(f"validation case overlaps final150: {sample_id}")
        top5 = sorted(ranking["ranking"], key=lambda item: item["rank"])[:5]
        if [item["rank"] for item in top5] != [1, 2, 3, 4, 5]:
            raise RuntimeError(f"invalid persisted top-5 ranking for {sample_id}")
        page_records = []
        for item in top5:
            image_path = validation_pages_root / safe["doc_id"] / f"page_{item['page_idx']:04d}.png"
            if not image_path.is_file():
                raise FileNotFoundError(image_path)
            page_records.append(
                {
                    "c5_rank": f"P{item['rank']}",
                    "page_idx_zero_based": item["page_idx"],
                    "image_path": str(image_path.resolve()),
                    "image_sha256": sha256_file(image_path),
                }
            )
        candidates.append(
            {
                **safe,
                "question_sha256": hashlib.sha256(safe["question"].encode("utf-8")).hexdigest(),
                "pages": page_records,
            }
        )

    chosen = _choose(candidates)
    manifest_rows = []
    for row in chosen:
        flags = {category: category in set(row["category_tags"]) for category in CATEGORIES}
        manifest_rows.append(
            {
                "sample_id": row["sample_id"],
                "doc_id": row["doc_id"],
                "question_sha256": row["question_sha256"],
                "category_flags": flags,
                "five_test_pages": row["pages"],
            }
        )
    category_counts = {
        category: sum(int(row["category_flags"][category]) for row in manifest_rows)
        for category in CATEGORIES
    }

    rollback = {
        "schema_version": 1,
        "created_utc": now_utc(),
        "milestone": "R4.0 SLEUTH-Lite technical feasibility gate",
        "starting_branch": "r4-sleuth-lite-technical-gate",
        "starting_head": STARTING_COMMIT,
        "frozen_history": {
            "R1": {"tag": "r1-qwen3-vl-8b-reader-upgrade-v1", "target": git("rev-list", "-n", "1", "r1-qwen3-vl-8b-reader-upgrade-v1")},
            "R2": {"tag": "r2-qwen3-oracle-decomposition-v1", "target": git("rev-list", "-n", "1", "r2-qwen3-oracle-decomposition-v1")},
            "R3B-A": {"tag": "r3b-a-locked-auto-roi-evaluation-v1", "target": git("rev-list", "-n", "1", "r3b-a-locked-auto-roi-evaluation-v1")},
            "R3C": {"failure_commit": STARTING_COMMIT, "status": "FAIL_CLOSED_BEFORE_FINAL150", "decision": "SHOOTOUT_INCOMPLETE"},
        },
        "r4_pre": {"path": str(r4_pre.relative_to(ROOT)), "sha256": sha256_file(r4_pre), "decision": "GO_R4_WITH_MODIFICATIONS"},
        "persisted_c5": {
            "input_path": str(c5_inputs.relative_to(ROOT)),
            "input_sha256": sha256_file(c5_inputs),
            "ranking_path": str(c5_rankings.relative_to(ROOT)),
            "ranking_sha256": sha256_file(c5_rankings),
            "samples": len(final_rows),
            "unique_page_images": len({page["image_sha256"] for row in final_rows for page in row["page_images"]}),
            "retrieval_rerun": False,
        },
    }
    screen_config = {
        "schema_version": 1,
        "created_utc": now_utc(),
        "scientific_status": "TECHNICAL_ONLY_NON_FINAL150",
        **reader_config(),
        "screen": {
            "prompt": SCREEN_PROMPT,
            "prompt_sha256": sha256_text(SCREEN_PROMPT),
            "max_new_tokens": SCREEN_MAX_NEW_TOKENS,
            "do_sample": False,
            "format": "plain_text_bounded",
            "chain_of_thought_requested": False,
        },
        "population": {
            "source": "validation150 with persisted ColPali B1 top-5 rankings",
            "seed": SEED,
            "n": TECHNICAL_N,
            "final150_sample_overlap": 0,
            "final150_document_overlap": 0,
        },
    }
    population_doc = {
        "schema_version": 1,
        "created_utc": now_utc(),
        "purpose": "format and hardware stress coverage only; no quality evaluation",
        "source_population": "validation150",
        "source_population_sha256": sha256_file(validation_population_path),
        "persisted_ranking_sha256": sha256_file(validation_rankings_path),
        "selection_seed": SEED,
        "n": len(manifest_rows),
        "unique_sample_ids": len({row["sample_id"] for row in manifest_rows}),
        "category_counts": category_counts,
        "final150_sample_overlap": 0,
        "final150_document_overlap": 0,
        "contains_gold_answers": False,
        "contains_gold_page_ids": False,
        "samples": manifest_rows,
    }

    write_json(PROJECT / "R4_ROLLBACK_POINT.json", rollback)
    write_json(PROJECT / "R4_SCREEN_TECHNICAL_CONFIG.json", screen_config)
    write_json(OUTPUTS / "r4_technical_population.json", population_doc)
    return {"population": population_doc, "screen_config": screen_config, "rollback": rollback}
