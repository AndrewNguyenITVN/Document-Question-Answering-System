from __future__ import annotations

import math
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

from PIL import Image

from .io_utils import canonical_sha, git, now, read_json, read_jsonl, sha256_file, sha256_text, write_json, write_jsonl


PROJECT = Path(__file__).resolve().parents[2]
WORKSPACE = PROJECT.parent
OUTPUTS = PROJECT / "outputs"
CACHE = PROJECT / "cache"

POLICY = PROJECT / "R5_0P_FROZEN_ROI_POLICY.json"
PIPELINE_SOURCE = Path(__file__).resolve()
R4_POPULATION = WORKSPACE / "qwen3_r4_sleuth_lite" / "outputs" / "r4_technical_population.json"
R4_SAFE_INPUTS = WORKSPACE / "qwen3_r4_0b_page_selection_only" / "outputs" / "r4_0b_validation_safe_inputs.jsonl"
VALIDATION_MANIFEST = WORKSPACE / "validation_population_test" / "outputs" / "validation150_manifest.json"
PDF_ROOT = WORKSPACE / "b1_m3docrag_test" / "data" / "MMLongBench-Doc" / "documents"
FINAL150_C3 = WORKSPACE / "qwen3_reader_upgrade" / "outputs" / "qwen3_c3_raw_predictions.jsonl"
R5_0_LOCK = WORKSPACE / "qwen3_r5_single_roi" / "outputs" / "R5_0_TECHNICAL_RESULTS_LOCK.json"
R5_PRE = WORKSPACE / "R5_SINGLE_ROI_BACKUP_REVIEW.md"
R3C_REFERENCE = WORKSPACE / "qwen3_r3c_minimal_quality_upgrade" / "src" / "r3c" / "roi.py"
R3A_REGIONS = WORKSPACE / "qwen3_r3a_bottleneck_intervention" / "outputs" / "r3a_roi_candidate_manifest.jsonl"
R3C_REGIONS = WORKSPACE / "qwen3_r3c_minimal_quality_upgrade" / "outputs" / "r3c_arm_a_region_manifest.jsonl"
R3A_EMBEDDINGS = WORKSPACE / "qwen3_r3a_bottleneck_intervention" / "cache" / "roi_embeddings"
R3C_EMBEDDINGS = WORKSPACE / "qwen3_r3c_minimal_quality_upgrade" / "cache" / "roi_embeddings"

PROVENANCE_OUT = OUTPUTS / "r5_0p_provenance_verification.json"
POPULATION_OUT = OUTPUTS / "r5_0p_population_verification.json"
C3_OUT = OUTPUTS / "r5_0p_c3_input_manifest.jsonl"
REGION_OUT = OUTPUTS / "r5_0p_region_manifest.jsonl"
EMBEDDING_OUT = OUTPUTS / "r5_0p_embedding_inventory.json"
SCORES_OUT = OUTPUTS / "r5_0p_region_scores.jsonl"
SELECTED_OUT = OUTPUTS / "r5_0p_selected_roi.jsonl"
RAW_LOCK = OUTPUTS / "R5_0P_SELECTION_RAW_LOCK.json"

BACKBONE = "vidore/colpaligemma-3b-pt-448-base"
BACKBONE_REV = "30ab955d073de4a91dc5a288e8c97226647e3e5a"
ADAPTER = "vidore/colpali-v1.2"
ADAPTER_REV = "6e6cf48566f6fbb8eb429a4bf90f39006d703317"

EXPECTED_TAGS = {
    "R1": ("r1-qwen3-vl-8b-reader-upgrade-v1", "5dca621257953594785d9cb70ad8a72a620086bf"),
    "R2": ("r2-qwen3-oracle-decomposition-v1", "f7e28bc0b50b96d94050ac696d5bc03690ae9ea9"),
    "R3B_A": ("r3b-a-locked-auto-roi-evaluation-v1", "b8a9f2b2c767ec145c9cc02e625fbf6b9979a7f2"),
}


