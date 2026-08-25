from __future__ import annotations

import ast
import json
import math
import re
import time
from pathlib import Path
from typing import Any

import torch
from transformers import AutoProcessor, BitsAndBytesConfig, Qwen2_5_VLForConditionalGeneration

from .gpu import peak_vram_mb, reset_peak_vram
from .io_utils import read_jsonl, write_jsonl


EXTRACTION_INSTRUCTION = """You are a literal answer extractor, not a question-answering system.
Given a question and a free-form model response, copy only the answer stated in that response.
NEVER solve the question, recompute a number, correct the response, or add facts.
The answer must be one of: Integer, Float, String, or List.
If the response says the documents do not contain the answer, return exactly Not answerable.
If it only says the image/document cannot be read, return exactly Fail to answer.
For a list, use a Python-style list such as ['a', 'b'].
Return exactly two lines and no explanation:
Extracted answer: <answer>
Answer format: <Integer|Float|String|List>

Examples:
Response: Rick Scott
Extracted answer: Rick Scott
Answer format: String

Response: There are 14 people in total.
Extracted answer: 14
Answer format: Integer

Response: The amounts were 5.3% and 5.2%, respectively.
Extracted answer: ['5.3%', '5.2%']
Answer format: List

Response: Not answerable.
Extracted answer: Not answerable
Answer format: String
"""


def _parse_extraction(text: str) -> tuple[str, str]:
    text = re.sub(r"</?answer>", "", text, flags=re.I).strip()
    answer_match = re.search(r"Extracted answer\s*:\s*(.+?)(?:\r?\nAnswer format\s*:|$)", text, re.I | re.S)
    format_match = re.search(r"Answer format\s*:\s*([^\r\n]+)", text, re.I)
    answer = answer_match.group(1).strip() if answer_match else text.strip()
    answer = re.split(r"\r?\n\s*Answer format\s*:", answer, maxsplit=1, flags=re.I)[0].strip()
    answer = re.sub(r"\r?\n\s*(Integer|Float|String|List)\s*$", "", answer, flags=re.I).strip()
    answer_format = format_match.group(1).strip() if format_match else "Unknown"
    if re.fullmatch(r"Not answerable[.!]?", answer, re.I):
        answer = "Not answerable"
    elif re.fullmatch(r"Fail to answer[.!]?", answer, re.I):
        answer = "Fail to answer"
    return answer, answer_format


class LocalQwenAnswerExtractor:
    """Deterministic, local substitute for the benchmark's GPT-4o extraction stage."""

    def __init__(self, model_name: str):
        reset_peak_vram()
        quantization = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_use_double_quant=True,
            bnb_4bit_compute_dtype=torch.bfloat16,
        )
        self.model = Qwen2_5_VLForConditionalGeneration.from_pretrained(
            model_name,
            torch_dtype=torch.bfloat16,
            quantization_config=quantization,
            device_map="auto",
            attn_implementation="sdpa",
            low_cpu_mem_usage=True,
            local_files_only=True,
        ).eval()
        self.processor = AutoProcessor.from_pretrained(model_name, use_fast=False, local_files_only=True)
        self.model_name = model_name

    @torch.inference_mode()
    def extract(self, question: str, response: str, max_new_tokens: int = 128) -> dict[str, Any]:
        messages = [
            {"role": "system", "content": EXTRACTION_INSTRUCTION},
            {"role": "user", "content": f"Question: {question}\nFree-form response: {response}"},
        ]
        prompt = self.processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        inputs = self.processor(text=[prompt], padding=True, return_tensors="pt")
        device = next(self.model.parameters()).device
        inputs = inputs.to(device)
        started = time.perf_counter()
        generated = self.model.generate(
            **inputs,
            max_new_tokens=max_new_tokens,
            do_sample=False,
            temperature=None,
        )
        elapsed_ms = (time.perf_counter() - started) * 1000
        trimmed = [out[len(inp):] for inp, out in zip(inputs.input_ids, generated)]
        raw = self.processor.batch_decode(
            trimmed, skip_special_tokens=True, clean_up_tokenization_spaces=False
        )[0].strip()
        answer, answer_format = _parse_extraction(raw)
        return {
            "local_extracted_answer": answer,
            "local_extracted_format": answer_format,
            "local_extraction_raw": raw,
            "local_extraction_ms": round(elapsed_ms, 2),
            "local_extraction_peak_vram_mb": peak_vram_mb(),
        }


def run_local_extraction(input_path: Path, output_path: Path, model_name: str, max_new_tokens: int = 128) -> None:
    rows = read_jsonl(input_path)
    extractor = LocalQwenAnswerExtractor(model_name)
    completed: list[dict] = []
    for row in rows:
        enriched = dict(row)
        enriched.update(extractor.extract(row["question"], row.get("prediction", ""), max_new_tokens))
        completed.append(enriched)
        write_jsonl(output_path, completed)
        print(json.dumps({"sample_id": row["sample_id"], "local_extracted_answer": enriched["local_extracted_answer"]}, ensure_ascii=False))


