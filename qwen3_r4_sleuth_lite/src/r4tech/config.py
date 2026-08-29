from __future__ import annotations

import hashlib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
PROJECT = ROOT / "qwen3_r4_sleuth_lite"
OUTPUTS = PROJECT / "outputs"

STARTING_COMMIT = "204b2f4dc11b45acc2dff3097eb799c89028cbfc"
R3C_FAILURE_COMMIT = STARTING_COMMIT
SEED = 20260829
TECHNICAL_N = 20

QWEN_REPOSITORY = "Qwen/Qwen3-VL-8B-Instruct"
QWEN_REVISION = "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b"
QWEN_SNAPSHOT = Path(
    r"C:\Users\Admin\.cache\huggingface\hub\models--Qwen--Qwen3-VL-8B-Instruct\snapshots\0c351dd01ed87e9c1b53cbc748cba10e6187ff3b"
)

SCREEN_MAX_NEW_TOKENS = 128
FINAL_MAX_NEW_TOKENS = 64

SCREEN_PROMPT = """You are screening five retrieved document pages for a question.

The pages are labeled P1 through P5 in retrieval order.

Select the one to three pages that are most useful for answering the
question.

Return only this format:

PAGES: <comma-separated page ranks>
MORE_THAN_3: <YES or NO>
CLUE 1 [P#]: <very short observable fact>
CLUE 2 [P#]: <very short observable fact>
CLUE 3 [P#]: <very short observable fact>

Rules:

- PAGES must contain 1 to 3 distinct ranks from P1,P2,P3,P4,P5.
- Include at most three clues.
- Every clue must cite one selected page.
- Each clue must describe directly visible evidence only.
- Keep each clue extremely concise.
- Do not answer the question.
- Do not explain your reasoning.
- Do not infer a value that is not visibly supported.
- If fewer clues are useful, omit unused clue lines.
- MORE_THAN_3 means relevant evidence appears to require more than
  three of the five candidate pages.

Question:
{question}"""

FINAL_DISCLAIMER = (
    "The navigation clues may be incomplete or inaccurate.\n"
    "Verify the evidence against the supplied page images.\n"
    "The page images are the authoritative source."
)
BASELINE_FINAL_INSTRUCTION = (
    "Answer the question briefly using only the retrieved pages. "
    "If the answer is absent, say Not answerable."
)


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def reader_config() -> dict:
    return {
        "model": {"repository": QWEN_REPOSITORY, "revision": QWEN_REVISION},
        "quantization": {
            "load_in_4bit": True,
            "bnb_4bit_quant_type": "nf4",
            "bnb_4bit_use_double_quant": True,
            "bnb_4bit_compute_dtype": "bfloat16",
        },
        "reader": {
            "dtype": "bfloat16",
            "device_map": "auto",
            "attn_implementation": "sdpa",
            "batch_size": 1,
            "processor": {"min_pixels": 200704, "max_pixels": 401408},
            "screen_max_new_tokens": SCREEN_MAX_NEW_TOKENS,
            "final_max_new_tokens": FINAL_MAX_NEW_TOKENS,
            "do_sample": False,
        },
    }

