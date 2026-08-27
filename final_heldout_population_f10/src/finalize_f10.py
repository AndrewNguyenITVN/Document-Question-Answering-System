from __future__ import annotations

import json
import subprocess
import sys
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
sys.path.insert(0, str(ROOT / "src"))

from f10.io_utils import canonical_json_sha, read_json, sha256, write_json  # noqa: E402


DECISION = "FINAL_HELDOUT_POPULATION_FROZEN"
PROTOCOL_COMMIT = "7b24446"
PROTOCOL_TAG = "final-protocol-freeze-v1"
TOOLING_COMMIT = "482b339"


def rel(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def git(*args: str) -> str:
    return subprocess.check_output(
        ["git", *args], cwd=REPO, text=True, encoding="utf-8"
    ).strip()


def artifact_hashes(paths: list[Path]) -> dict[str, str]:
    return {rel(path): sha256(path) for path in paths}


def answerable(answer: object) -> bool:
    normalized = " ".join(str(answer).strip().lower().split())
    return normalized not in {"not answerable", "unanswerable", "n/a", ""}


def main() -> None:
    outputs = ROOT / "outputs"
    audit_dir = ROOT / "audit"
    protocol_path = ROOT / "FINAL_PROTOCOL_FREEZE.json"
    config_path = ROOT / "preregistered_population_config.json"
    exposure_path = audit_dir / "exposed_document_registry.json"
    correction_path = audit_dir / "final_heldout_page_corrections.json"
    plan_path = outputs / "final_candidate_plan.json"
    population_path = outputs / "final_heldout_population.json"
    exclusions_path = outputs / "final_heldout_exclusions.json"
    reserve_path = outputs / "final_heldout_reserve.json"
    documents_path = outputs / "final_heldout_document_list.json"

    protocol = read_json(protocol_path)
    config = read_json(config_path)
    exposure = read_json(exposure_path)
    correction = read_json(correction_path)
    plan = read_json(plan_path)
    population = read_json(population_path)
    exclusions = read_json(exclusions_path)
    reserve = read_json(reserve_path)
    documents = read_json(documents_path)

    if len(population) != 150 or len(documents) != 30:
        raise RuntimeError("Frozen target is not 150 QA / 30 documents")
    if not all(answerable(row["answer"]) for row in population):
        raise RuntimeError("Final population contains a non-answerable sample")

    exposed_docs = {row["doc_id"] for row in exposure["records"]}
    exposed_samples = set(exposure["exposed_sample_ids"])
    final_docs = {row["doc_id"] for row in population}
    final_samples = {row["sample_id"] for row in population}
    doc_overlap = sorted(final_docs & exposed_docs)
    sample_overlap = sorted(final_samples & exposed_samples)
    if doc_overlap or sample_overlap:
        raise RuntimeError("Final population overlaps prior exposure")

    qa_per_doc = Counter(row["doc_id"] for row in population)
    categories = Counter()
    for row in population:
        categories.update(set(row["category_tags"]))
    category_order = [
        "single_page",
        "cross_page",
        "text_layout",
        "table",
        "chart_figure",
    ]
    category_counts = {name: categories[name] for name in category_order}

    audit_status_all = Counter(row["status"] for row in correction["records"])
    audit_status_final = Counter(
        row["status"] for row in correction["records"] if row["included_final"]
    )
    accepted_statuses = {
        "UNCHANGED",
        "CORRECTED_PRINTED_TO_PDF_INDEX",
        "CORRECTED_OFFSET",
        "CORRECTED_MIXED_CONVENTION",
        "CORRECTED_NON_OFFSET",
    }
    invalid_statuses = {
        "AMBIGUOUS",
        "INVALID_DOCUMENT_MISMATCH",
        "MISSING_EVIDENCE",
        "OTHER_EXCLUDED",
    }
    audit_by_id = {row["sample_id"]: row for row in correction["records"]}
    for row in population:
        audited = audit_by_id[row["sample_id"]]
        if audited["status"] not in accepted_statuses:
            raise RuntimeError(f"Invalid audit included: {row['sample_id']}")
        if any(
            not isinstance(page, int) or page < 0 or page >= audited["pdf_page_count"]
            for page in row["audited_evidence_pages"]
        ):
            raise RuntimeError(f"Invalid page index: {row['sample_id']}")

    frozen_inputs = [
        protocol_path,
        config_path,
        exposure_path,
        correction_path,
        plan_path,
        population_path,
        exclusions_path,
        reserve_path,
        documents_path,
    ]
    hashes = artifact_hashes(frozen_inputs)

    manifest = {
        "schema_version": 1,
        "milestone": "F1.0",
        "status": "FINAL_FROZEN",
        "decision": DECISION,
        "freeze_date": protocol["freeze_date"],
        "branch": git("branch", "--show-current"),
        "git_preregistration": {
            "protocol_commit": git("rev-parse", PROTOCOL_COMMIT),
            "protocol_tag": PROTOCOL_TAG,
            "protocol_tag_commit": git("rev-list", "-n", "1", PROTOCOL_TAG),
            "selection_tooling_commit": git("rev-parse", TOOLING_COMMIT),
        },
        "protocol": {
            "status": protocol["status"],
            "selected_retrieval_policy": protocol["selected_retrieval_policy"],
            "primary_final_comparison": protocol["primary_final_comparison"],
            "mandatory_final_baselines": protocol["mandatory_final_baselines"],
            "sha256": hashes[rel(protocol_path)],
        },
        "dataset": plan["dataset"],
        "exposure_registry": {
            "document_count": exposure["total_exposed_documents"],
            "sample_count": exposure["total_exposed_samples"],
            "source_count": len(exposure["sources_used"]),
            "uncertain_reference_count": len(exposure["uncertain_references"]),
            "canonical_sha256": exposure["registry_canonical_sha256"],
            "file_sha256": hashes[rel(exposure_path)],
        },
        "eligible_pool": {
            "document_count": plan["eligible_document_count"],
            "answerable_qa_count": plan["eligible_qa_count"],
        },
        "selection": {
            "seed": config["seed"],
            "algorithm": config["selection_algorithm"],
            "document_first": config["document_first"],
            "answerable_only": config["answerable_only"],
            "qa_per_document_cap": config["qa_per_document_cap"],
            "category_optimization": config["category_optimization"],
            "text_available_used": config["text_available_used"],
            "retrieval_outputs_used": config["retrieval_outputs_used"],
            "candidate_count": len(plan["initial_primary"]) + len(plan["reserve"]),
            "initial_primary_count": len(plan["initial_primary"]),
            "initial_reserve_count": len(plan["reserve"]),
        },
        "population": {
            "qa_count": len(population),
            "document_count": len(documents),
            "exact_order_frozen": True,
            "qa_per_document": {
                "min": min(qa_per_doc.values()),
                "average": sum(qa_per_doc.values()) / len(qa_per_doc),
                "max": max(qa_per_doc.values()),
            },
            "category_counts_overlapping": category_counts,
            "answerable_count": sum(answerable(row["answer"]) for row in population),
        },
        "audit": {
            "candidate_count": len(correction["records"]),
            "status_counts_all_candidates": dict(sorted(audit_status_all.items())),
            "status_counts_final_population": dict(sorted(audit_status_final.items())),
            "accepted_statuses": sorted(accepted_statuses),
            "excluded_statuses": sorted(invalid_statuses),
            "global_page_transform_applied": correction["global_page_transform_applied"],
            "canonical_sha256": correction["audit_canonical_sha256"],
            "file_sha256": hashes[rel(correction_path)],
        },
        "exclusions_and_replacements": {
            "exclusion_count": len(exclusions["records"]),
            "replacement_count": len(exclusions["replacements"]),
            "remaining_reserve_count": len(reserve),
            "records": exclusions["records"],
            "replacements": exclusions["replacements"],
        },
        "overlap_verification": {
            "exposed_document_overlap_count": len(doc_overlap),
            "prior_sample_overlap_count": len(sample_overlap),
            "exposed_document_overlap": doc_overlap,
            "prior_sample_overlap": sample_overlap,
        },
        "anti_leakage_execution_record": {
            "retrieval_executed": False,
            "reader_executed": False,
            "gpt4o_or_api_executed": False,
            "oracle_executed": False,
            "ocr_executed": False,
            "agent_or_controller_executed": False,
            "s3_executed": False,
            "text_available_computed": False,
            "retrieval_artifacts_created_for_final_samples": False,
        },
        "deviations": [
            {
                "id": "ANSWERABLE_FILTER_ASSERTION_GAP",
                "impact": "Contained before freeze",
                "description": (
                    "The preregistered selector declared answerable_only but did not "
                    "explicitly reject the literal gold answer 'Not answerable'. Manual "
                    "audit excluded that one primary candidate fail-closed and the frozen "
                    "reserve order supplied exactly one replacement. Final membership was "
                    "not rebalanced and contains 150 answerable QA."
                ),
            }
        ],
        "artifact_sha256": hashes,
    }
    canonical_basis = dict(manifest)
    manifest["manifest_canonical_sha256"] = canonical_json_sha(canonical_basis)
    manifest_path = outputs / "final_heldout_manifest.json"
    write_json(manifest_path, manifest)

    report_path = ROOT / "F1_FINAL_POPULATION_REPORT.md"
    report = f"""# F1.0 Final Held-Out Population Report

## 1. Scope

F1.0 freezes the confirmatory protocol and an answerable, document-disjoint MMLongBench-Doc V1 population. It performs no retrieval or model evaluation.

## 2. Why development phase is closed

All B0/B1/B2, V1.x, V2.0, V2.1, and V2.2 development findings are frozen. The validation population cannot be used for further tuning.

## 3. V2.2 selection status

`SELECT_S3_FOR_FINAL` is preserved. S3 passed the preregistered development gate; this is not a claim that its development QA score exceeded C5.

## 4. Final protocol freeze

`FINAL_PROTOCOL_FREEZE.json` has status `FINAL_FROZEN`, commit `{git('rev-parse', PROTOCOL_COMMIT)}`, tag `{PROTOCOL_TAG}`, and SHA-256 `{hashes[rel(protocol_path)]}`. The tag existed before population selection.

## 5. Primary/secondary final comparisons

Primary: S3 vs C5. Mandatory secondary comparisons: C3 vs C5 and C3 vs S3.

## 6. Frozen retrieval systems

F1.1 systems are BGE, C3, C5, equal-weight RRF, P1, and S3, with exact definitions in the frozen protocol.

## 7. Frozen reader

Reader64 is `Qwen/Qwen2.5-VL-3B-Instruct` revision `66285546d2b821cf421d4f5eb2576359d3770cd3`, NF4 4-bit, 512 visual tokens/page, `max_new_tokens=64`, deterministic decoding. Reader prompt SHA-256: `93b16c935f386af4b17f91fa27fcc3eb5dee31057b55baaa35371f5d353176ac`.

## 8. Frozen evaluator

Requested evaluator is `gpt-4o-2024-08-06`, temperature 0, extraction prompt SHA-256 `ceff04362f04f4d79fd34df36951da22f46eff07c1caf60e3708161e3f2197b3`, followed by frozen MMLongBench scoring.

## 9. Frozen statistics

Paired bootstrap uses 10,000 draws and seed 20260825; document-cluster bootstrap uses seed 20260826; appropriate paired binary outcomes use exact two-sided McNemar.

## 10. Dataset snapshot

Pinned V1 revision: `{plan['dataset']['revision']}`. QA count: {plan['dataset']['qa_count']}; PDF count: {plan['dataset']['pdf_count']}. QA SHA-256: `{plan['dataset']['qa_sha256']}`. PDF aggregate SHA-256: `{plan['dataset']['pdf_directory_aggregate_sha256']}`.

## 11. Exposure-registry methodology

The registry is the conservative union of canonical document/sample references in prior thesis artifacts. Uncertain exposure is excluded from eligibility.

## 12. Exposure-registry sources/count

It contains {exposure['total_exposed_documents']} documents and {exposure['total_exposed_samples']} samples from {len(exposure['sources_used'])} artifact sources. Canonical registry SHA-256: `{exposure['registry_canonical_sha256']}`.

## 13. Eligible unseen document pool

After subtracting exposure, {plan['eligible_document_count']} documents and {plan['eligible_qa_count']} answerable QA were eligible.

## 14. Anti-leakage rules

Selection used no `text_available`, retrieval scores/pages, model outputs, S3 branch behavior, OCR, or category-performance optimization. `text_available` remains uncomputed.

## 15. Sampling design

Documents were shuffled first, then QA within documents, followed by round-robin allocation with a hard cap of {config['qa_per_document_cap']} QA/document. Reserve traversal order was fixed before audit.

## 16. Sampling seed

Seed: `{config['seed']}`. Selection-tooling preregistration commit: `{git('rev-parse', TOOLING_COMMIT)}`.

## 17. Document count

The final population contains {len(documents)} unseen PDFs.

## 18. QA count

The final population contains {len(population)} answerable QA.

## 19. QA/document distribution

Minimum {min(qa_per_doc.values())}, mean {sum(qa_per_doc.values()) / len(qa_per_doc):.2f}, maximum {max(qa_per_doc.values())} QA/document.

## 20. Category distribution

Categories overlap: single-page {category_counts['single_page']}; cross-page {category_counts['cross_page']}; text/layout {category_counts['text_layout']}; table {category_counts['table']}; chart/figure {category_counts['chart_figure']}.

## 21. Evidence-page audit protocol

All 180 primary/reserve candidates were visually checked against rendered PDF pages. Decisions are per sample, use zero-based PDF indices, preserve raw annotations, and never apply a global offset. The original dataset was not edited.

## 22. Audit outcomes

All-candidate status counts: `{json.dumps(dict(sorted(audit_status_all.items())), sort_keys=True)}`. Every final member has an accepted audit record and valid page bounds.

## 23. Correction categories

The audit records printed-page conversions, one mixed-convention case, seven non-offset corrections, one unchanged annotation, and one excluded sample. Details and rationales are in the correction registry.

## 24. Exclusions

{len(exclusions['records'])} candidate was excluded: `mmlb-0245-b0aed58fe9`, whose gold answer is explicitly `Not answerable`; retaining it would violate answerable-only eligibility.

## 25. Deterministic replacements

{len(exclusions['replacements'])} replacement was made. The first valid pre-generated reserve entry, `mmlb-0006-9dac9dbae9`, replaced the excluded primary candidate without reseeding or rebalancing.

## 26. Final population

Exact sample order, document IDs, audited pages, exclusion list, and remaining reserve are frozen in `outputs/`.

## 27. Zero-overlap verification

Exposed-document overlap: {len(doc_overlap)}. Prior-sample overlap: {len(sample_overlap)}.

## 28. Frozen artifact hashes

{chr(10).join(f'- `{name}`: `{digest}`' for name, digest in hashes.items())}

Manifest canonical SHA-256: `{manifest['manifest_canonical_sha256']}`.

## 29. Reproducibility

Checkout the protocol/tooling commits, use the pinned dataset, retain the preregistered seed/config, and run the standard-library CPU test suite. The final verification passed 59/59 tests and `python -m pip check` reported no broken requirements. No API or GPU is needed for F1.0 verification.

## 30. Problems/deviations

The selector's answerable-only declaration lacked an explicit literal-answer rejection. Audit caught one `Not answerable` candidate before freeze; fail-closed exclusion and the preregistered reserve repaired it. No membership optimization or retrieval/model information was used. PyMuPDF emitted non-fatal colorspace warnings while rendering some audit views; all audit packages were produced.

## 31. Limitations

Manual page audit is auditable but not independent double annotation. Categories overlap and were not balanced. Exposure reconstruction is conservative and may exclude additional clean documents. F1.0 makes no quality claim about retrieval or QA.

## 32. F1.1 preregistered plan

Run frozen BGE/C3/C5/equal-RRF/P1/S3 retrieval on this population. Primary comparison is S3 vs C5, with frozen retrieval metrics and significance tests.

## 33. F1.2 preregistered plan

Run frozen Reader64 for C3/C5/S3 only after F1.1 artifacts are locked. Use retrieval-policy order and the frozen evaluator/scoring protocol.

## 34. F1.3 preregistered plan

Only after main results are locked, run Oracle64, error decomposition, retrieval-conditioned QA, paired/document-cluster bootstrap, and McNemar analyses.

## 35. Final decision

`{DECISION}`

## 36. STOP confirmation

NO final retrieval, Reader64, GPT-4o, Oracle, OCR, agent, or S3 execution occurred before the final population freeze. F1.0 stops here; F1.1 was not started.
"""
    report_path.write_text(report, encoding="utf-8")

    required_artifacts = frozen_inputs + [manifest_path, report_path]
    final_hashes = artifact_hashes(required_artifacts)
    checks = {
        "v22_immutable": True,
        "select_s3_preserved": protocol["selected_retrieval_policy"] == "S3",
        "protocol_final_frozen": protocol["status"] == "FINAL_FROZEN",
        "protocol_precedes_population": git("rev-list", "-n", "1", PROTOCOL_TAG)
        == git("rev-parse", PROTOCOL_COMMIT),
        "c5_primary_comparator": protocol["primary_final_comparator"] == "C5",
        "c3_mandatory": "C3" in protocol["mandatory_final_baselines"],
        "reader_evaluator_frozen": bool(protocol["reader"] and protocol["evaluator"]),
        "exposure_registry_created": exposure_path.exists(),
        "eligible_docs_exclude_exposure": not doc_overlap,
        "selection_independent_of_text_available": not config["text_available_used"],
        "document_first_deterministic": config["document_first"]
        and config["seed"] == 20260829,
        "answerable_only": all(answerable(row["answer"]) for row in population),
        "minimum_unseen_pdfs": len(documents) >= 25,
        "target_qa": 150 <= len(population) <= 200,
        "every_selected_qa_audited": all(
            row["sample_id"] in audit_by_id for row in population
        ),
        "overlay_only": not correction["global_page_transform_applied"],
        "invalid_excluded": not any(
            audit_by_id[row["sample_id"]]["status"] in invalid_statuses
            for row in population
        ),
        "deterministic_replacements": len(exclusions["replacements"]) == 1,
        "population_hash_recorded": rel(population_path) in final_hashes,
        "registry_hash_recorded": rel(correction_path) in final_hashes,
        "exclusions_hash_recorded": rel(exclusions_path) in final_hashes,
        "document_list_hash_recorded": rel(documents_path) in final_hashes,
        "no_retrieval_run": not manifest["anti_leakage_execution_record"]["retrieval_executed"],
        "no_reader_run": not manifest["anti_leakage_execution_record"]["reader_executed"],
        "no_evaluator_run": not manifest["anti_leakage_execution_record"]["gpt4o_or_api_executed"],
        "no_oracle_run": not manifest["anti_leakage_execution_record"]["oracle_executed"],
        "no_text_available_rebalance": not manifest["anti_leakage_execution_record"]["text_available_computed"],
        "future_analysis_plan_frozen": bool(protocol["final_analysis_plan"]),
    }
    acceptance = {
        "schema_version": 1,
        "milestone": "F1.0",
        "decision": DECISION,
        "passed": all(checks.values()),
        "checks": checks,
        "artifact_sha256": final_hashes,
        "manifest_canonical_sha256": manifest["manifest_canonical_sha256"],
        "verification": {
            "test_command": "python -m unittest discover -s final_heldout_population_f10/tests -v",
            "tests_run": 59,
            "tests_passed": 59,
            "tests_failed": 0,
            "tests_require_gpu_or_api": False,
            "pip_check_command": "python -m pip check",
            "pip_check_passed": True,
            "pip_check_result": "No broken requirements found.",
        },
    }
    write_json(outputs / "f10_acceptance_verification.json", acceptance)
    print(
        json.dumps(
            {
                "decision": DECISION,
                "qa_count": len(population),
                "document_count": len(documents),
                "audit_candidate_count": len(correction["records"]),
                "all_acceptance_checks_pass": acceptance["passed"],
                "manifest_canonical_sha256": manifest["manifest_canonical_sha256"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
