from __future__ import annotations

import json
import re
from pathlib import Path

from .config import EXTRACTION_PROMPT, SYNTHESIS_PROMPT
from .io_utils import sha256_text


def load_prompts() -> tuple[str, str]:
    return EXTRACTION_PROMPT.read_text(encoding="utf-8"), SYNTHESIS_PROMPT.read_text(encoding="utf-8")


def render_extraction_prompt(template: str, question: str, page_idx: int) -> str:
    if not question.strip():
        raise ValueError("Question must be non-empty")
    return template.replace("{question}", question).replace("{page_idx}", str(page_idx))


def parse_evidence_json(raw: str, expected_page_idx: int) -> dict:
    cleaned = raw.strip()
    fence = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", cleaned, flags=re.I | re.S)
    if fence:
        cleaned = fence.group(1).strip()
    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Malformed evidence JSON: {exc}") from exc
    if not isinstance(parsed, dict) or set(parsed) != {"page_idx", "relevant", "evidence"}:
        raise ValueError("Evidence JSON must contain exactly page_idx, relevant, evidence")
    if type(parsed["page_idx"]) is not int or parsed["page_idx"] != expected_page_idx:
        raise ValueError("Evidence page_idx does not match the input page")
    if type(parsed["relevant"]) is not bool or not isinstance(parsed["evidence"], list):
        raise ValueError("Invalid relevant/evidence types")
    normalized = []
    for item in parsed["evidence"]:
        if not isinstance(item, dict) or set(item) != {"text", "relation_to_question"}:
            raise ValueError("Each evidence item needs exactly text and relation_to_question")
        text, relation = item["text"], item["relation_to_question"]
        if not isinstance(text, str) or not text.strip() or not isinstance(relation, str) or not relation.strip():
            raise ValueError("Evidence text and relation must be non-empty strings")
        normalized.append({"text": text.strip(), "relation_to_question": relation.strip()})
    if parsed["relevant"] != bool(normalized):
        raise ValueError("relevant must be true exactly when evidence is non-empty")
    return {"page_idx": expected_page_idx, "relevant": parsed["relevant"], "evidence": normalized}


def serialize_evidence_pool(page_evidence: list[dict]) -> str:
    lines: list[str] = []
    for page in page_evidence:
        parsed = page.get("parsed") if page.get("parse_success") else None
        if not parsed or not parsed["evidence"]:
            lines.append(f"- Page {page['page_idx']}: No usable evidence extracted.")
            continue
        lines.append(f"- Page {page['page_idx']}:")
        for item in parsed["evidence"]:
            lines.append(f"  - Evidence: {json.dumps(item['text'], ensure_ascii=False)}")
            lines.append(f"    Relation: {json.dumps(item['relation_to_question'], ensure_ascii=False)}")
    return "\n".join(lines)


def render_synthesis_prompt(template: str, question: str, answer_format: str, evidence_pool: str) -> str:
    if not question.strip() or not answer_format.strip():
        raise ValueError("Question and answer format are required")
    return template.replace("{question}", question).replace("{answer_format}", answer_format).replace("{evidence_pool}", evidence_pool)


def prompt_metadata() -> dict:
    extraction, synthesis = load_prompts()
    return {
        "extraction_prompt_path": str(EXTRACTION_PROMPT.resolve()),
        "extraction_prompt_sha256": sha256_text(extraction),
        "synthesis_prompt_path": str(SYNTHESIS_PROMPT.resolve()),
        "synthesis_prompt_sha256": sha256_text(synthesis),
    }