def bounds(width: int, height: int) -> list[list[int]]:
    crop_width, crop_height = math.floor(width * 0.5), math.floor(height * 0.5)
    return [
        [
            math.floor(x * (width - crop_width)),
            math.floor(y * (height - crop_height)),
            math.floor(x * (width - crop_width)) + crop_width,
            math.floor(y * (height - crop_height)) + crop_height,
        ]
        for y in (0, 0.5, 1)
        for x in (0, 0.5, 1)
    ]


def _snapshot(repository: str, revision: str) -> Path:
    path = Path.home() / ".cache" / "huggingface" / "hub" / ("models--" + repository.replace("/", "--")) / "snapshots" / revision
    if not path.is_dir():
        raise RuntimeError(f"missing frozen snapshot: {path}")
    return path


def _require_policy_lock() -> dict:
    policy = read_json(POLICY)
    if policy["implementation_source_sha256"] != sha256_file(PIPELINE_SOURCE):
        raise RuntimeError("R5_0P_FAIL_ROI_POLICY_IDENTITY: implementation SHA mismatch")
    if policy["reference_R3C_source_sha256"] != sha256_file(R3C_REFERENCE):
        raise RuntimeError("R5_0P_FAIL_ROI_POLICY_IDENTITY: R3C reference SHA mismatch")
    for path in (POLICY, PIPELINE_SOURCE):
        relative = path.relative_to(WORKSPACE).as_posix()
        if not git("log", "-n", "1", "--format=%H", "--", relative, cwd=WORKSPACE):
            raise RuntimeError(f"R5_0P_FAIL_ROI_POLICY_IDENTITY: uncommitted policy component {relative}")
        if git("status", "--porcelain", "--", relative, cwd=WORKSPACE):
            raise RuntimeError(f"R5_0P_FAIL_ROI_POLICY_IDENTITY: dirty policy component {relative}")
    expected = {
        "dpi": 288,
        "matrix": [4, 4],
        "alpha": False,
        "grid": "3x3_overlapping_half_page",
        "candidates_per_page": 9,
        "candidates_per_query": 27,
        "backbone_revision": BACKBONE_REV,
        "adapter_revision": ADAPTER_REV,
        "scoring": "query-conditioned multi-vector MaxSim",
        "tie_break": ["score_desc", "c3_rank_asc", "region_idx_asc"],
        "roi_count": 1,
    }
    if policy["identity_contract"] != expected:
        raise RuntimeError("R5_0P_FAIL_ROI_POLICY_IDENTITY: frozen contract mismatch")
    return policy


def verify_provenance() -> dict:
    tags = {}
    for key, (tag, expected) in EXPECTED_TAGS.items():
        actual = git("rev-list", "-n", "1", tag, cwd=WORKSPACE)
        tags[key] = {"tag": tag, "expected": expected, "actual": actual, "status": "PASS" if actual == expected else "FAIL"}
    r5_lock = read_json(R5_0_LOCK)
    checks = {
        "R3C": read_json(WORKSPACE / "qwen3_r3c_minimal_quality_upgrade" / "outputs" / "R3C_FAILURE_EVIDENCE_LOCK.json")["status"] == "FAIL_CLOSED_BEFORE_FINAL150",
        "R4_1A": read_json(WORKSPACE / "qwen3_r4_1a_direct_c5" / "outputs" / "r4_1a_decision.json")["final_decision"] == "DIRECT_C5_WEAK_OR_MIXED",
        "R4_1A_classification": read_json(WORKSPACE / "qwen3_r4_1a_direct_c5" / "outputs" / "r4_1a_decision.json")["strength_classification"] == "DIRECT_C5_NOT_SUPPORTED",
        "R4_0B": read_json(WORKSPACE / "qwen3_r4_0b_page_selection_only" / "outputs" / "R4_0B_TECHNICAL_RESULTS_LOCK.json")["decision"] == "R4_0B_FAIL_FORMAT",
        "R5_PRE": sha256_file(R5_PRE) == "9afab38a2b3fb4e733f7724f97b0cbadab755507fce6f3d59537968c24e6b457",
        "R5_0_commit": git("merge-base", "--is-ancestor", "a8942dda6e65e5242be7dfcb52d5be2146fc5c35", "HEAD", cwd=WORKSPACE) == "",
        "R5_0_lock_sha": sha256_file(R5_0_LOCK) == "8cdf19bef4d8d18a95488b21f99a509e992c1e0334979b055a206bcc661741e3",
        "R5_0_decision": r5_lock["decision"] == "R5_0_TECH_POPULATION_UNAVAILABLE",
        "R5_0_zero_execution": all([
            r5_lock["technical_population_n"] == 0,
            r5_lock["qwen_model_loaded"] is False,
            r5_lock["qwen_calls"] == 0,
            r5_lock["final150_calls"] == 0,
            r5_lock["evaluator_calls"] == 0,
            r5_lock["ACC_F1_calculated"] is False,
            r5_lock["R5_1_authorized"] is False,
        ]),
    }
    status = "PASS" if all(item["status"] == "PASS" for item in tags.values()) and all(checks.values()) else "FAIL"
    return {"schema_version": 1, "created_utc": now(), "status": status, "tags": tags, "checks": {k: "PASS" if v else "FAIL" for k, v in checks.items()}}


