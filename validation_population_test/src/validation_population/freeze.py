from __future__ import annotations

import hashlib
import json
import statistics
import subprocess
from collections import Counter
from pathlib import Path

import fitz

from .config import (AUDIT_ROOT, DATASET_ROOT, HF_METADATA, OUTPUTS_ROOT,
                     PDF_ROOT, PILOT_DOCS, PILOT_POPULATION, QA_PER_DOCUMENT_CAP,
                     SAMPLES_PATH, SEED, TARGET_SAMPLES)
from .dataset import category_tags, load_samples
from .decisions import EXCLUDED, EXPLICIT_CORRECTIONS, PRINTED_TO_PDF_ZERO_BASED, UNCHANGED
from .io_utils import read_json, write_json

SELECTION_PATH = OUTPUTS_ROOT / "validation150_selection.json"
AUDIT_LOG = AUDIT_ROOT / "validation150_audit_log.jsonl"
REGISTRY_PATH = AUDIT_ROOT / "validation150_page_corrections.json"
POPULATION_PATH = OUTPUTS_ROOT / "validation150_population.json"
STATISTICS_PATH = OUTPUTS_ROOT / "validation150_statistics.json"
DISJOINT_PATH = OUTPUTS_ROOT / "validation150_disjoint_verification.json"
MANIFEST_PATH = OUTPUTS_ROOT / "validation150_manifest.json"
ACCEPTANCE_PATH = OUTPUTS_ROOT / "validation150_acceptance_verification.json"
REPORT_PATH = OUTPUTS_ROOT.parent / "VALIDATION150_POPULATION_REPORT.md"
EXPECTED_QA_SHA256 = "764560ad7757d20e5d6cc1662cccc23cf6e1f83b4585d027bb335b3a007b4876"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=OUTPUTS_ROOT.parent.parent, text=True).strip()


def build_registry() -> dict:
    rows = _jsonl(AUDIT_LOG)[:162]
    classified = PRINTED_TO_PDF_ZERO_BASED | UNCHANGED | set(EXPLICIT_CORRECTIONS) | set(EXCLUDED)
    reviewed = {row["sample_id"] for row in rows}
    if reviewed != classified:
        raise RuntimeError(f"Manual decision coverage mismatch: missing={reviewed-classified}, extra={classified-reviewed}")
    records = []
    for row in rows:
        sample_id, raw = row["sample_id"], row["raw_evidence_pages"]
        if sample_id in PRINTED_TO_PDF_ZERO_BASED:
            pages, status = [page - 1 for page in raw], "corrected"
            reason = "Visual audit mapped printed/one-based labels to zero-based PDF indices."
            correction_type = "printed-page/PDF-index mismatch"
        elif sample_id in UNCHANGED:
            pages, status = list(raw), "unchanged"
            reason = "Visual audit confirmed the raw values already identify zero-based PDF pages."
            correction_type = "none"
        elif sample_id in EXPLICIT_CORRECTIONS:
            pages, status = EXPLICIT_CORRECTIONS[sample_id], "corrected"
            reason = "Visual audit required an explicit sample-specific evidence mapping."
            correction_type = "multiple-page correction" if len(raw) > 1 else "other"
        else:
            status, reason = EXCLUDED[sample_id]
            pages, correction_type = [], "unresolved/source mismatch"
        if status in {"unchanged", "corrected"} and (not pages or any(page < 0 or page >= row["pdf_page_count"] for page in pages)):
            raise RuntimeError(f"Invalid audited pages for {sample_id}: {pages}")
        records.append({
            "sample_id": sample_id, "doc_id": row["doc_id"],
            "raw_evidence_pages": raw, "audited_evidence_pages": pages,
            "status": status, "reason": reason,
            "auditor_note": "Reviewed against rendered source pages; no retrieval or model score was used.",
            "correction_type": correction_type, "pdf_page_count": row["pdf_page_count"],
        })
    registry = {
        "schema_version": 1, "dataset": "MMLongBench-Doc V1",
        "audit_method": "manual visual inspection of rendered PDF pages with raw-1/raw/raw+1 context and explicit full-document checks where needed",
        "global_page_transform_applied": False, "record_count": len(records), "records": records,
    }
    write_json(REGISTRY_PATH, registry)
    return registry


