from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from f10.audit import validate_audit
from f10.config import AUDIT
from f10.io_utils import read_json, write_json


def parse_orders(value: str) -> set[int]:
    orders: set[int] = set()
    for part in value.split(","):
        part = part.strip()
        if "-" in part:
            lo, hi = (int(x) for x in part.split("-", 1))
            orders.update(range(lo, hi + 1))
        elif part:
            orders.add(int(part))
    if not orders:
        raise ValueError("At least one explicit candidate order is required")
    return orders


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Record already completed human visual-audit decisions."
    )
    parser.add_argument("--role", required=True, choices=("PRIMARY", "RESERVE"))
    parser.add_argument("--orders", required=True)
    parser.add_argument(
        "--overrides",
        default="{}",
        help='JSON object keyed by sample_id, e.g. {"id":{"pages":[2],"status":"CORRECTED_NON_OFFSET","reason":"..."}}',
    )
    parser.add_argument("--overrides-file", type=Path)
    args = parser.parse_args()

    requested = parse_orders(args.orders)
    overrides = read_json(args.overrides_file) if args.overrides_file else json.loads(args.overrides)
    path = AUDIT / "final_heldout_page_corrections.json"
    registry = read_json(path)
    matched: set[int] = set()

    for record in registry["records"]:
        if record["candidate_role"] != args.role or int(record["candidate_order"]) not in requested:
            continue
        order = int(record["candidate_order"])
        matched.add(order)
        override = overrides.get(record["sample_id"])
        if override is not None:
            pages = [int(page) for page in override["pages"]]
            status = override["status"]
            reason = override["reason"]
        else:
            pages = [int(page) - 1 for page in record["raw_evidence_pages"]]
            status = "CORRECTED_PRINTED_TO_PDF_INDEX"
            reason = (
                "Human visual audit confirmed this sample's annotated one-based PDF-page "
                "ordinals individually against the rendered evidence; converted here to "
                "zero-based internal page_idx."
            )
        record["audited_evidence_pages"] = pages
        record["status"] = status
        record["reason"] = reason
        record["audit_notes"] = (
            "Reviewed the candidate-specific rendered annotation neighborhood listed in "
            "reviewed_page_indices; no retrieval, OCR, reader, evaluator, or global transform used."
        )

    missing = requested - matched
    if missing:
        raise ValueError(f"Unknown {args.role} candidate orders: {sorted(missing)}")
    validate_audit(registry)
    write_json(path, registry)
    print(json.dumps({"role": args.role, "recorded_orders": sorted(matched), "overrides": sorted(overrides)}, indent=2))


if __name__ == "__main__":
    main()