def prepare_population_and_c3() -> tuple[dict, list[dict]]:
    population = read_json(R4_POPULATION)
    safe_rows = read_jsonl(R4_SAFE_INPUTS)
    safe_by_id = {row["sample_id"]: row for row in safe_rows}
    final_rows = read_jsonl(FINAL150_C3)
    final_ids = {row["sample_id"] for row in final_rows}
    final_docs = {row["doc_id"] for row in final_rows}
    pdf_hashes = read_json(VALIDATION_MANIFEST)["dataset"]["pdf_sha256"]
    errors = []
    manifest = []
    for position, cohort_row in enumerate(population["samples"]):
        sample_id = cohort_row["sample_id"]
        safe = safe_by_id.get(sample_id)
        if safe is None:
            errors.append(f"missing persisted input: {sample_id}")
            continue
        if safe["doc_id"] != cohort_row["doc_id"]:
            errors.append(f"doc mismatch: {sample_id}")
        if sha256_text(safe["question"]) != cohort_row["question_sha256"]:
            errors.append(f"raw question hash mismatch: {sample_id}")
        if canonical_sha(safe["question"]) != safe["question_sha256"]:
            errors.append(f"canonical question hash mismatch: {sample_id}")
        if cohort_row["five_test_pages"] != safe["five_pages"]:
            errors.append(f"persisted five-page identity mismatch: {sample_id}")
        if safe["fixed_c3_pages"] != [page["page_idx_zero_based"] for page in safe["five_pages"][:3]]:
            errors.append(f"C3 != P1/P2/P3: {sample_id}")
        pages = []
        for rank, page in enumerate(safe["five_pages"][:3], 1):
            path = Path(page["image_path"])
            if not path.is_file() or sha256_file(path) != page["image_sha256"]:
                errors.append(f"page image integrity: {sample_id}:C{rank}")
            pages.append({
                "c3_rank": rank,
                "page_idx": page["page_idx_zero_based"],
                "image_path": str(path.resolve()),
                "image_sha256": page["image_sha256"],
            })
        pdf_path = PDF_ROOT / safe["doc_id"]
        if not pdf_path.is_file():
            errors.append(f"missing source PDF: {safe['doc_id']}")
            pdf_sha = None
        else:
            pdf_sha = sha256_file(pdf_path)
            if pdf_hashes.get(safe["doc_id"]) != pdf_sha:
                errors.append(f"PDF hash mismatch: {safe['doc_id']}")
        manifest.append({
            "cohort_position": position,
            "sample_id": sample_id,
            "doc_id": safe["doc_id"],
            "question": safe["question"],
            "question_sha256": cohort_row["question_sha256"],
            "question_canonical_sha256": safe["question_sha256"],
            "pdf_path": str(pdf_path.resolve()),
            "pdf_sha256": pdf_sha,
            "ordered_c3_page_ids": safe["fixed_c3_pages"],
            "pages": pages,
            "source_contract": "frozen R4 P1/P2/P3; no retrieval rerun",
        })
    sample_ids = [row["sample_id"] for row in manifest]
    doc_ids = {row["doc_id"] for row in manifest}
    sample_overlap = len(set(sample_ids) & final_ids)
    doc_overlap = len(doc_ids & final_docs)
    if len(manifest) != 20 or len(set(sample_ids)) != 20:
        errors.append("population is not 20 unique samples")
    if sample_overlap or doc_overlap:
        errors.append("final150 population overlap")
    result = {
        "schema_version": 1,
        "created_utc": now(),
        "status": "PASS" if not errors else "FAIL",
        "source": "exact frozen R4.0/R4.0B 20-sample technical cohort",
        "source_sha256": sha256_file(R4_POPULATION),
        "safe_input_sha256": sha256_file(R4_SAFE_INPUTS),
        "n": len(manifest),
        "unique_sample_ids": len(set(sample_ids)),
        "unique_document_ids": len(doc_ids),
        "final150_sample_overlap": sample_overlap,
        "final150_document_overlap": doc_overlap,
        "sample_order": sample_ids,
        "errors": errors,
        "gold_answers_loaded": False,
        "evidence_labels_loaded": False,
    }
    return result, manifest


