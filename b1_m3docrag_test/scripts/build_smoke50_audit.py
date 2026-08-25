from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "outputs" / "smoke50_retrieval.jsonl"
OUTPUT = ROOT / "audit" / "smoke50_page_corrections.json"

# Explicit deviations from the intended one-based-PDF convention.
OVERRIDES = {
    "mmlb-0373-f607af1fe1": {
        "resolved_pages": [18],
        "status": "corrected_explicit",
        "note": "Raw page 20 points to PDF idx 19 (cash flow), but the dividend values 1767.80 and 1923.78 are visibly on PDF idx 18 (printed page 31).",
    },
    "mmlb-1086-22f6928079": {
        "resolved_pages": [38],
        "status": "corrected_explicit",
        "note": "Invested capital 13929 = total assets 15803 - cash 1874; both values are on PDF idx 38 (printed page 39), not raw page 40.",
    },
    "mmlb-1084-0894a70fc8": {
        "resolved_pages": [],
        "status": "invalid_question_document_mismatch",
        "include_in_retrieval_metrics": False,
        "note": "Question asks about AMCOR FY2020, but the assigned document is Best Buy 2023 10-K. No supporting evidence exists in this PDF.",
    },
}

DOC_NOTES = {
    "e79deb02a0c0e87511080836c5d4347b.pdf": "All answerable annotations were visually checked against rendered PNGs/PDF text and resolve as one-based PDF pages.",
    "afe620b9beac86c1027b96d31d396407.pdf": "Answerable annotations were checked against rendered pages; one explicit dividend-page correction is registered.",
    "BESTBUY_2023_10K.pdf": "Answerable annotations were checked against the financial statement pages; one explicit page correction and one invalid cross-document question are registered.",
}


def main() -> None:
    rows = [json.loads(line) for line in INPUT.read_text(encoding="utf-8").splitlines() if line.strip()]
    samples = {}
    for row in rows:
        raw = [int(p) for p in row["gold_pages"]]
        if not raw:
            item = {
                "doc_id": row["doc_id"],
                "raw_pages": [],
                "resolved_pages": [],
                "status": "unanswerable_no_evidence",
                "include_in_retrieval_metrics": False,
                "audit_note": "Dataset marks the sample unanswerable; retrieval evidence metrics do not apply.",
            }
        else:
            item = {
                "doc_id": row["doc_id"],
                "raw_pages": raw,
                "resolved_pages": [p - 1 for p in raw],
                "status": "resolved_one_based_pdf",
                "include_in_retrieval_metrics": True,
                "audit_note": DOC_NOTES[row["doc_id"]],
            }
        if row["sample_id"] in OVERRIDES:
            override = OVERRIDES[row["sample_id"]]
            item.update({k: v for k, v in override.items() if k != "note"})
            item["audit_note"] = override["note"]
        samples[row["sample_id"]] = item

    payload = {
        "schema_version": 1,
        "scope": "fixed 50-QA smoke set only",
        "source_annotation_policy": "Intended default is one-based PDF page numbering; known dataset exceptions are resolved explicitly per sample.",
        "internal_page_policy": "zero-based PDF page index",
        "default_conversion": "internal_page_idx = raw_annotated_page - 1",
        "warning": "This registry is an audited overlay. It does not modify the official dataset snapshot and must not be generalized to all 1091 QA.",
        "audit_method": "Manual review of the three source PDFs using rendered page PNGs plus PDF text extraction; cross-checked question, gold answer, and evidence location.",
        "samples": samples,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"output": str(OUTPUT), "samples": len(samples), "explicit_overrides": len(OVERRIDES)}, indent=2))


if __name__ == "__main__":
    main()
