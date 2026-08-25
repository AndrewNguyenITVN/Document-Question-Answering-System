from __future__ import annotations

import json
from pathlib import Path


def read_ids(path: Path) -> list[str]:
    data = json.loads(path.read_text(encoding="utf-8"))
    return data["sample_ids"] if isinstance(data, dict) else data


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")