def _historical_candidates() -> dict[tuple, dict]:
    candidates = {}
    for manifest_path in (R3A_REGIONS, R3C_REGIONS):
        if not manifest_path.is_file():
            continue
        for row in read_jsonl(manifest_path):
            for candidate in row["candidates"]:
                candidates[(candidate["doc_id"], candidate["page_idx"], candidate["region_idx"])] = candidate
    return candidates


def render_regions(c3_rows: list[dict]) -> list[dict]:
    import fitz

    usage = defaultdict(list)
    page_meta = {}
    for row in c3_rows:
        for page in row["pages"]:
            key = (row["doc_id"], page["page_idx"])
            usage[key].append({"sample_id": row["sample_id"], "c3_rank": page["c3_rank"]})
            page_meta[key] = row
    historical = _historical_candidates()
    output_rows = []
    for number, key in enumerate(sorted(page_meta), 1):
        doc_id, page_idx = key
        meta = page_meta[key]
        pdf_path = Path(meta["pdf_path"])
        target = CACHE / "roi_288dpi" / canonical_sha({"doc": doc_id})[:16] / f"page_{page_idx:04d}"
        target.mkdir(parents=True, exist_ok=True)
        with fitz.open(pdf_path) as document:
            pixmap = document.load_page(page_idx).get_pixmap(matrix=fitz.Matrix(4, 4), alpha=False)
            full = Image.frombytes("RGB", (pixmap.width, pixmap.height), pixmap.samples)
        page_candidates = []
        for region_idx, box in enumerate(bounds(full.width, full.height)):
            prior = historical.get((doc_id, page_idx, region_idx))
            compatible = bool(
                prior
                and prior.get("pdf_sha256") == meta["pdf_sha256"]
                and prior.get("dpi") == 288
                and prior.get("render_size") == [full.width, full.height]
                and prior.get("crop_coordinates_px") == box
                and Path(prior["crop_path"]).is_file()
                and sha256_file(Path(prior["crop_path"])) == prior["crop_sha256"]
            )
            if compatible:
                crop_path = Path(prior["crop_path"])
                crop_sha = prior["crop_sha256"]
                origin = "HISTORICAL_EXACT_COMPATIBLE_REUSE"
            else:
                crop_path = target / f"region_{region_idx:02d}.png"
                if not crop_path.is_file():
                    crop = full.crop(tuple(box))
                    crop.save(crop_path, format="PNG", compress_level=6)
                    crop.close()
                crop_sha = sha256_file(crop_path)
                origin = "R5_0P_OWNED"
            candidate = {
                "doc_id": doc_id,
                "pdf_path": str(pdf_path.resolve()),
                "pdf_sha256": meta["pdf_sha256"],
                "page_idx": page_idx,
                "c3_rank_occurrences": sorted(usage[key], key=lambda item: (item["sample_id"], item["c3_rank"])),
                "dpi": 288,
                "render_matrix": [4, 4],
                "alpha": False,
                "render_size": [full.width, full.height],
                "region_idx": region_idx,
                "crop_coordinates_px": box,
                "crop_width": box[2] - box[0],
                "crop_height": box[3] - box[1],
                "crop_path": str(crop_path.resolve()),
                "crop_sha256": crop_sha,
                "artifact_origin": origin,
                "render_implementation": "PyMuPDF fitz.Matrix(4,4), alpha=False; Pillow PNG compress_level=6",
            }
            candidate["candidate_identity_sha256"] = canonical_sha({
                key: candidate[key]
                for key in ("pdf_sha256", "page_idx", "dpi", "render_size", "region_idx", "crop_coordinates_px", "crop_sha256")
            })
            page_candidates.append(candidate)
        full.close()
        output_rows.append({"doc_id": doc_id, "page_idx": page_idx, "candidate_count": 9, "candidates": page_candidates})
        if number % 10 == 0 or number == len(page_meta):
            print({"rendered_unique_pages": number, "total": len(page_meta)}, flush=True)
    return output_rows