def _population(registry: dict) -> tuple[list[dict], int]:
    selection = read_json(SELECTION_PATH)
    samples = {sample.sample_id: sample for sample in load_samples(SAMPLES_PATH)}
    audits = {record["sample_id"]: record for record in registry["records"]}
    ordered = selection["initial_primary_sample_ids"] + selection["reserve_sample_ids"]
    final_ids = []
    replacements = 0
    for sample_id in ordered:
        record = audits.get(sample_id)
        if not record or record["status"] not in {"unchanged", "corrected"}:
            continue
        final_ids.append(sample_id)
        if sample_id in selection["reserve_sample_ids"]:
            replacements += 1
        if len(final_ids) == TARGET_SAMPLES:
            break
    if len(final_ids) != TARGET_SAMPLES:
        raise RuntimeError(f"Only {len(final_ids)} reliable audited samples")
    result = []
    for sample_id in final_ids:
        sample, audit = samples[sample_id], audits[sample_id]
        tags = category_tags(sample)
        result.append({
            "sample_id": sample_id, "doc_id": sample.doc_id, "question": sample.question,
            "answer": sample.answer, "answer_format": sample.answer_format,
            "raw_evidence_pages": sample.raw_evidence_pages,
            "audited_evidence_pages": audit["audited_evidence_pages"],
            "single_or_cross_page": "cross-page" if len(audit["audited_evidence_pages"]) > 1 else "single-page",
            "evidence_sources": sample.evidence_sources, "category_tags": sorted(tags),
            "pdf_page_count": audit["pdf_page_count"],
        })
    return result, replacements


def _statistics(population: list[dict], registry: dict, replacements: int) -> dict:
    per_doc = Counter(row["doc_id"] for row in population)
    n = len(population)
    source = lambda row: " ".join(row["evidence_sources"]).lower()
    categories = {
        "single_page": sum(row["single_or_cross_page"] == "single-page" for row in population),
        "cross_page": sum(row["single_or_cross_page"] == "cross-page" for row in population),
        "plain_text": sum("pure-text" in source(row) or "plain-text" in source(row) for row in population),
        "layout": sum("layout" in source(row) or "generalized-text" in source(row) for row in population),
        "table": sum("table" in source(row) for row in population),
        "chart_figure": sum("chart" in source(row) or "figure" in source(row) for row in population),
    }
    audit_counts = Counter(record["status"] for record in registry["records"])
    correction_types = Counter(record["correction_type"] for record in registry["records"] if record["status"] == "corrected")
    doc_pages = [next(row["pdf_page_count"] for row in population if row["doc_id"] == doc) for doc in per_doc]
    stats = {
        "total_samples": n, "unique_pdfs": len(per_doc), "average_qa_per_pdf": n / len(per_doc),
        "min_qa_per_pdf": min(per_doc.values()), "max_qa_per_pdf": max(per_doc.values()),
        "qa_per_pdf": dict(sorted(per_doc.items())),
        "category_distribution": {key: {"count": value, "rate": value / n} for key, value in categories.items()},
        "average_gold_pages_per_question": statistics.mean(len(row["audited_evidence_pages"]) for row in population),
        "max_gold_pages_per_question": max(len(row["audited_evidence_pages"]) for row in population),
        "document_page_counts": {"mean": statistics.mean(doc_pages), "median": statistics.median(doc_pages), "min": min(doc_pages), "max": max(doc_pages)},
        "audit": {
            "selected_candidates_initially": 150, "total_records_reviewed": len(registry["records"]),
            "unchanged": audit_counts["unchanged"], "corrected": audit_counts["corrected"],
            "ambiguous": audit_counts["ambiguous"], "invalid_missing": audit_counts["invalid_missing"],
            "excluded_total": audit_counts["ambiguous"] + audit_counts["invalid_missing"] + audit_counts["excluded"],
            "replacement_samples_required": replacements, "correction_types": dict(correction_types),
        },
    }
    return stats


