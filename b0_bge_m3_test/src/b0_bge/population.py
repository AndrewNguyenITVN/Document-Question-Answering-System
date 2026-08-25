from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

from .io_utils import read_jsonl, sha256_file


@dataclass(frozen=True)
class AuditedSample:
    sample_id: str
    doc_id: str
    question: str
    raw_gold_pages: list[int]
    audited_gold_pages: list[int]
    evidence_sources: list[str]

    def to_dict(self) -> dict:
        return asdict(self)


def load_audited_population(registry_path: Path, b1_retrieval_path: Path) -> list[AuditedSample]:
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    b1_rows = read_jsonl(b1_retrieval_path)
    by_id = {row["sample_id"]: row for row in b1_rows}
    eligible_ids = [
        sid
        for sid, audit in registry["samples"].items()
        if audit.get("include_in_retrieval_metrics", False) and audit.get("resolved_pages")
    ]
    if len(eligible_ids) != 37 or len(set(eligible_ids)) != 37:
        raise ValueError(f"Frozen audited population must contain exactly 37 unique samples, got {len(eligible_ids)}")
    missing = [sid for sid in eligible_ids if sid not in by_id]
    if missing:
        raise ValueError(f"Frozen B1 retrieval is missing audited samples: {missing}")
    samples = []
    for sid in eligible_ids:
        audit = registry["samples"][sid]
        row = by_id[sid]
        if row["doc_id"] != audit["doc_id"]:
            raise ValueError(f"doc_id mismatch for {sid}")
        samples.append(AuditedSample(
            sample_id=sid,
            doc_id=row["doc_id"],
            question=row["question"],
            raw_gold_pages=list(audit["raw_pages"]),
            audited_gold_pages=list(audit["resolved_pages"]),
            evidence_sources=list(row.get("evidence_sources", [])),
        ))
    return samples


def population_manifest(registry_path: Path, b1_retrieval_path: Path, samples: list[AuditedSample]) -> dict:
    return {
        "population_size": len(samples),
        "sample_ids": [sample.sample_id for sample in samples],
        "doc_ids": list(dict.fromkeys(sample.doc_id for sample in samples)),
        "correction_registry": str(registry_path.resolve()),
        "correction_registry_sha256": sha256_file(registry_path),
        "frozen_b1_retrieval": str(b1_retrieval_path.resolve()),
        "frozen_b1_retrieval_sha256": sha256_file(b1_retrieval_path),
    }

