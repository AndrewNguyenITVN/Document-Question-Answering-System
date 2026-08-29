from __future__ import annotations

import math
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image

from .config import (
    CANDIDATES, COLPALI_ADAPTER_REVISION, COLPALI_BACKBONE_REVISION, PDF_ROOT,
    PREREG, R2_MANIFEST, ROI_EMBEDDINGS, ROI_IMAGES, SELECTED, WORKSPACE,
)
from .io_utils import canonical_sha, read_json, read_jsonl, sha256_file, write_jsonl
from .provenance import verify_r2


def _bounds(width: int, height: int) -> list[list[int]]:
    window_w, window_h = math.floor(width * 0.5), math.floor(height * 0.5)
    bounds = []
    for y_anchor in (0.0, 0.5, 1.0):
        for x_anchor in (0.0, 0.5, 1.0):
            left = math.floor(x_anchor * (width - window_w))
            top = math.floor(y_anchor * (height - window_h))
            bounds.append([left, top, min(width, left + window_w), min(height, top + window_h)])
    return bounds


def render_candidates() -> dict:
    verify_r2()
    cfg = read_json(PREREG)
    if cfg["arm_a"]["source_dpi"] != 288:
        raise RuntimeError("ROI DPI drift")
    import fitz
    manifest = read_jsonl(R2_MANIFEST)
    unique_pages = sorted({(row["doc_id"], page_idx) for row in manifest for page_idx in row["gold_page_idx"]})
    page_candidates: dict[tuple[str, int], list[dict]] = {}
    render_started = time.perf_counter()
    for page_number, (doc_id, page_idx) in enumerate(unique_pages, start=1):
        pdf_path = PDF_ROOT / doc_id
        if not pdf_path.is_file():
            raise RuntimeError(f"Missing frozen PDF: {pdf_path}")
        pdf_sha = sha256_file(pdf_path)
        target_dir = ROI_IMAGES / canonical_sha({"doc_id": doc_id})[:16] / f"page_{page_idx:04d}"
        target_dir.mkdir(parents=True, exist_ok=True)
        with fitz.open(pdf_path) as document:
            if not 0 <= page_idx < document.page_count:
                raise RuntimeError(f"Invalid audited page_idx {page_idx}: {doc_id}")
            pixmap = document.load_page(page_idx).get_pixmap(matrix=fitz.Matrix(4, 4), alpha=False)
            full = Image.frombytes("RGB", (pixmap.width, pixmap.height), pixmap.samples)
        candidates = []
        for region_idx, coords in enumerate(_bounds(full.width, full.height)):
            crop_path = target_dir / f"region_{region_idx:02d}.png"
            if not crop_path.is_file():
                crop = full.crop(tuple(coords))
                crop.save(crop_path, format="PNG", compress_level=6)
                crop.close()
            candidate = {
                "doc_id": doc_id, "pdf_path": str(pdf_path.resolve()), "pdf_sha256": pdf_sha,
                "page_idx": page_idx, "dpi": 288, "render_size": [full.width, full.height],
                "region_idx": region_idx, "crop_coordinates_px": coords,
                "crop_path": str(crop_path.resolve()), "crop_sha256": sha256_file(crop_path),
            }
            candidate["candidate_identity_sha256"] = canonical_sha({k: candidate[k] for k in ("pdf_sha256", "page_idx", "dpi", "render_size", "region_idx", "crop_coordinates_px", "crop_sha256")})
            candidates.append(candidate)
        full.close()
        page_candidates[(doc_id, page_idx)] = candidates
        if page_number % 20 == 0 or page_number == len(unique_pages):
            print({"rendered_unique_pages": page_number, "total": len(unique_pages)}, flush=True)
    rows = []
    for source in manifest:
        candidates = [candidate for page_idx in source["gold_page_idx"] for candidate in page_candidates[(source["doc_id"], page_idx)]]
        rows.append({
            "sample_id": source["sample_id"], "doc_id": source["doc_id"], "question": source["question"],
            "question_hash": source["question_hash"], "gold_page_idx": source["gold_page_idx"],
            "candidate_count": len(candidates), "candidates": candidates,
            "generator_sha256": canonical_sha(cfg["arm_a"]["tile_generator"]),
        })
    write_jsonl(CANDIDATES, rows)
    return {"status": "PASS", "rows": len(rows), "unique_pages": len(unique_pages), "unique_tiles": len(unique_pages) * 9, "render_elapsed_ms": round((time.perf_counter() - render_started) * 1000, 2), "manifest_sha256": sha256_file(CANDIDATES)}


