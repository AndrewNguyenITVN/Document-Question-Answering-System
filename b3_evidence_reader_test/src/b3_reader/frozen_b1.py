from __future__ import annotations

import sys

from .config import B1_ROOT


B1_SRC = B1_ROOT / "src"
if str(B1_SRC) not in sys.path:
    sys.path.insert(0, str(B1_SRC))

# Exact frozen B1 implementations; B3 never modifies their source or artifacts.
from b1_m3docrag.answer_eval import evaluate_answers, score_answer  # noqa: E402
from b1_m3docrag.openai_eval import run_openai_extraction  # noqa: E402

__all__ = ["evaluate_answers", "score_answer", "run_openai_extraction"]

