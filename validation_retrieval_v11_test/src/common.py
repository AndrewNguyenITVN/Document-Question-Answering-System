from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKSPACE = ROOT.parent
POPULATION_PATH = WORKSPACE / "validation_population_test" / "outputs" / "validation150_population.json"
REGISTRY_PATH = WORKSPACE / "validation_population_test" / "audit" / "validation150_page_corrections.json"
MANIFEST_PATH = WORKSPACE / "validation_population_test" / "outputs" / "validation150_manifest.json"
DATASET_ROOT = WORKSPACE / "b1_m3docrag_test" / "data" / "MMLongBench-Doc"
OUTPUTS = ROOT / "outputs"
CACHE = ROOT / "cache"


def load_population() -> list[dict]:
    rows = json.loads(POPULATION_PATH.read_text(encoding="utf-8"))
    if len(rows) != 150 or len({row["sample_id"] for row in rows}) != 150:
        raise ValueError("Frozen population must contain exactly 150 unique samples")
    return rows


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]

