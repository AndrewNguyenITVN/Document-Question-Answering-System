"""Fail-closed verification of persisted B1 milestone evidence."""

import json
from pathlib import Path

import torch

from b1_m3docrag.config import EMBEDDINGS_ROOT, OUTPUTS_ROOT, PAGES_ROOT
from b1_m3docrag.io_utils import read_jsonl
from b1_m3docrag.pages import page_image_path


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)
    print(f"[PASS] {message}")


def main() -> None:
    acceptance = read_jsonl(OUTPUTS_ROOT / "acceptance10_predictions.jsonl")
    smoke = read_jsonl(OUTPUTS_ROOT / "smoke50_predictions.jsonl")
    metrics10 = json.loads((OUTPUTS_ROOT / "acceptance10_metrics.json").read_text())
    metrics50 = json.loads((OUTPUTS_ROOT / "smoke50_metrics.json").read_text())

    require(len(acceptance) == 10, "10 QA persisted")
    require(len(smoke) == 50, "50 QA persisted")
    require(all(not row.get("error") for row in acceptance + smoke), "no recorded failure")
    require(all(row.get("prediction", "").strip() for row in acceptance + smoke), "all QA have predictions")
    require(all(len(row["retrieval_results"]) >= 5 for row in smoke), "top-5 retained for retrieval metrics")
    require(all(len(row["retrieval_results"][:3]) == 3 for row in smoke), "top-3 available to reader")
    require(all(key in metrics50 for key in ("hit@1", "hit@3", "hit@5", "recall@1", "recall@3", "recall@5")), "mandatory metrics persisted")
    require(metrics10["oom_failures"] == metrics50["oom_failures"] == 0, "zero OOM")
    require(metrics50["peak_vram_mb"] > 0, "peak VRAM logged")

    for row in smoke:
        for result in row["retrieval_results"]:
            require(
                Path(result["image_path"]) == page_image_path(row["doc_id"], result["page_idx"], PAGES_ROOT),
                f"mapping {row['doc_id']} page {result['page_idx']}",
            )

    doc_ids = {row["doc_id"] for row in smoke}
    for doc_id in doc_ids:
        metadata = json.loads((EMBEDDINGS_ROOT / doc_id / "metadata.json").read_text())
        tensor = torch.load(EMBEDDINGS_ROOT / doc_id / "embeddings.pt", map_location="cpu", weights_only=True)
        require(tensor.device.type == "cpu", f"CPU cache reload {doc_id}")
        require(tensor.shape[0] == metadata["number_of_pages"], f"embedding/page count {doc_id}")
        require("score_multi_vector" in metadata["scoring"], f"multi-vector scoring metadata {doc_id}")


if __name__ == "__main__":
    main()
