from __future__ import annotations

from collections import Counter
from pathlib import Path

from .config import F13_ORACLE_INPUTS, OUTPUTS, POPULATION, R1_PREREGISTERED
from .io_utils import canonical_sha, read_json, read_jsonl, sha256_file, write_jsonl
from .provenance import verify_provenance


def prepare_oracle_manifest() -> dict:
    verify_provenance()
    population = read_json(POPULATION)
    frozen_inputs = read_jsonl(F13_ORACLE_INPUTS)
    cfg = read_json(R1_PREREGISTERED)
    if len(population) != 150 or len(frozen_inputs) != 150:
        raise RuntimeError("Oracle manifest source population mismatch")
    output: list[dict] = []
    hash_checks = 0
    for meta, source in zip(population, frozen_inputs):
        if source["sample_id"] != meta["sample_id"] or source["doc_id"] != meta["doc_id"]:
            raise RuntimeError("F1.3 Oracle input order mismatch")
        pages = source["audited_gold_pages"]
        paths = source["ordered_png_paths"]
        hashes = source["page_image_sha256"]
        if source["ordered_pages"] != pages:
            raise RuntimeError(f"F1.3 gold-page order mismatch: {source['sample_id']}")
        if not (len(pages) == len(paths) == len(hashes) == source["gold_page_count"]):
            raise RuntimeError(f"Gold-page cardinality mismatch: {source['sample_id']}")
        if len(pages) != len(set(pages)):
            raise RuntimeError(f"Duplicate audited gold page: {source['sample_id']}")
        if not 1 <= len(pages) <= 6:
            raise RuntimeError(f"Unsupported audited page count: {source['sample_id']}")
        for path_text, expected in zip(paths, hashes):
            path = Path(path_text)
            if not path.is_file() or sha256_file(path) != expected:
                raise RuntimeError(f"Frozen Oracle PNG mismatch: {path}")
            hash_checks += 1
        identity = canonical_sha({
            "sample_id": source["sample_id"],
            "question_hash": source["question_hash"],
            "gold_page_idx": pages,
            "png_sha256": hashes,
            "model_revision": cfg["model"]["revision"],
            "reader_config_hash": cfg["scientific_config_sha256"],
            "prompt_hash": cfg["prompt"]["semantic_prompt_sha256"],
        })
        output.append({
            "sample_id": source["sample_id"],
            "doc_id": source["doc_id"],
            "question": source["question"],
            "question_hash": source["question_hash"],
            "gold_page_idx": pages,
            "gold_page_count": len(pages),
            "png_paths": paths,
            "png_sha256": hashes,
            "input_identity_sha256": identity,
            "page_source": "exact F1.3 audited internal zero-based gold page mappings",
            "page_order_source": "exact deterministic F1.3 gold-page order",
            "global_page_offset": False,
            "padding": False,
            "truncation": False,
            "filler_pages": False,
            "invented_duplicates": False,
            "reranking": False,
        })
    if len({row["sample_id"] for row in output}) != 150:
        raise RuntimeError("Oracle manifest is not one-to-one")
    histogram = Counter(row["gold_page_count"] for row in output)
    if dict(sorted(histogram.items())) != {1: 88, 2: 38, 3: 12, 4: 4, 5: 4, 6: 4}:
        raise RuntimeError(f"Unexpected Oracle page-count histogram: {histogram}")
    write_jsonl(OUTPUTS / "qwen3_oracle_input_manifest.jsonl", output)
    return {"status": "PASS", "rows": 150, "pdfs": len({row['doc_id'] for row in output}), "png_hashes_verified": hash_checks, "page_count_histogram": dict(sorted(histogram.items()))}

