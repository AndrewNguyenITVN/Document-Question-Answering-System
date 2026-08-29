from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field


SELECT_RE = re.compile(r"^\s*SELECT\s*:\s*(P[1-5](?:,\s*P[1-5]){0,2})\s*$", re.IGNORECASE)


@dataclass
class SelectionParse:
    success: bool
    selected_ranks: list[int] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    semantic_repairs: int = 0

    def as_dict(self) -> dict:
        return asdict(self)


def parse_select(raw: str) -> SelectionParse:
    nonblank = [line for line in raw.splitlines() if line.strip()]
    if len(nonblank) != 1:
        return SelectionParse(False, errors=["output must contain exactly one nonblank SELECT line"])
    match = SELECT_RE.fullmatch(nonblank[0])
    if not match:
        return SelectionParse(False, errors=["invalid SELECT contract"])
    ranks = [int(token.strip()[1:]) for token in match.group(1).split(",")]
    if len(ranks) != len(set(ranks)):
        return SelectionParse(False, selected_ranks=ranks, errors=["duplicate ranks"])
    if not 1 <= len(ranks) <= 3:
        return SelectionParse(False, selected_ranks=ranks, errors=["selected rank count must be 1..3"])
    return SelectionParse(True, selected_ranks=ranks)


def pathological_repetition(text: str) -> bool:
    lines = [re.sub(r"\s+", " ", line.strip().lower()) for line in text.splitlines() if line.strip()]
    if len(lines) != len(set(lines)):
        return True
    tokens = re.findall(r"\w+|[^\w\s]", text.lower())
    for size in range(3, 13):
        for start in range(0, len(tokens) - 3 * size + 1):
            phrase = tokens[start : start + size]
            if phrase == tokens[start + size : start + 2 * size] == tokens[start + 2 * size : start + 3 * size]:
                return True
    return False