def levenshtein_distance(s1: str, s2: str) -> int:
    if len(s1) > len(s2):
        s1, s2 = s2, s1
    distances = list(range(len(s1) + 1))
    for i2, c2 in enumerate(s2):
        next_distances = [i2 + 1]
        for i1, c1 in enumerate(s1):
            if c1 == c2:
                next_distances.append(distances[i1])
            else:
                next_distances.append(1 + min(distances[i1], distances[i1 + 1], next_distances[-1]))
        distances = next_distances
    return distances[-1]


def anls_compute(groundtruth: str, prediction: str, threshold: float = 0.5) -> float:
    length = max(len(groundtruth.upper()), len(prediction.upper()))
    value = 0.0 if length == 0 else levenshtein_distance(groundtruth, prediction) / length
    anls = 1.0 - value
    return 0.0 if anls <= threshold else anls


def clean_string(value: Any) -> str:
    text = str(value).lower().strip()
    text = re.sub(r"\s*\([^)]*\)", "", text).strip()
    text = re.sub(r"^['\"]|['\"]$", "", text).strip()
    return text.lstrip("$").strip().rstrip("%").strip()


def is_exact_match(text: str) -> bool:
    return bool(
        "https://" in text
        or text.endswith(".py")
        or text.endswith("ipynb")
        or text.startswith("page")
        or re.fullmatch(r"\b\d+(-\d+|\s\d+)?\b", text)
        or "a.m." in text
        or "p.m." in text
        or re.fullmatch(r"\b\d{4}[-\s]\d{2}[-\s]\d{2}\b", text)
        or re.fullmatch(r"\b\d{4}[-\s]\d{2}\b", text)
        or re.fullmatch(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", text)
    )


def _float_equal(reference: Any, prediction: Any, include_percentage: bool = False) -> bool:
    try:
        ref = float(str(reference).strip().rstrip("%").strip())
        pred = float(str(prediction).strip().rstrip("%").strip())
    except (TypeError, ValueError):
        return False
    candidates = [ref / 100, ref, ref * 100] if include_percentage else [ref]
    return any(math.isclose(candidate, pred, rel_tol=0.01) for candidate in candidates)


def score_answer(gold: Any, prediction: Any, answer_format: str) -> float:
    if answer_format == "Int":
        try:
            return float(int(gold) == int(float(str(prediction))))
        except (TypeError, ValueError):
            return 0.0
    if answer_format == "Float":
        return float(_float_equal(clean_string(gold), clean_string(prediction), include_percentage=True))
    if answer_format in {"Str", "None"}:
        gt, pred = clean_string(gold), clean_string(prediction)
        return float(gt == pred) if is_exact_match(gt) else anls_compute(gt, pred)
    try:
        gt = ast.literal_eval(gold) if isinstance(gold, str) and gold.startswith("[") else gold
        pred = ast.literal_eval(prediction) if isinstance(prediction, str) and prediction.startswith("[") else prediction
    except (SyntaxError, ValueError):
        return 0.0
    gt = gt if isinstance(gt, list) else [gt]
    pred = pred if isinstance(pred, list) else [pred]
    if len(gt) != len(pred):
        return 0.0
    gt_clean = sorted(clean_string(v) for v in gt)
    pred_clean = sorted(clean_string(v) for v in pred)
    if not gt_clean:
        return 1.0
    try:
        float(gt_clean[0])
        numeric = True
    except ValueError:
        numeric = False
    if numeric or is_exact_match(gt_clean[0]):
        return float("-".join(gt_clean) == "-".join(pred_clean))
    return min(anls_compute(g, p) for g, p in zip(gt_clean, pred_clean))


def evaluate_answers(rows: list[dict], answer_formats: dict[str, str], prediction_field: str) -> dict[str, Any]:
    scored = []
    for row in rows:
        pred = row.get(prediction_field, "")
        score = score_answer(row["gold_answer"], pred, answer_formats[row["sample_id"]])
        scored.append({"sample_id": row["sample_id"], "gold_answer": row["gold_answer"], "prediction": pred, "answer_format": answer_formats[row["sample_id"]], "score": score})
    acc = sum(item["score"] for item in scored) / len(scored) if scored else 0.0
    positive = [item for item in scored if item["gold_answer"] != "Not answerable"]
    predicted_positive = [item for item in scored if item["prediction"] != "Not answerable"]
    numerator = sum(item["score"] for item in positive)
    recall = numerator / len(positive) if positive else 0.0
    precision = numerator / len(predicted_positive) if predicted_positive else 0.0
    f1 = 2 * recall * precision / (recall + precision) if recall + precision else 0.0
    return {"samples": len(scored), "acc": acc, "f1": f1, "precision": precision, "recall": recall, "per_sample": scored}
