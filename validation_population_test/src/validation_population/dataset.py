from __future__ import annotations

import ast
import hashlib
import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass(frozen=True)
class Sample:
    sample_id: str
    source_index: int
    doc_id: str
    question: str
    answer: str
    raw_evidence_pages: list[int]
    evidence_sources: list[str]
    answer_format: str
    doc_type: str

    def to_dict(self) -> dict:
        return asdict(self)


def parse_list(value) -> list:
    if isinstance(value, list):
        return value
    parsed = ast.literal_eval(value)
    if not isinstance(parsed, list):
        raise ValueError(f"Expected list, got {value!r}")
    return parsed


def load_samples(path: Path) -> list[Sample]:
    rows = json.loads(path.read_text(encoding="utf-8"))
    result = []
    for index, row in enumerate(rows):
        stable = hashlib.sha1(f"{index}|{row['doc_id']}|{row['question']}".encode("utf-8")).hexdigest()[:10]
        result.append(Sample(
            sample_id=f"mmlb-{index:04d}-{stable}",
            source_index=index,
            doc_id=str(row["doc_id"]),
            question=str(row["question"]),
            answer=str(row["answer"]),
            raw_evidence_pages=[int(page) for page in parse_list(row["evidence_pages"])],
            evidence_sources=[str(source) for source in parse_list(row["evidence_sources"])],
            answer_format=str(row["answer_format"]),
            doc_type=str(row["doc_type"]),
        ))
    return result


def category_tags(sample: Sample) -> set[str]:
    result = {"cross_page" if len(sample.raw_evidence_pages) > 1 else "single_page"}
    sources = " ".join(sample.evidence_sources).lower()
    if "table" in sources:
        result.add("table")
    if "chart" in sources or "figure" in sources:
        result.add("chart_figure")
    if "text" in sources or "layout" in sources:
        result.add("text_layout")
    return result


def duplicate_key(sample: Sample) -> tuple[str, str]:
    question = re.sub(r"\s+", " ", sample.question.lower()).strip()
    return sample.doc_id.lower(), question