def _load_retriever():
    upstream = WORKSPACE / "b1_m3docrag_test" / "upstream" / "src"
    if str(upstream) not in sys.path:
        sys.path.insert(0, str(upstream))
    import torch
    from m3docrag.retrieval.colpali import ColPaliRetrievalModel

    retriever = ColPaliRetrievalModel(
        backbone_name_or_path=str(_snapshot(BACKBONE, BACKBONE_REV)),
        adapter_name_or_path=str(_snapshot(ADAPTER, ADAPTER_REV)),
        dtype=torch.bfloat16,
    )
    retriever.model.eval().to("cuda")
    return retriever, torch


def prepare_embeddings(region_rows: list[dict]):
    unique = {candidate["crop_sha256"]: candidate for row in region_rows for candidate in row["candidates"]}
    own_dir = CACHE / "roi_embeddings"
    own_dir.mkdir(parents=True, exist_ok=True)
    policy_identity = canonical_sha({
        "backbone": BACKBONE,
        "backbone_revision": BACKBONE_REV,
        "adapter": ADAPTER,
        "adapter_revision": ADAPTER_REV,
        "scoring": "query-conditioned multi-vector MaxSim",
    })
    records = []
    pending = []
    for crop_sha, candidate in sorted(unique.items()):
        own = own_dir / f"{crop_sha}.pt"
        historical = [R3C_EMBEDDINGS / f"{crop_sha}.pt", R3A_EMBEDDINGS / f"{crop_sha}.pt"]
        if own.is_file():
            path, origin = own, "R5_0P_OWNED_EXISTING"
        else:
            reused = next((path for path in historical if path.is_file()), None)
            if reused is not None:
                path, origin = reused, "HISTORICAL_EXACT_CROP_AND_MODEL_REUSE"
            else:
                pending.append((crop_sha, candidate, own))
                continue
        records.append({
            "crop_sha256": crop_sha,
            "embedding_path": str(path.resolve()),
            "embedding_byte_size": path.stat().st_size,
            "embedding_sha256": sha256_file(path),
            "origin": origin,
            "backbone_revision": BACKBONE_REV,
            "adapter_revision": ADAPTER_REV,
            "processor_config_identity": policy_identity,
        })
    retriever = torch = None
    if pending:
        retriever, torch = _load_retriever()
        for number, (crop_sha, candidate, own) in enumerate(pending, 1):
            with Image.open(candidate["crop_path"]) as image:
                embedding = retriever.encode_images([image.convert("RGB")], batch_size=1, to_cpu=True, use_tqdm=False)
            torch.save(embedding[0].detach().cpu(), own)
            records.append({
                "crop_sha256": crop_sha,
                "embedding_path": str(own.resolve()),
                "embedding_byte_size": own.stat().st_size,
                "embedding_sha256": sha256_file(own),
                "origin": "R5_0P_NEW",
                "backbone_revision": BACKBONE_REV,
                "adapter_revision": ADAPTER_REV,
                "processor_config_identity": policy_identity,
            })
            if number % 50 == 0 or number == len(pending):
                print({"embedded_new": number, "total_new": len(pending)}, flush=True)
    records.sort(key=lambda item: item["crop_sha256"])
    inventory = {
        "schema_version": 1,
        "created_utc": now(),
        "status": "COMPLETE",
        "backbone": {"repository": BACKBONE, "revision": BACKBONE_REV},
        "adapter": {"repository": ADAPTER, "revision": ADAPTER_REV},
        "scoring": "query-conditioned multi-vector MaxSim",
        "processor_config_identity": policy_identity,
        "total": len(records),
        "reused": sum(record["origin"].startswith("HISTORICAL") for record in records),
        "new": sum(record["origin"] == "R5_0P_NEW" for record in records),
        "owned_existing": sum(record["origin"] == "R5_0P_OWNED_EXISTING" for record in records),
        "total_bytes": sum(record["embedding_byte_size"] for record in records),
        "per_file_sha_complete": all(len(record["embedding_sha256"]) == 64 for record in records),
        "records": records,
    }
    return inventory, retriever, torch


