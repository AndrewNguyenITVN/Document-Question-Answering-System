from __future__ import annotations

import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from r2.config import OUTPUTS  # noqa: E402
from r2.io_utils import read_json, read_jsonl, sha256_file  # noqa: E402


def test_evaluation_and_preregistered_statistics() -> None:
    rows = read_jsonl(OUTPUTS / "qwen3_oracle_extracted.jsonl")
    metrics = read_json(OUTPUTS / "qwen3_oracle_metrics.json")
    stats = read_json(OUTPUTS / "qwen3_oracle_paired_statistics.json")
    assert len(rows) == len({row["sample_id"] for row in rows}) == 150
    assert all(row["api_extraction_model"] == "gpt-4o-2024-08-06" for row in rows)
    assert all(row["api_extraction_prompt_sha256"] == "ceff04362f04f4d79fd34df36951da22f46eff07c1caf60e3708161e3f2197b3" for row in rows)
    assert metrics["qwen3_gold_page_oracle"]["n"] == 150
    assert stats["paired_bootstrap"]["acc"]["draws"] == 10000
    assert stats["document_cluster_bootstrap"]["acc"]["clusters"] == 30
    assert stats["mcnemar"]["discordant"] == stats["mcnemar"]["rescue"] + stats["mcnemar"]["regression"]


def test_main_lock_if_present() -> None:
    lock_path = OUTPUTS / "QWEN3_R2_MAIN_RESULTS_LOCK.json"
    if not lock_path.is_file():
        return
    lock = read_json(lock_path)
    assert lock["status"] == "QWEN3_R2_MAIN_RESULTS_LOCKED_PASS"
    assert lock["decision"] == "STOP_AND_KEEP_R1"
    for relative, expected in lock["artifacts"].items():
        assert sha256_file(ROOT / relative) == expected