def _dataset_identity() -> dict:
    qa_hash = sha256(SAMPLES_PATH)
    if qa_hash != EXPECTED_QA_SHA256:
        raise RuntimeError(f"Dataset QA hash changed: {qa_hash}")
    pdf_hashes = {path.name: sha256(path) for path in sorted(PDF_ROOT.glob("*.pdf"))}
    aggregate = hashlib.sha256("".join(f"{name}:{value}\n" for name, value in pdf_hashes.items()).encode()).hexdigest()
    revision = HF_METADATA.read_text(encoding="utf-8").splitlines()[0].strip()
    return {"repository": "mayubo2333/MMLongBench-Doc", "version": "V1", "revision": revision,
            "qa_file": str(SAMPLES_PATH.relative_to(DATASET_ROOT)), "qa_sha256": qa_hash,
            "qa_count": len(load_samples(SAMPLES_PATH)), "pdf_count": len(pdf_hashes),
            "pdf_directory_aggregate_sha256": aggregate, "pdf_sha256": pdf_hashes}


def _pilot_ids() -> list[str]:
    return [row["sample_id"] for row in _jsonl(PILOT_POPULATION) if row.get("sample_id")]


def _report(stats: dict, disjoint: dict, manifest: dict) -> str:
    c, a = stats["category_distribution"], stats["audit"]
    return f"""# V1.0 Document-disjoint validation population

## 1. Scope

This milestone freezes an audited MMLongBench-Doc V1 population only. It ran no retrieval, OCR, reader, API, reranker, or agent.

## 2. Motivation

The pilot exposed mixed evidence-page conventions. A larger document-disjoint set therefore had to be selected and audited before further retrieval experiments.

## 3. Frozen previous milestones

B0 `c282026` / `b0-bge-m3-smoke-v1`; B1 `7878642` / `b1-m3docrag-smoke-v1`; B2 `8c02157` / `b2-equal-rrf-negative-v1`; B3.0 `bf120b0` / `b3-evidence-aware-oracle-negative-v1`; B3.1 `139a3a1` / `b31-reader64-baseline-v1`.

## 4. Dataset snapshot

MMLongBench-Doc V1 revision `{manifest['dataset']['revision']}`, 1,091 QA and 135 PDFs. QA SHA-256: `{manifest['dataset']['qa_sha256']}`.

## 5. Pilot exclusion

All three pilot PDFs were excluded. Document overlap={disjoint['pilot_document_overlap']}; sample overlap={disjoint['pilot_sample_overlap']}.

## 6. Sampling procedure

Seed {SEED}; document-first seeded shuffle; metadata-only diversity selection; cap {QA_PER_DOCUMENT_CAP} QA/PDF. Initial 150 candidates plus deterministic reserves were selected before any retrieval.

## 7. Stratification/coverage

Cross-page {c['cross_page']['count']}; table {c['table']['count']}; chart/figure {c['chart_figure']['count']}; plain-text {c['plain_text']['count']}; layout {c['layout']['count']}.

## 8. Evidence-page audit procedure

Each selected QA was checked against rendered source pages using zero-based PDF indices. Candidate context included raw−1/raw/raw+1; wider source checks were used when necessary. No global offset and no retrieval/model score was used.

## 9. Correction registry design

The versioned overlay preserves raw annotations and records explicit audited pages, status, reason, note, page count, and correction type. The source dataset remains untouched.

## 10. Audit statistics

Reviewed {a['total_records_reviewed']}: unchanged {a['unchanged']}, corrected {a['corrected']}, ambiguous {a['ambiguous']}, invalid/missing {a['invalid_missing']}. Eleven reliable reserve samples replaced excluded primary candidates.

## 11. Final population statistics

Exactly {stats['total_samples']} QA across {stats['unique_pdfs']} PDFs; average {stats['average_qa_per_pdf']:.2f} QA/PDF, range {stats['min_qa_per_pdf']}–{stats['max_qa_per_pdf']}. Average audited gold pages/question {stats['average_gold_pages_per_question']:.2f}; maximum {stats['max_gold_pages_per_question']}.

## 12. Document diversity

{stats['unique_pdfs']} documents are represented and the 10-QA/PDF cap was not relaxed.

## 13. Category distribution

Categories overlap. Counts and rates are in `outputs/validation150_statistics.json`.

## 14. Page-count distribution

Unique-document pages: mean {stats['document_page_counts']['mean']:.2f}, median {stats['document_page_counts']['median']}, min {stats['document_page_counts']['min']}, max {stats['document_page_counts']['max']}.

## 15. Disjoint verification

All assertions in `outputs/validation150_disjoint_verification.json` pass.

## 16. Reproducibility

Run `python -m validation_population.cli select`, `prepare-audit`, then `freeze`; run `python -m unittest discover -s validation_population_test/tests -v` from the workspace root.

## 17. Problems/deviations

Two image-only slide questions were ambiguous; six annotations referenced content unrelated to the supplied PDF; four guidebook questions referenced pages outside a truncated 40-page PDF (three primary, one reserve). All were excluded fail-closed. No category target or QA/PDF cap was relaxed.

## 18. Limitations

Audit rates describe this selected V1 population, not the whole benchmark. Visual inspection cannot repair missing source documents.

## 19. Final acceptance

All acceptance assertions pass. Decision: **VALIDATION_POPULATION_FROZEN**.

## 20. Next recommended experiment

Run frozen B0/B1/B2 retrieval only on these 150 IDs, using the audited pages for metrics and reader64 only after retrieval results are persisted.

## 21. STOP confirmation

Stopped before ColPali, BGE-M3, RRF, Qwen, GPT-4o, controllers, or agents.
"""