def score_and_select(c3_rows: list[dict], region_rows: list[dict], inventory: dict, retriever=None, torch=None):
    if retriever is None:
        retriever, torch = _load_retriever()
    by_page = {(row["doc_id"], row["page_idx"]): row["candidates"] for row in region_rows}
    embedding_by_crop = {record["crop_sha256"]: record for record in inventory["records"]}
    score_rows = []
    selections = []
    for number, row in enumerate(c3_rows, 1):
        candidates = []
        for page in row["pages"]:
            candidates.extend({**candidate, "c3_rank": page["c3_rank"]} for candidate in by_page[(row["doc_id"], page["page_idx"])])
        if len(candidates) != 27:
            raise RuntimeError(f"R5_0P_FAIL_SELECTION_INTEGRITY: {row['sample_id']} has {len(candidates)} candidates")
        query = retriever.encode_queries([row["question"]], batch_size=1, to_cpu=True)
        documents = [
            torch.load(embedding_by_crop[candidate["crop_sha256"]]["embedding_path"], map_location="cpu", weights_only=True)
            for candidate in candidates
        ]
        scores = retriever.processor.score_multi_vector(query, documents)[0].detach().float().cpu().tolist()
        scored = []
        for candidate, score in zip(candidates, scores):
            scored.append({
                "sample_id": row["sample_id"],
                "doc_id": row["doc_id"],
                "question_sha256": row["question_sha256"],
                "c3_rank": candidate["c3_rank"],
                "source_page_idx": candidate["page_idx"],
                "region_idx": candidate["region_idx"],
                "crop_sha256": candidate["crop_sha256"],
                "embedding_sha256": embedding_by_crop[candidate["crop_sha256"]]["embedding_sha256"],
                "maxsim_score": float(score),
            })
        ranked = sorted(scored, key=lambda item: (-item["maxsim_score"], item["c3_rank"], item["region_idx"]))
        for rank, candidate in enumerate(ranked, 1):
            candidate["selection_sort_rank"] = rank
        score_rows.extend(ranked)
        top, runner_up = ranked[0], ranked[1]
        region = by_page[(row["doc_id"], top["source_page_idx"])][top["region_idx"]]
        exact_top_tie = top["maxsim_score"] == runner_up["maxsim_score"]
        selections.append({
            "sample_id": row["sample_id"],
            "doc_id": row["doc_id"],
            "question_sha256": row["question_sha256"],
            "question_canonical_sha256": row["question_canonical_sha256"],
            "ordered_c3_page_ids": row["ordered_c3_page_ids"],
            "ordered_c3_image_sha256": [page["image_sha256"] for page in row["pages"]],
            "selected_count": 1,
            "selected_source_page_idx": top["source_page_idx"],
            "selected_c3_rank": top["c3_rank"],
            "selected_region_idx": top["region_idx"],
            "selected_crop_path": region["crop_path"],
            "selected_crop_sha256": top["crop_sha256"],
            "selected_embedding_sha256": top["embedding_sha256"],
            "selected_maxsim_score": top["maxsim_score"],
            "runner_up_maxsim_score": runner_up["maxsim_score"],
            "score_margin": top["maxsim_score"] - runner_up["maxsim_score"],
            "tie_break": "score desc, C3 rank asc, region_idx asc",
            "tie_break_status": "EXACT_TOP_SCORE_TIE_RESOLVED" if exact_top_tie else "NO_EXACT_TOP_SCORE_TIE",
            "gold_answers_loaded": False,
            "evidence_labels_loaded": False,
        })
        if number % 5 == 0 or number == len(c3_rows):
            print({"scored_samples": number, "total": len(c3_rows)}, flush=True)
    return score_rows, selections


