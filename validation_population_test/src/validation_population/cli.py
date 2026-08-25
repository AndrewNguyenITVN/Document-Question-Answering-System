from __future__ import annotations

import argparse
import json

from .audit import build_audit_log, write_contact_sheets, write_html
from .config import AUDIT_ROOT, OUTPUTS_ROOT, PDF_ROOT, SAMPLES_PATH, TARGET_SAMPLES, VIEWS_ROOT
from .dataset import load_samples
from .io_utils import read_json, write_json
from .selection import deterministic_selection
from .freeze import freeze


SELECTION_PATH = OUTPUTS_ROOT / "validation150_selection.json"
AUDIT_LOG = AUDIT_ROOT / "validation150_audit_log.jsonl"


def select() -> None:
    result = deterministic_selection(load_samples(SAMPLES_PATH), PDF_ROOT)
    write_json(SELECTION_PATH, result)
    print(json.dumps({key: result[key] for key in ("eligible_count", "selected_document_count", "capacity_under_cap", "category_coverage")}, indent=2))


def prepare_audit() -> None:
    selection = read_json(SELECTION_PATH)
    by_id = {sample.sample_id: sample for sample in load_samples(SAMPLES_PATH)}
    ids = selection["initial_primary_sample_ids"] + selection["reserve_sample_ids"]
    rows = build_audit_log([by_id[sample_id] for sample_id in ids], PDF_ROOT, VIEWS_ROOT, AUDIT_LOG)
    write_html(rows, AUDIT_ROOT / "validation150_audit_view.html")
    contacts = write_contact_sheets(rows[:TARGET_SAMPLES], VIEWS_ROOT / "contact_sheets")
    print(json.dumps({"audit_candidates": len(rows), "primary": TARGET_SAMPLES, "contact_sheets": len(contacts), "views_root": str(VIEWS_ROOT)}, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser(description="MMLongBench-Doc V1 validation population")
    parser.add_argument("command", choices=("select", "prepare-audit", "freeze"))
    args = parser.parse_args()
    result = {"select": select, "prepare-audit": prepare_audit, "freeze": freeze}[args.command]()
    if result is not None:
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