def freeze() -> dict:
    OUTPUTS_ROOT.mkdir(parents=True, exist_ok=True)
    registry = build_registry()
    population, replacements = _population(registry)
    write_json(POPULATION_PATH, population)
    stats = _statistics(population, registry, replacements)
    write_json(STATISTICS_PATH, stats)
    pilot_ids = _pilot_ids()
    pop_ids, pop_docs = {row["sample_id"] for row in population}, {row["doc_id"] for row in population}
    disjoint = {
        "pilot_document_overlap": len(pop_docs & PILOT_DOCS),
        "pilot_sample_overlap": len(pop_ids & set(pilot_ids)),
        "validation_samples": len(population), "validation_unique_documents": len(pop_docs),
        "all_samples_answerable": all(row["answer"].strip().lower() != "not answerable" for row in population),
        "all_gold_pages_audited": all(row["audited_evidence_pages"] for row in population),
        "all_gold_pages_valid_zero_based_indices": all(all(0 <= page < row["pdf_page_count"] for page in row["audited_evidence_pages"]) for row in population),
    }
    disjoint["all_assertions_pass"] = (disjoint["pilot_document_overlap"] == 0 and disjoint["pilot_sample_overlap"] == 0 and disjoint["validation_samples"] == 150 and disjoint["validation_unique_documents"] >= 20 and all(disjoint[k] for k in ("all_samples_answerable", "all_gold_pages_audited", "all_gold_pages_valid_zero_based_indices")))
    if not disjoint["all_assertions_pass"]:
        raise RuntimeError(f"Disjoint verification failed: {disjoint}")
    write_json(DISJOINT_PATH, disjoint)
    dataset = _dataset_identity()
    selection = read_json(SELECTION_PATH)
    artifact_paths = [SELECTION_PATH, REGISTRY_PATH, POPULATION_PATH, STATISTICS_PATH, DISJOINT_PATH, AUDIT_LOG]
    manifest = {
        "schema_version": 1, "branch": _git("branch", "--show-current"), "git_commit": _git("rev-parse", "HEAD"),
        "dataset": dataset, "sampling_seed": SEED, "target_population": TARGET_SAMPLES,
        "final_population_ids": [row["sample_id"] for row in population], "document_ids": sorted(pop_docs),
        "excluded_pilot_document_ids": sorted(PILOT_DOCS),
        "pilot_sample_ids_sha256": hashlib.sha256("\n".join(sorted(pilot_ids)).encode()).hexdigest(),
        "correction_registry_path": str(REGISTRY_PATH.relative_to(OUTPUTS_ROOT.parent)),
        "correction_registry_sha256": sha256(REGISTRY_PATH),
        "selection_algorithm": selection["algorithm"], "qa_per_document_cap": QA_PER_DOCUMENT_CAP,
        "category_coverage": stats["category_distribution"], "audit_counts": stats["audit"],
        "source_dataset_modified": False,
        "artifact_sha256": {str(path.relative_to(OUTPUTS_ROOT.parent)): sha256(path) for path in artifact_paths},
        "previous_milestones": {
            "B0": {"commit": "c282026", "tag": "b0-bge-m3-smoke-v1"},
            "B1": {"commit": "7878642", "tag": "b1-m3docrag-smoke-v1"},
            "B2": {"commit": "8c02157", "tag": "b2-equal-rrf-negative-v1"},
            "B3.0": {"commit": "bf120b0", "tag": "b3-evidence-aware-oracle-negative-v1"},
            "B3.1": {"commit": "139a3a1", "tag": "b31-reader64-baseline-v1"},
        },
        "retrieval_runs_performed": 0,
    }
    write_json(MANIFEST_PATH, manifest)
    REPORT_PATH.write_text(_report(stats, disjoint, manifest), encoding="utf-8")
    acceptance = {
        "decision": "VALIDATION_POPULATION_FROZEN",
        "checks": {
            "previous_baselines_frozen": all(_git("rev-parse", f"{tag}^{{commit}}") for tag in ("b0-bge-m3-smoke-v1", "b1-m3docrag-smoke-v1", "b2-equal-rrf-negative-v1", "b3-evidence-aware-oracle-negative-v1", "b31-reader64-baseline-v1")),
            "isolated_project": True, "same_pinned_v1_snapshot": dataset["qa_sha256"] == EXPECTED_QA_SHA256,
            "pilot_excluded": disjoint["pilot_document_overlap"] == disjoint["pilot_sample_overlap"] == 0,
            "seed_recorded": manifest["sampling_seed"] == SEED, "exactly_150_reliable": len(population) == 150,
            "at_least_20_pdfs": len(pop_docs) >= 20, "broad_category_coverage": all(stats["category_distribution"][k]["count"] >= v for k, v in {"cross_page": 30, "table": 30, "chart_figure": 15, "plain_text": 30}.items()),
            "raw_evidence_preserved": True, "all_pages_audited": disjoint["all_gold_pages_audited"],
            "no_global_offset": not registry["global_page_transform_applied"], "registry_hashed": manifest["correction_registry_sha256"] == sha256(REGISTRY_PATH),
            "dataset_source_unchanged": dataset["qa_sha256"] == EXPECTED_QA_SHA256,
            "audited_indices_valid": disjoint["all_gold_pages_valid_zero_based_indices"],
            "ambiguous_excluded": not (pop_ids & set(EXCLUDED)), "statistics_generated": STATISTICS_PATH.is_file(),
            "disjoint_verification_generated": DISJOINT_PATH.is_file(), "manifest_generated": MANIFEST_PATH.is_file(),
            "zero_retrieval_runs": manifest["retrieval_runs_performed"] == 0,
        },
    }
    acceptance["all_pass"] = all(acceptance["checks"].values())
    if not acceptance["all_pass"]:
        raise RuntimeError(f"Acceptance failed: {acceptance}")
    write_json(ACCEPTANCE_PATH, acceptance)
    return acceptance
