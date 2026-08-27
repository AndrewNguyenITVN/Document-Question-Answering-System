from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
WORKSPACE = ROOT.parent
F10 = WORKSPACE / "final_heldout_population_f10"
SEED = 20260829
TARGET = 24


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def stable_key(sample_id: str) -> str:
    return hashlib.sha256(f"{SEED}:preflight:{sample_id}".encode()).hexdigest()


def main() -> None:
    population = read_json(F10 / "outputs" / "final_heldout_population.json")
    audit = read_json(F10 / "audit" / "final_heldout_page_corrections.json")
    audit_by_id = {row["sample_id"]: row for row in audit["records"]}

    mandatory_statuses = {
        "CORRECTED_NON_OFFSET",
        "CORRECTED_MIXED_CONVENTION",
        "UNCHANGED",
    }
    mandatory = [
        row for row in population if audit_by_id[row["sample_id"]]["status"] in mandatory_statuses
    ]
    fillers = sorted(
        [row for row in population if row["sample_id"] not in {x["sample_id"] for x in mandatory}],
        key=lambda row: (stable_key(row["sample_id"]), row["sample_id"]),
    )[: TARGET - len(mandatory)]
    selected = mandatory + fillers
    selected.sort(key=lambda row: (0 if row in mandatory else 1, stable_key(row["sample_id"])))

    records = []
    for order, sample in enumerate(selected):
        audited = audit_by_id[sample["sample_id"]]
        view_dir = F10 / "audit" / "views" / sample["sample_id"]
        images = [view_dir / f"page_{page_idx:04d}.png" for page_idx in audited["reviewed_page_indices"]]
        missing = [str(path) for path in images if not path.is_file()]
        if missing:
            raise FileNotFoundError(f"Missing frozen audit views: {missing}")
        records.append(
            {
                "spotcheck_order": order,
                "sample_id": sample["sample_id"],
                "doc_id": sample["doc_id"],
                "question": sample["question"],
                "answer": sample["answer"],
                "category_tags": sample["category_tags"],
                "audit_status": audited["status"],
                "raw_evidence_pages": audited["raw_evidence_pages"],
                "audited_evidence_pages": audited["audited_evidence_pages"],
                "audit_reason": audited["reason"],
                "audit_notes": audited["audit_notes"],
                "reviewed_page_indices": audited["reviewed_page_indices"],
                "rendered_images": [str(path.resolve()) for path in images],
                "integrity_result": "PENDING_HUMAN_VISUAL_CHECK",
                "integrity_notes": None,
            }
        )

    payload = {
        "schema_version": 1,
        "purpose": "Read-only clerical/index integrity spot-check before any F1.1 retrieval",
        "selection": {
            "seed": SEED,
            "target": TARGET,
            "algorithm": (
                "Include every final CORRECTED_NON_OFFSET, CORRECTED_MIXED_CONVENTION, and "
                "UNCHANGED record; fill to 24 by ascending SHA256(seed:preflight:sample_id)."
            ),
            "retrieval_or_model_output_used": False,
            "text_available_computed": False,
        },
        "record_count": len(records),
        "records": records,
        "overall_result": "PENDING_HUMAN_VISUAL_CHECK",
    }
    target = ROOT / "outputs" / "f11_preflight_audit_check.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"records": len(records), "output": str(target)}, indent=2))


if __name__ == "__main__":
    main()
