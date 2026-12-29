from __future__ import annotations

import re
from dataclasses import dataclass


UNANSWERABLE = "Not answerable"

LIST_PLURAL_NOUN_PATTERN = (
    r"(?:baselines|datasets|corpora|models|methods|approaches|algorithms|protocols|tasks|"
    r"techniques|ways|sources|components|steps|requirements|features|systems|categories|"
    r"topics|metrics|languages|improvements)"
)


def is_list_question(question: str) -> bool:
    value = re.sub(r"\s+", " ", str(question or "")).strip().casefold()
    return bool(
        re.search(r"\b(list|enumerate|identify|name)\b", value)
        or re.search(
            rf"^(?!what\s+(?:is|was)\b)(?:what|which)\s+(?:[\w-]+\s+){{0,4}}{LIST_PLURAL_NOUN_PATTERN}\b",
            value,
        )
    )


def is_short_span_question(question: str) -> bool:
    value = re.sub(r"\s+", " ", str(question or "")).strip().casefold()
    if is_list_question(value) or re.match(r"^(?:what|which)\s+(?:are|were)\b", value):
        return False
    return bool(re.search(
        r"^(?:what|which)\s+(?:is\s+(?:the\s+)?)?(?:[\w-]+\s+){0,6}"
        r"(?:model|method|dataset|corpus|metric|architecture|platform|algorithm|baseline)\b",
        value,
    ))


@dataclass(frozen=True)
class ValidatedAnswer:
    answer: str
    answer_type: str
    valid: bool
    changed: bool


def infer_answer_type(question: str, answer_format: str = "Str") -> str:
    value = re.sub(r"\s+", " ", str(question or "")).strip().casefold()
    normalized_format = str(answer_format or "Str").casefold()
    if normalized_format == "boolean" or re.match(
        r"^(is|are|was|were|do|does|did|has|have|can|could|would|should)\b", value
    ):
        return "yes_no"
    if normalized_format in {"int", "float"} or re.search(
        r"\b(how many|how much|what percentage|what proportion|what score)\b", value
    ):
        return "numeric"
    if normalized_format == "list" or is_list_question(value):
        return "list"
    if normalized_format in {"short", "shortspan", "short_span"} or is_short_span_question(value):
        return "short_span"
    if re.search(
        r"\bwhat (?:is|was|are|were) (?:the )?(?:name|source|dataset|model|method|architecture|platform|corpus|metric|task)\b",
        value,
    ):
        return "short_span"
    return "abstractive"


def validate_answer(answer: str, question: str, answer_format: str = "Str") -> ValidatedAnswer:
    original = str(answer or "").strip()
    value = strip_citations_and_labels(original)
    answer_type = infer_answer_type(question, answer_format)
    if not value or is_unanswerable(value):
        normalized = UNANSWERABLE
        return ValidatedAnswer(normalized, "unanswerable", True, normalized != original)
    validated = value
    valid = True
    if answer_type == "yes_no":
        match = re.match(r"\s*(yes|no)\b", value, flags=re.IGNORECASE)
        if match:
            validated = match.group(1).capitalize()
        else:
            valid = False
    elif answer_type == "numeric" and str(answer_format or "Str").casefold() in {"int", "float"}:
        match = re.search(r"[-+]?\d[\d,]*(?:\.\d+)?%?", value)
        if match:
            validated = match.group(0)
        else:
            valid = False
    elif answer_type == "short_span":
        validated = re.split(r"(?<=[.!?])\s+", value, maxsplit=1)[0].strip()
    return ValidatedAnswer(validated, answer_type, valid, validated != original)


def strip_citations_and_labels(answer: str) -> str:
    value = re.sub(r"\[[^\]]+?,\s*page\s+\d+\]", "", answer, flags=re.IGNORECASE).strip()
    labelled = re.search(r"(?:final answer|answer)\s*:\s*(.+)$", value, flags=re.IGNORECASE | re.DOTALL)
    return labelled.group(1).strip() if labelled else value


def is_unanswerable(value: str) -> bool:
    normalized = value.casefold()
    return UNANSWERABLE.casefold() in normalized or "not found in the provided" in normalized
