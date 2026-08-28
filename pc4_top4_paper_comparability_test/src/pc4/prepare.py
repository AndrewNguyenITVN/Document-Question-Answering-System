from __future__ import annotations
from datetime import datetime, timezone
from .config import C3_PAGES, C4_PAGES, C5_PAGES, OUTPUTS, PAGE_ROOT, POPULATION, PREREGISTERED, RANKINGS, config
from .frozen import verify_frozen
from .io_utils import canonical_sha, read_json, read_jsonl, sha256_file, text_sha, write_json, write_jsonl

def build_blind() -> dict:
    frozen = verify_frozen(); cfg = config(); pop = read_json(POPULATION)
    rankings = read_jsonl(RANKINGS); c3 = read_jsonl(C3_PAGES); c5 = read_jsonl(C5_PAGES)
    if not (len(rankings) == len(c3) == len(c5) == len(pop) == 150): raise RuntimeError("Frozen order/count mismatch")
    cache, rows, prefix = {}, [], []
    for meta, rank, three, five in zip(pop, rankings, c3, c5):
        sid = meta["sample_id"]
        if len({sid, rank["sample_id"], three["sample_id"], five["sample_id"]}) != 1: raise RuntimeError("Exact population order mismatch")
        pages = [int(x) for x in rank["ordered_pages"][:4]]
        if pages[:3] != three["selected_pages"] or pages != five["selected_pages"][:4]: raise RuntimeError(f"Prefix failure: {sid}")
        if len(pages) != 4 or len(set(pages)) != 4: raise RuntimeError(f"Invalid top-4: {sid}")
        paths, hashes = [], []
        for p in pages:
            if not 0 <= p < int(rank["page_count"]): raise RuntimeError(f"Invalid page index {p}: {sid}")
            path = PAGE_ROOT / rank["doc_id"] / f"page_{p:04d}.png"
            if not path.is_file(): raise FileNotFoundError(path)
            digest = cache.setdefault(str(path), sha256_file(path)); paths.append(str(path.resolve())); hashes.append(digest)
        identity = canonical_sha({"sample_id": sid, "question": meta["question"], "ordered_pages": pages, "ordered_png_sha256": hashes, "reader_config_sha256": cfg["reader"]["reader_config_sha256"], "reader_prompt_sha256": cfg["reader"]["reader_prompt_sha256"]})
        rows.append({"sample_id": sid, "doc_id": rank["doc_id"], "system": "C4", "question": meta["question"], "question_hash": text_sha(meta["question"]), "page_count": rank["page_count"], "ordered_pages": pages, "ordered_png_paths": paths, "page_image_sha256": hashes, "page_images": [{"rank": i+1, "page_idx": p, "image_path": paths[i], "image_sha256": hashes[i]} for i,p in enumerate(pages)], "page_set_sha256": canonical_sha({"ordered_pages": pages, "ordered_png_sha256": hashes}), "reader_input_identity": identity, "source_ranking_sha256": rank["ranking_sha256"], "source_full_ranking_artifact_sha256": frozen["f11_full_ranking_sha256"]})
        prefix.append({"sample_id": sid, "c3_equals_c4_prefix3": pages[:3] == three["selected_pages"], "c4_equals_c5_prefix4": pages == five["selected_pages"][:4], "ordered_pages": pages})
    write_jsonl(C4_PAGES, rows)
    page_lock = {"status": "C4_PAGE_INPUTS_FROZEN_BEFORE_GOLD", "rows": 150, "sha256": sha256_file(C4_PAGES), "gold_loaded_during_construction": False, "retrieval_rerun": False}
    write_json(OUTPUTS / "pc4_page_prefix_verification.json", {"rows": 150, "c3_prefix_pass": all(x["c3_equals_c4_prefix3"] for x in prefix), "c5_prefix_pass": all(x["c4_equals_c5_prefix4"] for x in prefix), "exact_top4": True, "valid_zero_based": True, "duplicates": 0, "all_png_exist": True, "png_identity_persisted": True, "records": prefix})
    write_json(OUTPUTS / "pc4_frozen_input_verification.json", {"created_utc": datetime.now(timezone.utc).isoformat(), "frozen": frozen, "preregistration_sha256": sha256_file(PREREGISTERED), "exact_population_order": True, "page_inputs": page_lock, "all_checks_passed": True})
    return page_lock