def _local_snapshot(repository: str, revision: str) -> Path:
    path = Path.home() / ".cache" / "huggingface" / "hub" / ("models--" + repository.replace("/", "--")) / "snapshots" / revision
    if not path.is_dir():
        raise RuntimeError(f"Pinned local model snapshot missing: {path}")
    return path


def score_and_select() -> dict:
    verify_r2()
    if SELECTED.exists():
        raise RuntimeError("Selected-region artifact already exists")
    cfg = read_json(PREREG)
    rows = read_jsonl(CANDIDATES)
    if len(rows) != 150:
        raise RuntimeError("Candidate manifest incomplete")
    upstream = WORKSPACE / "b1_m3docrag_test" / "upstream" / "src"
    if str(upstream) not in sys.path:
        sys.path.insert(0, str(upstream))
    import torch
    from m3docrag.retrieval.colpali import ColPaliRetrievalModel
    backbone = _local_snapshot("vidore/colpaligemma-3b-pt-448-base", COLPALI_BACKBONE_REVISION)
    adapter = _local_snapshot("vidore/colpali-v1.2", COLPALI_ADAPTER_REVISION)
    torch.cuda.empty_cache()
    torch.cuda.reset_peak_memory_stats()
    retriever = ColPaliRetrievalModel(backbone_name_or_path=str(backbone), adapter_name_or_path=str(adapter), dtype=torch.bfloat16)
    retriever.model.eval().to("cuda")
    unique = {}
    for row in rows:
        for candidate in row["candidates"]:
            unique[candidate["crop_sha256"]] = candidate
    ROI_EMBEDDINGS.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    for index, (crop_sha, candidate) in enumerate(sorted(unique.items()), start=1):
        embed_path = ROI_EMBEDDINGS / f"{crop_sha}.pt"
        if not embed_path.is_file():
            with Image.open(candidate["crop_path"]) as image:
                embeddings = retriever.encode_images([image.convert("RGB")], batch_size=1, to_cpu=True, use_tqdm=False)
            torch.save(embeddings[0].detach().cpu(), embed_path)
        if index % 100 == 0 or index == len(unique):
            print({"embedded_unique_tiles": index, "total": len(unique)}, flush=True)
    output = []
    for index, row in enumerate(rows, start=1):
        query_started = time.perf_counter()
        query = retriever.encode_queries([row["question"]], batch_size=1, to_cpu=True)
        docs = [torch.load(ROI_EMBEDDINGS / f"{candidate['crop_sha256']}.pt", map_location="cpu", weights_only=True) for candidate in row["candidates"]]
        scores = retriever.processor.score_multi_vector(query, docs)[0].detach().float().cpu().tolist()
        ranked = [{**candidate, "maxsim_score": float(score)} for candidate, score in zip(row["candidates"], scores)]
        ranked.sort(key=lambda item: (-item["maxsim_score"], item["page_idx"], item["region_idx"]))
        selected = []
        if len(row["gold_page_idx"]) == 1:
            selected = ranked[:2]
        else:
            seen_pages = set()
            for candidate in ranked:
                if candidate["page_idx"] not in seen_pages:
                    selected.append(candidate)
                    seen_pages.add(candidate["page_idx"])
                if len(selected) == 2:
                    break
        output.append({
            "sample_id": row["sample_id"], "doc_id": row["doc_id"], "question_hash": row["question_hash"],
            "gold_page_idx": row["gold_page_idx"], "candidate_count": len(ranked), "selected_count": len(selected),
            "selected_regions": selected, "region_scoring_ms": round((time.perf_counter() - query_started) * 1000, 2),
            "selection_policy_sha256": canonical_sha(cfg["arm_a"]["selection"]),
        })
        if index % 10 == 0 or index == len(rows):
            print({"scored_queries": index, "total": len(rows)}, flush=True)
    write_jsonl(SELECTED, output)
    return {"status": "PASS", "rows": len(output), "unique_tiles": len(unique), "elapsed_ms": round((time.perf_counter() - started) * 1000, 2), "peak_cuda_allocated_mb": round(torch.cuda.max_memory_allocated() / 1024**2, 2), "peak_cuda_reserved_mb": round(torch.cuda.max_memory_reserved() / 1024**2, 2), "selected_sha256": sha256_file(SELECTED), "completed_utc": datetime.now(timezone.utc).isoformat()}

