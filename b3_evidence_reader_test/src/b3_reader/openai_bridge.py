from __future__ import annotations

from pathlib import Path

from .config import OFFICIAL_EXTRACTION_PROMPT, OPENAI_EVALUATOR_MODEL
from .frozen_b1 import run_openai_extraction


def extract_answers(input_path: Path, output_path: Path) -> None:
    run_openai_extraction(
        input_path=input_path,
        output_path=output_path,
        model=OPENAI_EVALUATOR_MODEL,
        prompt_path=OFFICIAL_EXTRACTION_PROMPT,
        max_attempts=5,
        force=False,
    )
