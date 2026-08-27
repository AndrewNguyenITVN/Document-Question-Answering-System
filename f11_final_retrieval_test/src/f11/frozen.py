from __future__ import annotations

import hashlib
import subprocess

from .config import (CORRECTIONS, EXPECTED, EXPOSURE, F10_MANIFEST, PDFS,
                     POPULATION, PROTOCOL, SAMPLES, WORKSPACE)
from .io_utils import canonical_sha, read_json, sha256_file


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=WORKSPACE, text=True, encoding="utf-8").strip()


def pdf_aggregate() -> tuple[int, str]:
    paths = sorted(PDFS.glob("*.pdf"))
    values = {path.name: sha256_file(path) for path in paths}
    aggregate = hashlib.sha256("".join(f"{name}:{value}\n" for name, value in values.items()).encode()).hexdigest()
    return len(paths), aggregate


def verify_frozen_inputs() -> dict:
    population = read_json(POPULATION)
    corrections = read_json(CORRECTIONS)
    exposure = read_json(EXPOSURE)
    manifest = read_json(F10_MANIFEST)
    pdf_count, pdf_hash = pdf_aggregate()
    actual = {
        "protocol_sha256": sha256_file(PROTOCOL),
        "population_sha256": sha256_file(POPULATION),
        "correction_sha256": sha256_file(CORRECTIONS),
        "exposure_canonical_sha256": exposure["registry_canonical_sha256"],
        "manifest_canonical_sha256": manifest["manifest_canonical_sha256"],
        "qa_sha256": sha256_file(SAMPLES),
        "pdf_aggregate_sha256": pdf_hash,
        "qa_count": len(read_json(SAMPLES)),
        "pdf_count": pdf_count,
        "population_count": len(population),
        "document_count": len({row["doc_id"] for row in population}),
        "protocol_tag_commit": git("rev-list", "-n", "1", "final-protocol-freeze-v1"),
        "population_tag_commit": git("rev-list", "-n", "1", "final-heldout-population-v1"),
    }
    for key, expected in EXPECTED.items():
        if actual[key] != expected:
            raise RuntimeError(f"Frozen input mismatch for {key}: {actual[key]} != {expected}")
    if actual["protocol_tag_commit"] != "7b24446901aa5ee3297447c302a147ac1cfe4268":
        raise RuntimeError("Protocol tag moved")
    if actual["population_tag_commit"] != "d1e9ac1ef646eeac941876147d0b7d4d5e0d2344":
        raise RuntimeError("Population tag moved")
    if any(not row.get("audited_evidence_pages") for row in population):
        raise RuntimeError("Population is not fully audited")
    if manifest["overlap_verification"]["exposed_document_overlap_count"] != 0 or manifest["overlap_verification"]["prior_sample_overlap_count"] != 0:
        raise RuntimeError("Frozen population overlap is nonzero")
    correction_basis = {key: value for key, value in corrections.items() if key != "audit_canonical_sha256"}
    if canonical_sha(correction_basis) != corrections["audit_canonical_sha256"]:
        raise RuntimeError("Correction canonical hash mismatch")
    actual["checks_passed"] = True
    return actual
