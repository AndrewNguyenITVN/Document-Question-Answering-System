from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from f11.config import BLIND_POPULATION, POPULATION
from f11.frozen import verify_frozen_inputs
from f11.io_utils import read_json, write_json


def main() -> None:
    verification = verify_frozen_inputs()
    source = read_json(POPULATION)
    rows = [
        {"sample_id": row["sample_id"], "doc_id": row["doc_id"], "question": row["question"]}
        for row in source
    ]
    if len(rows) != 150 or len({row["sample_id"] for row in rows}) != 150:
        raise RuntimeError("Blind population identity failure")
    write_json(BLIND_POPULATION, {
        "schema_version": 1,
        "phase": "A_BLIND_RETRIEVAL_INPUT",
        "allowed_fields": ["sample_id", "doc_id", "question"],
        "forbidden_fields_absent": ["answer", "audited_evidence_pages", "evidence_sources", "category_tags"],
        "source_population_sha256": verification["population_sha256"],
        "rows": rows,
    })
    print(json.dumps({"rows": len(rows), "verified": verification["checks_passed"]}, indent=2))


if __name__ == "__main__":
    main()
