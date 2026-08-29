from __future__ import annotations

import hashlib
import time
from pathlib import Path

from .config import OUTPUTS, ROOT
from .io_utils import now_utc, read_json, read_jsonl, write_json, write_jsonl
from .parser import parse_screen_output, pathological_repetition
from .reader import TechnicalReader


def _questions() -> dict[str, str]:
    # Explicit whitelist: gold answers and gold pages never leave this loader.
    rows = read_json(ROOT / "validation_population_test" / "outputs" / "validation150_population.json")
    return {row["sample_id"]: row["question"] for row in rows}


def run() -> dict:
    population = read_json(OUTPUTS / "r4_technical_population.json")
    questions = _questions()
    reader = TechnicalReader()
    screen_rows: list[dict] = []
    final_rows: list[dict] = []
    lifecycle_rows: list[dict] = []
    call_counts: dict[str, int] = {}

    for case in population["samples"]:
        sample_id = case["sample_id"]
        question = questions[sample_id]
        if hashlib.sha256(question.encode("utf-8")).hexdigest() != case["question_sha256"]:
            raise RuntimeError(f"question hash mismatch for {sample_id}")
        image_paths = [page["image_path"] for page in case["five_test_pages"]]
        call_counts[sample_id] = 0
        total_started = time.perf_counter()
        raw_screen, screen_telemetry = reader.screen(question, image_paths)
        call_counts[sample_id] += 1
        parsed = parse_screen_output(raw_screen)
        repetition = pathological_repetition(raw_screen)
        screen_telemetry.update(
            {
                "parser_success": parsed.success,
                "repetition_anomaly": repetition,
                "selected_page_count": len(parsed.selected_ranks),
                "clue_count": len(parsed.clues),
            }
        )
        screen_rows.append(
            {
                "sample_id": sample_id,
                "technical_only": True,
                "raw_screen_output": raw_screen,
                "parse": parsed.as_dict(),
                "telemetry": screen_telemetry,
            }
        )

        final_text = None
        final_telemetry = None
        if parsed.success and not repetition and not screen_telemetry["token_ceiling_hit"]:
            selected_set = set(parsed.selected_ranks)
            selected_pages = [page for page in case["five_test_pages"] if int(page["c5_rank"][1:]) in selected_set]
            selected_ranks = [int(page["c5_rank"][1:]) for page in selected_pages]
            selected_paths = [page["image_path"] for page in selected_pages]
            final_text, final_telemetry = reader.final(question, selected_paths, selected_ranks, parsed.clues)
            call_counts[sample_id] += 1
            final_repetition = pathological_repetition(final_text)
            final_telemetry.update(
                {
                    "clue_count": len(parsed.clues),
                    "selected_page_count": len(selected_ranks),
                    "blank_or_incomplete": not bool(final_text.strip()),
                    "repetition_anomaly": final_repetition,
                }
            )
            final_rows.append(
                {
                    "sample_id": sample_id,
                    "technical_only": True,
                    "selected_c5_ranks": [f"P{rank}" for rank in selected_ranks],
                    "clues": parsed.clues,
                    "raw_final_output": final_text,
                    "telemetry": final_telemetry,
                }
            )
        lifecycle_rows.append(
            {
                "sample_id": sample_id,
                "qwen_calls": call_counts[sample_id],
                "screen_complete": True,
                "parser_success": parsed.success,
                "final_complete": final_telemetry is not None,
                "end_to_end_latency_ms": round((time.perf_counter() - total_started) * 1000, 2),
                "screen": screen_telemetry,
                "final": final_telemetry,
            }
        )
        print(
            f"SLEUTH {len(lifecycle_rows):02d}/20 {sample_id} "
            f"parse={parsed.success} calls={call_counts[sample_id]} "
            f"screen_ms={screen_telemetry['latency_ms']} "
            f"final_ms={None if final_telemetry is None else final_telemetry['latency_ms']}",
            flush=True,
        )

    write_jsonl(OUTPUTS / "r4_screen_technical_outputs.jsonl", screen_rows)
    write_jsonl(OUTPUTS / "r4_final_technical_outputs.jsonl", final_rows)
    write_json(
        OUTPUTS / "r4_technical_telemetry.json",
        {
            "schema_version": 1,
            "created_utc": now_utc(),
            "technical_only": True,
            "environment": reader.environment,
            "model_load": reader.load_telemetry,
            "lifecycle": lifecycle_rows,
        },
    )

    direct_rows: list[dict] = []
    for case in population["samples"]:
        sample_id = case["sample_id"]
        question = questions[sample_id]
        image_paths = [page["image_path"] for page in case["five_test_pages"]]
        direct_text, direct_telemetry = reader.direct(question, image_paths)
        repetition = pathological_repetition(direct_text)
        direct_telemetry.update(
            {
                "blank_or_incomplete": not bool(direct_text.strip()),
                "repetition_anomaly": repetition,
            }
        )
        direct_rows.append(
            {
                "sample_id": sample_id,
                "technical_only": True,
                "raw_direct_c5_output": direct_text,
                "telemetry": direct_telemetry,
            }
        )
        print(
            f"DIRECT {len(direct_rows):02d}/20 {sample_id} "
            f"ms={direct_telemetry['latency_ms']} tokens={direct_telemetry['output_tokens']}",
            flush=True,
        )
    write_jsonl(OUTPUTS / "r4_direct_c5_technical_outputs.jsonl", direct_rows)
    return {"sleuth": lifecycle_rows, "direct": direct_rows, "environment": reader.environment}

