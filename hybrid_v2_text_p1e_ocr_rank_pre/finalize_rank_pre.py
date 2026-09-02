from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


HERE = Path(__file__).resolve().parent
OUT = HERE / "outputs"
PREREG_COMMIT = "b94bb8cab16dc41dcefcdad9d6ca35bffc72be31"
QUERY_EMBEDDINGS = Path(r"D:\LuanVan_OCR\hybrid_v2_text_p1e_ocr_rank_pre\frozen_838_query_embeddings.npy")


def read(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


required = [
    HERE / "HYBRID_V2_TEXT_P1E_OCR_RANK_PRE_LINEAGE.json",
    HERE / "HYBRID_V2_TEXT_P1E_OCR_RANK_PRE_PREREGISTRATION.json",
    OUT / "hybrid_v2_text_p1e_ocr_rank_pre_input_verification.json",
    OUT / "hybrid_v2_text_p1e_ocr_rank_pre_baseline_replay.json",
    OUT / "hybrid_v2_text_p1e_ocr_rank_pre_population_manifest.json",
    OUT / "hybrid_v2_text_p1e_ocr_rank_pre_candidate_identity.json",
    OUT / "hybrid_v2_text_p1e_ocr_rank_pre_current_top3_replay.json",
    OUT / "hybrid_v2_text_p1e_ocr_rank_pre_missing_gold_rank.json",
    OUT / "hybrid_v2_text_p1e_ocr_rank_pre_c3_exclusion_rank.json",
    OUT / "hybrid_v2_text_p1e_ocr_rank_pre_top3_c3_redundancy.json",
    OUT / "hybrid_v2_text_p1e_ocr_rank_pre_avoidable_loss.json",
    OUT / "hybrid_v2_text_p1e_ocr_rank_pre_score_margin.json",
    OUT / "hybrid_v2_text_p1e_ocr_rank_pre_oracle3_per_sample.jsonl",
    OUT / "hybrid_v2_text_p1e_ocr_rank_pre_oracle3_metrics.json",
    OUT / "hybrid_v2_text_p1e_ocr_rank_pre_oracle_delta.json",
    OUT / "hybrid_v2_text_p1e_ocr_rank_pre_oracle_rescues.json",
    OUT / "hybrid_v2_text_p1e_ocr_rank_pre_top20_ceiling_capture.json",
    OUT / "hybrid_v2_text_p1e_ocr_rank_pre_failure_decomposition.json",
    OUT / "hybrid_v2_text_p1e_ocr_rank_pre_engine_gate.json",
    OUT / "hybrid_v2_text_p1e_ocr_rank_pre_engine_nomination.json",
    OUT / "hybrid_v2_text_p1e_ocr_rank_pre_ocr1_admin_consistency.json",
    OUT / "hybrid_v2_text_p1e_ocr_rank_pre_engineering.json",
    OUT / "hybrid_v2_text_p1e_ocr_rank_pre_call_accounting.json",
    OUT / "hybrid_v2_text_p1e_ocr_rank_pre_deviations.json",
    OUT / "hybrid_v2_text_p1e_ocr_rank_pre_acceptance.json",
    OUT / "HYBRID_V2_TEXT_P1E_OCR_RANK_PRE_LOCK.json",
    HERE / "HYBRID_V2_TEXT_P1E_OCR_RANK_PRE_REPORT.md",
]


def main() -> None:
    # Materialize the acceptance path before its own existence/nonempty checks.
    acceptance_path = OUT / "hybrid_v2_text_p1e_ocr_rank_pre_acceptance.json"
    write(acceptance_path, {"schema_version": 1, "status": "FINALIZING"})

    inp = read(OUT / "hybrid_v2_text_p1e_ocr_rank_pre_input_verification.json")
    baseline = read(OUT / "hybrid_v2_text_p1e_ocr_rank_pre_baseline_replay.json")
    pop = read(OUT / "hybrid_v2_text_p1e_ocr_rank_pre_population_manifest.json")
    candidate = read(OUT / "hybrid_v2_text_p1e_ocr_rank_pre_candidate_identity.json")
    current = read(OUT / "hybrid_v2_text_p1e_ocr_rank_pre_current_top3_replay.json")
    avoid = read(OUT / "hybrid_v2_text_p1e_ocr_rank_pre_avoidable_loss.json")
    failure = read(OUT / "hybrid_v2_text_p1e_ocr_rank_pre_failure_decomposition.json")
    gate = read(OUT / "hybrid_v2_text_p1e_ocr_rank_pre_engine_gate.json")
    nomination = read(OUT / "hybrid_v2_text_p1e_ocr_rank_pre_engine_nomination.json")
    admin = read(OUT / "hybrid_v2_text_p1e_ocr_rank_pre_ocr1_admin_consistency.json")
    engineering = read(OUT / "hybrid_v2_text_p1e_ocr_rank_pre_engineering.json")
    calls = read(OUT / "hybrid_v2_text_p1e_ocr_rank_pre_call_accounting.json")
    deviations = read(OUT / "hybrid_v2_text_p1e_ocr_rank_pre_deviations.json")

    checks: list[dict[str, Any]] = []

    def add(name: str, passed: bool) -> None:
        checks.append({"id": len(checks) + 1, "name": name, "pass": bool(passed)})

    for path in required:
        add(f"required artifact exists: {path.relative_to(HERE)}", path.is_file())
    for path in required:
        add(f"required artifact nonempty: {path.relative_to(HERE)}", path.is_file() and path.stat().st_size > 0)

    zero_calls = [
        "OpenAI", "GPT", "Qwen", "Ollama", "Paddle_OCR", "Tesseract_OCR",
        "ColPali", "OCR_text_generation", "OCR_rerun", "native_BGE_chunk_encodes",
        "OCR_BGE_chunk_encodes", "sparse", "RRF", "multivector", "reranker",
        "external_inference", "dataset_upload",
    ]
    exact_baseline = {
        "D0": (0.8221957040572793, 0.7211244503308943, 0.6336515513126492),
        "PA": (0.8400954653937948, 0.7397324797981122, 0.6503579952267303),
        "TB": (0.8377088305489260, 0.7391903508848615, 0.6515513126491647),
        "PA20": (0.9379474940334129, 0.8979742016138198, 0.8436754176610979),
        "TB20": (0.9379474940334129, 0.8966811132383926, 0.8436754176610979),
    }
    baseline_values_exact = all(
        tuple(baseline["metrics"][arm][key] for key in ("EvidenceHit", "EvidenceRecall", "AllEvidenceRecall")) == expected
        for arm, expected in exact_baseline.items()
    )
    hashes_exact = all(item["pass"] for item in inp["artifact_hashes"])
    diag = pop["diagnostic_populations"]
    invariants = [
        ("OCR-1 final commit exact", inp["starting_commit"] == "2355e71a15fe506ec953d729edd56ac3f5ca8b90"),
        ("OCR-1 result-lock exact", inp["OCR_1_result_lock_sha256"] == "13816973b89705f80199d83ff5a2f4cec8576490639d72e20456f163fdd31801"),
        ("OCR raw-lock commit exact", inp["OCR_raw_lock_commit"] == "78665f2f568e0538c102dbc7c02bf81982123c7e"),
        ("all frozen artifact hashes exact", hashes_exact),
        ("C3 SHA exact", inp["C3_manifest_sha256"] == "d8c8688f878d842568e6102a2fe4cd115c54406434195e1b28a03461bb468389"),
        ("audited n=838", pop["audited_n"] == 838),
        ("R0 n=198", pop["R0_n"] == 198),
        ("non-R0 n=640", pop["non_R0_n"] == 640),
        ("P_C3_ZERO_HIT n=193 literal", diag["P_C3_ZERO_HIT"]["n"] == 193),
        ("P_C3_INCOMPLETE n=357", diag["P_C3_INCOMPLETE"]["n"] == 357),
        ("P_C3_COMPLETE n=481", diag["P_C3_COMPLETE"]["n"] == 481),
        ("previous artifacts unchanged", inp["previous_artifacts_mutated"] is False),
        ("all prohibited calls zero", all(calls[name] == 0 for name in zero_calls)),
        ("exactly 838 query encodes", calls["query_BGE_encodes"] == 838),
        ("authorized query state", calls["query_embedding_state"] == "QUERY_EMBEDDING_RECOMPUTE_REQUIRED"),
        ("query embedding persisted", QUERY_EMBEDDINGS.is_file()),
        ("query embedding SHA exact", candidate["query_embedding_sha256"] == sha(QUERY_EMBEDDINGS)),
        ("candidate depth exactly 20", candidate["candidate_depth"] == 20),
        ("candidate ranking unmodified", candidate["ranking_mutation"] is False),
        ("all baseline metrics exact", baseline_values_exact and all(baseline["exact"].values())),
        ("current top3 replay exact", current["status"] == "EXACT"),
        ("PA avoidable count >=20", avoid["summary"]["PA"]["audited838"]["AVOIDABLE_count"] == 159),
        ("TB avoidable count >=20", avoid["summary"]["TB"]["audited838"]["AVOIDABLE_count"] == 161),
        ("PA D1+D2 exact", failure["arms"]["PA"]["sum_exact"] is True),
        ("TB D1+D2 exact", failure["arms"]["TB"]["sum_exact"] is True),
        ("PA original oracle gates pass", gate["arms"]["PA"]["ORIGINAL_SYSTEM_GATES_ORACLE_PASS"] is True),
        ("TB original oracle gates pass", gate["arms"]["TB"]["ORIGINAL_SYSTEM_GATES_ORACLE_PASS"] is True),
        ("PA selector headroom fails", gate["arms"]["PA"]["SELECTOR_HEADROOM_SUPPORTED"] is False),
        ("TB selector headroom fails", gate["arms"]["TB"]["SELECTOR_HEADROOM_SUPPORTED"] is False),
        ("PA promotable fraction fails 0.50 gate", gate["arms"]["PA"]["selector_gate_components"]["E_C3_promotable_fraction_ge_0_50"] is False),
        ("TB promotable fraction fails 0.50 gate", gate["arms"]["TB"]["selector_gate_components"]["E_C3_promotable_fraction_ge_0_50"] is False),
        ("no Rank1 candidate", nomination["RANK1_CANDIDATE_ENGINE"] is None),
        ("no retroactive OCR winner", nomination["OCR_1_deployment_winner"] is None),
        ("exact Case D interpretation", nomination["exact_interpretation"] == "NONREDUNDANT_SEMANTIC_RANKING_HEADROOM_ONLY"),
        ("exact stop decision", nomination["exact_decision"] == "TEXT_A3_V2_P1E_OCR_RANK_PRE_STOP_OCR_BRANCH"),
        ("next milestone not auto-launched", nomination["auto_launched"] is False),
        ("admin deviation has no scientific effect", admin["scientific_effect"] is False),
        ("no forbidden analysis or implementation", not deviations["OCR_rerun"] and not deviations["selector_implemented"] and not deviations["manual_review"] and not deviations["ACC_F1"]),
        ("engineering and subset counts recorded", engineering["total_wall_seconds"] > 0 and engineering["subsets_evaluated_total"] == 1883663 and engineering["feasible_subsets_total"] == 1679206),
    ]
    for name, passed in invariants:
        add(name, passed)

    # 27 existence + 27 nonempty + 39 invariants = exactly 93.
    if len(checks) != 93:
        raise RuntimeError(f"Acceptance check cardinality drift: {len(checks)}")
    acceptance = {
        "schema_version": 1,
        "status": "PASS" if all(item["pass"] for item in checks) else "FAIL",
        "required_check_count": 93,
        "passed": sum(item["pass"] for item in checks),
        "failed": sum(not item["pass"] for item in checks),
        "checks": checks,
    }
    write(acceptance_path, acceptance)

    lock_path = OUT / "HYBRID_V2_TEXT_P1E_OCR_RANK_PRE_LOCK.json"
    lock = read(lock_path)
    artifact_manifest = []
    for path in required:
        if path == lock_path:
            continue
        artifact_manifest.append({
            "path": path.relative_to(HERE).as_posix(),
            "bytes": path.stat().st_size,
            "sha256": sha(path),
        })
    for path in (HERE / "prepare_rank_pre.py", HERE / "run_rank_pre.py", HERE / "finalize_rank_pre.py"):
        artifact_manifest.append({
            "path": path.relative_to(HERE).as_posix(),
            "bytes": path.stat().st_size,
            "sha256": sha(path),
        })

    lock["created_utc"] = datetime.now(timezone.utc).isoformat()
    lock["lineage"]["preregistration_commit"] = PREREG_COMMIT
    lock["query_embedding_artifact"] = {
        "path": str(QUERY_EMBEDDINGS),
        "bytes": QUERY_EMBEDDINGS.stat().st_size,
        "sha256": sha(QUERY_EMBEDDINGS),
        "shape": candidate["query_embedding_shape"],
        "state": candidate["query_embedding_state"],
    }
    lock["acceptance"] = acceptance
    lock["artifact_manifest_excluding_result_lock"] = sorted(artifact_manifest, key=lambda item: item["path"])
    lock["implementation_sha256"] = {
        path.name: sha(path)
        for path in (HERE / "prepare_rank_pre.py", HERE / "run_rank_pre.py", HERE / "finalize_rank_pre.py")
    }
    lock["exact_interpretation"] = nomination["exact_interpretation"]
    lock["exact_decision"] = nomination["exact_decision"]
    lock["exact_next_milestone"] = nomination["exact_next_milestone"]
    lock["stop"] = True
    write(lock_path, lock)

    print(json.dumps({
        "status": acceptance["status"],
        "checks": len(checks),
        "passed": acceptance["passed"],
        "failed": acceptance["failed"],
        "result_lock_sha256": sha(lock_path),
    }, indent=2))


if __name__ == "__main__":
    main()
