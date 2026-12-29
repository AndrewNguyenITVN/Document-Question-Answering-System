from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class QueryPlan:
    complexity: str
    intent: str
    candidate_k: int
    final_k: int
    reasons: tuple[str, ...]


COMPLEX_PATTERNS = (
    r"\bcompare\b|\bcontrast\b|\bdifference(?:s)?\b",
    r"\bboth\b|\bacross\b|\brespectively\b",
    r"\brelationship\b|\bcorrelation\b|\btrade-?off\b",
    r"\blist\b.*\band\b|\bwhich\b.*\band\b",
    r"\bwhy\b.*\bhow\b|\bhow\b.*\bwhy\b",
)


def route_query(question: str, candidate_k: int, final_k: int) -> QueryPlan:
    """Classify query cost with deterministic, explainable rules."""
    value = re.sub(r"\s+", " ", str(question or "")).strip().casefold()
    tokens = re.findall(r"[\w'-]+", value, flags=re.UNICODE)
    reasons: list[str] = []
    matched = sum(bool(re.search(pattern, value)) for pattern in COMPLEX_PATTERNS)
    if re.search(r"\b(compare|contrast|difference(?:s)?|similarit(?:y|ies)|versus|vs\.?|respectively)\b", value):
        intent = "comparison"
    elif re.search(r"\b(list|enumerate|which (?:datasets|models|methods|approaches|features|steps|requirements|items|tools))\b", value):
        intent = "list"
    elif matched or re.search(r"\b(across|both|relationship|trade-?off|why\b.*\bhow|how\b.*\bwhy)\b", value):
        intent = "multi_evidence"
    else:
        intent = "direct"
    if len(tokens) >= 24:
        reasons.append("long_question")
    if matched:
        reasons.append(f"multi_evidence_cues:{matched}")
    if matched >= 2 or len(tokens) >= 24:
        return QueryPlan(
            "complex",
            intent,
            max(candidate_k, 20),
            min(max(final_k, 10), max(candidate_k, 20)),
            tuple(reasons),
        )
    yes_no = bool(re.match(r"^(is|are|was|were|do|does|did|has|have|can|could|would|should)\b", value))
    if yes_no:
        reasons.append("yes_no")
    if len(tokens) <= 9:
        reasons.append("short_question")
    if (yes_no or len(tokens) <= 9) and matched == 0:
        simple_candidates = min(candidate_k, 12)
        simple_final = min(final_k, 6, simple_candidates)
        return QueryPlan("simple", intent, simple_candidates, simple_final, tuple(reasons))
    return QueryPlan("moderate", intent, candidate_k, min(final_k, candidate_k), tuple(reasons or ["default"]))
