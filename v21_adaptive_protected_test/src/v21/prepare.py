from __future__ import annotations

import platform
import statistics
import time
import tracemalloc
from datetime import datetime, timezone

import sklearn
from sklearn.model_selection import GroupKFold

from .config import (BGE_RANKINGS, COLPALI_RANKINGS, CONFIG_PATH, OUTPUTS, POPULATION, REGISTRY,
                     TEXT_DIAGNOSTIC, V20_RANKINGS, config)
from .io_utils import read_json, read_jsonl, sha256, write_json, write_jsonl
from .policy import extract_features, feature_availability, validate_ranking


def verify_frozen(cfg: dict) -> dict:
    frozen = cfg["frozen_inputs"]
    actual = {
        "validation_population_sha256": sha256(POPULATION),
        "correction_registry_sha256": sha256(REGISTRY),
        "bge_full_ranking_sha256": sha256(BGE_RANKINGS),
        "colpali_full_ranking_sha256": sha256(COLPALI_RANKINGS),
        "text_availability_diagnostic_sha256": sha256(TEXT_DIAGNOSTIC),
        "v20_protected_ranking_sha256": sha256(V20_RANKINGS),
    }
    for key, value in actual.items():
        if value != frozen[key]:
            raise ValueError(f"Frozen hash mismatch for {key}: {value}")
    return actual


def load_aligned_non_gold() -> tuple[list[dict], list[dict], list[dict], set[str]]:
    population = read_json(POPULATION)
    colpali, bge = read_jsonl(COLPALI_RANKINGS), read_jsonl(BGE_RANKINGS)
    expected = [row["sample_id"] for row in population]
    if len(expected) != 150 or len(set(expected)) != 150:
        raise ValueError("Expected exactly 150 unique population samples")
    if [row["sample_id"] for row in colpali] != expected or [row["sample_id"] for row in bge] != expected:
        raise ValueError("Frozen sample order mismatch")
    for p, c, b in zip(population, colpali, bge):
        if (p["sample_id"], p["doc_id"], p["pdf_page_count"]) != (c["sample_id"], c["doc_id"], c["page_count"]):
            raise ValueError("Population/ColPali identity mismatch")
        if (c["sample_id"], c["doc_id"], c["page_count"]) != (b["sample_id"], b["doc_id"], b["page_count"]):
            raise ValueError("Ranking identity mismatch")
        validate_ranking(c); validate_ranking(b)
    no_text = set(read_json(TEXT_DIAGNOSTIC)["groups"]["no_extractable_text"]["doc_ids"])
    return population, colpali, bge, no_text


def create_folds(population: list[dict], n_splits: int) -> dict:
    ids = [row["sample_id"] for row in population]
    groups = [row["doc_id"] for row in population]
    splitter = GroupKFold(n_splits=n_splits)
    folds = []
    seen = []
    for fold, (train_idx, test_idx) in enumerate(splitter.split(ids, groups=groups)):
        train_docs = sorted({groups[i] for i in train_idx})
        test_docs = sorted({groups[i] for i in test_idx})
        if set(train_docs) & set(test_docs):
            raise AssertionError("Document leakage")
        test_ids = [ids[i] for i in test_idx]; seen.extend(test_ids)
        folds.append({"fold": fold, "train_document_ids": train_docs, "test_document_ids": test_docs,
                      "train_sample_ids": [ids[i] for i in train_idx], "test_sample_ids": test_ids,
                      "train_samples": len(train_idx), "test_samples": len(test_idx)})
    if sorted(seen) != sorted(ids) or len(seen) != len(set(seen)):
        raise AssertionError("Fold test coverage invalid")
    return {"method": "sklearn.model_selection.GroupKFold", "n_splits": n_splits,
            "group_key": "doc_id", "shuffle": False, "sklearn_version": sklearn.__version__, "folds": folds}


def run_prepare() -> dict:
    cfg = config(); hashes = verify_frozen(cfg)
    population, colpali, bge, no_text = load_aligned_non_gold()
    availability = feature_availability(colpali, bge)
    if not availability["score_features_available"]:
        raise RuntimeError("Preregistered full 12-feature implementation requires the audited persisted scores")
    availability.update({"audit_timestamp_utc": datetime.now(timezone.utc).isoformat(),
                         "active_features": cfg["features"], "frozen_input_hashes": hashes,
                         "python": platform.python_version(), "sklearn": sklearn.__version__})
    tracemalloc.start(); started = time.perf_counter(); timings = []; feature_rows = []
    for p, c, b in zip(population, colpali, bge):
        tick = time.perf_counter()
        values = extract_features(c, b, p["doc_id"] not in no_text, cfg["epsilon"], True)
        timings.append((time.perf_counter() - tick) * 1000)
        feature_rows.append({"sample_id": p["sample_id"], "doc_id": p["doc_id"], "features": values})
    total_ms = (time.perf_counter() - started) * 1000
    _, peak = tracemalloc.get_traced_memory(); tracemalloc.stop()
    availability["preparation_telemetry"] = {"feature_total_ms": total_ms,
        "feature_average_ms_per_query": statistics.fmean(timings), "feature_max_ms": max(timings),
        "python_tracemalloc_peak_mb": peak / 1024**2, "gpu_used": False, "model_loading": False,
        "retriever_rerun": False, "api_used": False, "gold_evidence_accessed": False}
    folds = create_folds(population, cfg["cv"]["n_splits"])
    folds["population_sha256"] = hashes["validation_population_sha256"]
    write_json(OUTPUTS / "v21_feature_availability.json", availability)
    write_jsonl(OUTPUTS / "v21_features.jsonl", feature_rows)
    write_json(OUTPUTS / "v21_group_folds.json", folds)
    return {"score_features_available": True, "features": len(cfg["features"]),
            "folds": len(folds["folds"]), "fold_sha256": sha256(OUTPUTS / "v21_group_folds.json")}
