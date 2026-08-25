from __future__ import annotations

import ast
import hashlib
import json
import random
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass(frozen=True)
class Sample:
    sample_id: str
    doc_id: str
    question: str
    answer: str
    evidence_pages: list[int]
    evidence_sources: list[str]
    answer_format: str
    doc_type: str

    def to_dict(self) -> dict:
        return asdict(self)


class MMLongBenchDoc:
    """Load the immutable official snapshot and retain its raw page annotations.

    MMLongBench-Doc intends one-based PDF numbering, but known annotations mix
    conventions or point to incorrect pages. ``evidence_pages`` is therefore
    raw annotation data, not a guaranteed internal page index. Experiments must
    resolve it through a scoped correction registry before retrieval scoring.
    """

    def __init__(self, root: Path):
        self.root = Path(root).resolve()
        self.samples_path = self.root / "samples.json"
        self.documents_dir = self.root / "documents"
        raw = json.loads(self.samples_path.read_text(encoding="utf-8"))
        self.samples = [self._adapt(i, row) for i, row in enumerate(raw)]
        self.by_id = {sample.sample_id: sample for sample in self.samples}

    @staticmethod
    def _parse_list(value) -> list:
        if isinstance(value, list):
            return value
        parsed = ast.literal_eval(value)
        if not isinstance(parsed, list):
            raise ValueError(f"Expected list annotation, got: {value!r}")
        return parsed

    @classmethod
    def _adapt(cls, index: int, row: dict) -> Sample:
        annotated_pages = [int(p) for p in cls._parse_list(row["evidence_pages"])]
        if any(page < 0 for page in annotated_pages):
            raise ValueError(f"Invalid evidence page(s): {annotated_pages}")
        stable = hashlib.sha1(
            f"{index}|{row['doc_id']}|{row['question']}".encode("utf-8")
        ).hexdigest()[:10]
        return Sample(
            sample_id=f"mmlb-{index:04d}-{stable}",
            doc_id=row["doc_id"],
            question=row["question"],
            answer=str(row["answer"]),
            evidence_pages=list(annotated_pages),
            evidence_sources=[str(x) for x in cls._parse_list(row["evidence_sources"])],
            answer_format=str(row["answer_format"]),
            doc_type=str(row["doc_type"]),
        )

    def pdf_path(self, doc_id: str) -> Path:
        path = (self.documents_dir / doc_id).resolve()
        if path.parent != self.documents_dir.resolve() or not path.is_file():
            raise FileNotFoundError(f"PDF not found for doc_id={doc_id!r}: {path}")
        return path

    def select(self, sample_ids: list[str]) -> list[Sample]:
        missing = [sid for sid in sample_ids if sid not in self.by_id]
        if missing:
            raise KeyError(f"Unknown sample ids: {missing[:5]}")
        return [self.by_id[sid] for sid in sample_ids]


def sample_tags(sample: Sample) -> set[str]:
    tags = {"unanswerable" if not sample.evidence_pages else "answerable"}
    if len(sample.evidence_pages) > 1:
        tags.add("cross_page")
    elif len(sample.evidence_pages) == 1:
        tags.add("single_page")
    sources = " ".join(sample.evidence_sources).lower()
    if "table" in sources:
        tags.add("table")
    if "chart" in sources or "figure" in sources:
        tags.add("visual")
    if "text" in sources or "layout" in sources:
        tags.add("text")
    return tags


def select_smoke_samples(samples: list[Sample], count: int, seed: int) -> list[Sample]:
    """Reproducible, category-aware smoke set, biased to fewer documents.

    This is a stability smoke set rather than an official benchmark subset.
    Fewer documents make the mandatory visual indexing feasible on 12 GB VRAM.
    """
    if count > len(samples):
        raise ValueError("Requested more samples than available")
    rng = random.Random(seed)
    shuffled = list(samples)
    rng.shuffle(shuffled)
    by_doc: dict[str, list[Sample]] = {}
    for sample in shuffled:
        by_doc.setdefault(sample.doc_id, []).append(sample)

    required = {"single_page", "cross_page", "text", "table", "visual", "answerable", "unanswerable"}
    chosen_docs: list[str] = []
    covered: set[str] = set()
    available = set(by_doc)
    capacity = 0
    while capacity < count and available:
        def score(doc_id: str) -> tuple[int, int, str]:
            tags = set().union(*(sample_tags(s) for s in by_doc[doc_id]))
            return (len((required - covered) & tags), len(by_doc[doc_id]), doc_id)
        doc_id = max(available, key=score)
        available.remove(doc_id)
        chosen_docs.append(doc_id)
        capacity += len(by_doc[doc_id])
        covered |= set().union(*(sample_tags(s) for s in by_doc[doc_id]))

    pool = [s for doc_id in chosen_docs for s in by_doc[doc_id]]
    selected: list[Sample] = []
    for tag in sorted(required):
        candidate = next((s for s in pool if s not in selected and tag in sample_tags(s)), None)
        if candidate:
            selected.append(candidate)
    selected.extend(s for s in pool if s not in selected)
    return selected[:count]
