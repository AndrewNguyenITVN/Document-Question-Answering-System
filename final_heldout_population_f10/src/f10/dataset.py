from __future__ import annotations
import ast, hashlib, json
from dataclasses import asdict, dataclass
from pathlib import Path
from .config import *
from .io_utils import sha256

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
    def to_dict(self): return asdict(self)

def parse_list(value):
    if isinstance(value, list): return value
    parsed = ast.literal_eval(value)
    if not isinstance(parsed, list): raise ValueError(f"Expected list: {value!r}")
    return parsed

def load_samples() -> list[Sample]:
    rows=json.loads(SAMPLES.read_text(encoding="utf-8")); result=[]
    for index,row in enumerate(rows):
        stable=hashlib.sha1(f"{index}|{row['doc_id']}|{row['question']}".encode()).hexdigest()[:10]
        result.append(Sample(f"mmlb-{index:04d}-{stable}",index,str(row["doc_id"]),str(row["question"]),str(row["answer"]),[int(x) for x in parse_list(row["evidence_pages"])],[str(x) for x in parse_list(row["evidence_sources"])],str(row["answer_format"]),str(row["doc_type"])))
    return result

def verify_dataset() -> dict:
    qa_hash=sha256(SAMPLES); pdf_paths=sorted(PDFS.glob("*.pdf")); pdf_hashes={p.name:sha256(p) for p in pdf_paths}
    aggregate=hashlib.sha256("".join(f"{name}:{value}\n" for name,value in pdf_hashes.items()).encode()).hexdigest()
    checks={"qa_sha256":qa_hash==EXPECTED_QA_SHA256,"qa_count":len(load_samples())==EXPECTED_QA_COUNT,"pdf_count":len(pdf_paths)==EXPECTED_PDF_COUNT,"pdf_aggregate":aggregate==EXPECTED_PDF_AGGREGATE_SHA256}
    if not all(checks.values()): raise RuntimeError(f"Pinned V1 dataset identity mismatch: {checks}")
    return {"repository":"mayubo2333/MMLongBench-Doc","version":"V1","revision":"2ff6aa9237fc777b6627dc57a486e9225ac5fb86","qa_file":"samples.json","qa_sha256":qa_hash,"qa_count":len(load_samples()),"pdf_count":len(pdf_paths),"pdf_directory_aggregate_sha256":aggregate,"checks":checks}

def tags(sample: Sample) -> list[str]:
    result={"cross_page" if len(sample.raw_evidence_pages)>1 else "single_page"}
    src=" ".join(sample.evidence_sources).lower()
    if "table" in src: result.add("table")
    if "chart" in src or "figure" in src: result.add("chart_figure")
    if "text" in src or "layout" in src: result.add("text_layout")
    return sorted(result)