def run() -> str:
    policy = _require_policy_lock()
    OUTPUTS.mkdir(parents=True, exist_ok=True)
    provenance = verify_provenance()
    population, c3_rows = prepare_population_and_c3()
    if provenance["status"] != "PASS":
        raise RuntimeError("R5_0P_FAIL_PROVENANCE")
    if population["status"] != "PASS":
        label = "R5_0P_FAIL_POPULATION_SAFETY" if population["final150_sample_overlap"] or population["final150_document_overlap"] else "R5_0P_FAIL_C3_INPUT_IDENTITY"
        raise RuntimeError(label + ": " + "; ".join(population["errors"]))
    write_json(PROVENANCE_OUT, provenance)
    write_json(POPULATION_OUT, population)
    write_jsonl(C3_OUT, c3_rows)
    region_rows = render_regions(c3_rows)
    write_jsonl(REGION_OUT, region_rows)
    inventory, retriever, torch = prepare_embeddings(region_rows)
    write_json(EMBEDDING_OUT, inventory)
    scores, selections = score_and_select(c3_rows, region_rows, inventory, retriever, torch)
    if len(scores) != 540 or len(selections) != 20 or len({row["sample_id"] for row in selections}) != 20:
        raise RuntimeError("R5_0P_FAIL_SELECTION_INTEGRITY: incomplete score/selection population")
    write_jsonl(SCORES_OUT, scores)
    write_jsonl(SELECTED_OUT, selections)
    locked = [PROVENANCE_OUT, POPULATION_OUT, C3_OUT, POLICY, REGION_OUT, EMBEDDING_OUT, SCORES_OUT, SELECTED_OUT]
    raw_lock = {
        "schema_version": 1,
        "created_utc": now(),
        "status": "R5_0P_SELECTION_RAW_LOCKED",
        "technical_only": True,
        "policy_lock_commit": git("log", "-n", "1", "--format=%H", "--", POLICY.relative_to(WORKSPACE).as_posix(), cwd=WORKSPACE),
        "policy_sha256": sha256_file(POLICY),
        "implementation_source_sha256": policy["implementation_source_sha256"],
        "cohort_n": 20,
        "unique_source_pages": len(region_rows),
        "logical_regions": sum(row["candidate_count"] for row in region_rows),
        "candidate_score_rows": len(scores),
        "selection_rows": len(selections),
        "selected_count_per_sample": 1,
        "selected_crop_sha256": [row["selected_crop_sha256"] for row in selections],
        "artifact_sha256": {path.relative_to(PROJECT).as_posix(): sha256_file(path) for path in locked},
        "gold_answers_loaded": False,
        "evidence_labels_loaded": False,
        "Qwen_model_loaded": False,
        "Qwen_calls": 0,
        "answer_generation": 0,
        "final150_generation": 0,
        "evaluator_calls": 0,
        "ACC_F1_calculated": False,
    }
    write_json(RAW_LOCK, raw_lock)
    write_json(OUTPUTS / "r5_0p_deviations.json", {"schema_version": 1, "created_utc": now(), "deviations": []})
    return "R5_0P_SELECTION_RAW_LOCKED"
