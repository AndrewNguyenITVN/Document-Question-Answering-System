from __future__ import annotations

import random
from collections import Counter, defaultdict
from pathlib import Path

from .config import COVERAGE_GOALS, PILOT_DOCS, QA_PER_DOCUMENT_CAP, RESERVE_SAMPLES, SEED, TARGET_DOCUMENTS, TARGET_SAMPLES
from .dataset import Sample, category_tags, duplicate_key


def eligible_samples(samples: list[Sample], pdf_root: Path) -> tuple[list[Sample], dict]:
    seen: set[tuple[str, str]] = set()
    eligible, duplicates = [], []
    excluded = Counter()
    for sample in samples:
        if sample.doc_id in PILOT_DOCS:
            excluded["pilot_document"] += 1
            continue
        if not sample.raw_evidence_pages or sample.answer.strip().lower() == "not answerable":
            excluded["unanswerable"] += 1
            continue
        if not (pdf_root / sample.doc_id).is_file():
            excluded["missing_pdf"] += 1
            continue
        key = duplicate_key(sample)
        if key in seen:
            duplicates.append(sample.sample_id)
            excluded["confirmed_duplicate_question_in_document"] += 1
            continue
        seen.add(key)
        eligible.append(sample)
    return eligible, {"excluded_counts": dict(excluded), "duplicate_sample_ids": duplicates}


def _shuffle_groups(samples: list[Sample], seed: int) -> tuple[list[str], dict[str, list[Sample]]]:
    by_doc: dict[str, list[Sample]] = defaultdict(list)
    for sample in samples:
        by_doc[sample.doc_id].append(sample)
    rng = random.Random(seed)
    docs = sorted(by_doc)
    rng.shuffle(docs)
    for doc_id in docs:
        by_doc[doc_id].sort(key=lambda sample: sample.sample_id)
        rng.shuffle(by_doc[doc_id])
    return docs, by_doc


def _select_one_per_document(docs: list[str], by_doc: dict[str, list[Sample]]) -> list[Sample]:
    selected = []
    for doc_id in docs:
        selected.append(by_doc[doc_id][0])
    return selected


def deterministic_selection(samples: list[Sample], pdf_root: Path) -> dict:
    eligible, exclusions = eligible_samples(samples, pdf_root)
    docs, by_doc = _shuffle_groups(eligible, SEED)
    selected_docs = docs[:TARGET_DOCUMENTS]
    capacity = sum(min(QA_PER_DOCUMENT_CAP, len(by_doc[doc])) for doc in selected_docs)
    if capacity < TARGET_SAMPLES + RESERVE_SAMPLES:
        for doc in docs[TARGET_DOCUMENTS:]:
            selected_docs.append(doc)
            capacity += min(QA_PER_DOCUMENT_CAP, len(by_doc[doc]))
            if capacity >= TARGET_SAMPLES + RESERVE_SAMPLES:
                break
    if capacity < TARGET_SAMPLES:
        raise RuntimeError("Insufficient deterministic capacity under QA/document cap")

    selected = _select_one_per_document(selected_docs, by_doc)
    counts = Counter(sample.doc_id for sample in selected)
    coverage = Counter(tag for sample in selected for tag in category_tags(sample))
    remaining = [sample for doc in selected_docs for sample in by_doc[doc][1:]]
    rank = {sample.sample_id: index for index, sample in enumerate(remaining)}
    while len(selected) < min(TARGET_SAMPLES + RESERVE_SAMPLES, capacity):
        candidates = [sample for sample in remaining if counts[sample.doc_id] < QA_PER_DOCUMENT_CAP]
        if not candidates:
            break

        def score(sample: Sample) -> tuple:
            tags = category_tags(sample)
            deficit_gain = sum(max(COVERAGE_GOALS[tag] - coverage[tag], 0) for tag in tags if tag in COVERAGE_GOALS)
            uncovered = sum(coverage[tag] < COVERAGE_GOALS[tag] for tag in tags if tag in COVERAGE_GOALS)
            return (uncovered, deficit_gain, -counts[sample.doc_id], -rank[sample.sample_id])

        chosen = max(candidates, key=score)
        selected.append(chosen)
        remaining.remove(chosen)
        counts[chosen.doc_id] += 1
        coverage.update(category_tags(chosen))

    primary = selected[:TARGET_SAMPLES]
    reserve = selected[TARGET_SAMPLES:TARGET_SAMPLES + RESERVE_SAMPLES]
    primary_docs = sorted({sample.doc_id for sample in primary})
    return {
        "schema_version": 1,
        "seed": SEED,
        "algorithm": "seeded document shuffle; select 30 documents; one QA/document; metadata deficit greedy with deterministic tie-break; cap 10",
        "qa_per_document_cap": QA_PER_DOCUMENT_CAP,
        "eligible_count": len(eligible),
        "selected_document_pool": selected_docs,
        "selected_document_count": len(selected_docs),
        "capacity_under_cap": capacity,
        "initial_primary_sample_ids": [sample.sample_id for sample in primary],
        "reserve_sample_ids": [sample.sample_id for sample in reserve],
        "initial_primary_document_ids": primary_docs,
        "category_coverage": dict(Counter(tag for sample in primary for tag in category_tags(sample))),
        "qa_per_document": dict(sorted(Counter(sample.doc_id for sample in primary).items())),
        **exclusions,
    }
