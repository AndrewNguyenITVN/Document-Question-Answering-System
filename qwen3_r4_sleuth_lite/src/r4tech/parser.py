from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field


PAGES_RE = re.compile(r"^\s*PAGES\s*:\s*(.*?)\s*$", re.IGNORECASE)
MORE_RE = re.compile(r"^\s*MORE_THAN_3\s*:\s*(YES|NO)\s*$", re.IGNORECASE)
CLUE_RE = re.compile(r"^\s*CLUE\s+([1-3])\s*\[\s*(P[1-5])\s*\]\s*:\s*(.*?)\s*$", re.IGNORECASE)
RANK_RE = re.compile(r"^P([1-5])$", re.IGNORECASE)


@dataclass
class ScreenParse:
    success: bool
    selected_ranks: list[int] = field(default_factory=list)
    more_than_3: str | None = None
    clues: list[dict] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    unrecognized_lines: list[str] = field(default_factory=list)
    silent_repairs: int = 0

    def as_dict(self) -> dict:
        return asdict(self)


def parse_screen_output(raw: str) -> ScreenParse:
    result = ScreenParse(success=False)
    pages_seen = False
    more_seen = False
    clue_numbers: set[int] = set()

    for original in raw.splitlines():
        line = original.strip()
        if not line:
            continue
        pages_match = PAGES_RE.match(line)
        if pages_match:
            if pages_seen:
                result.errors.append("duplicate PAGES field")
                continue
            pages_seen = True
            tokens = [token.strip() for token in pages_match.group(1).split(",") if token.strip()]
            if not tokens:
                result.errors.append("PAGES contains no ranks")
                continue
            ranks: list[int] = []
            for token in tokens:
                rank_match = RANK_RE.match(token)
                if not rank_match:
                    result.errors.append(f"invalid page rank: {token}")
                else:
                    ranks.append(int(rank_match.group(1)))
            result.selected_ranks = ranks
            continue

        more_match = MORE_RE.match(line)
        if more_match:
            if more_seen:
                result.errors.append("duplicate MORE_THAN_3 field")
                continue
            more_seen = True
            result.more_than_3 = more_match.group(1).upper()
            continue

        clue_match = CLUE_RE.match(line)
        if clue_match:
            number = int(clue_match.group(1))
            rank = int(clue_match.group(2)[1:])
            fact = clue_match.group(3).strip()
            if number in clue_numbers:
                result.errors.append(f"duplicate clue number: {number}")
            clue_numbers.add(number)
            if not fact:
                result.errors.append(f"empty clue: {number}")
            result.clues.append({"number": number, "page_rank": rank, "fact": fact})
            continue

        result.unrecognized_lines.append(original)

    if not pages_seen:
        result.errors.append("missing PAGES field")
    if not more_seen:
        result.errors.append("missing MORE_THAN_3 field")
    if not 1 <= len(result.selected_ranks) <= 3:
        result.errors.append("selected page count must be 1..3")
    if len(result.selected_ranks) != len(set(result.selected_ranks)):
        result.errors.append("duplicate selected page rank")
    if len(result.clues) > 3:
        result.errors.append("more than three clues")
    selected = set(result.selected_ranks)
    for clue in result.clues:
        if clue["page_rank"] not in selected:
            result.errors.append(f"clue {clue['number']} cites unselected page P{clue['page_rank']}")
    if result.unrecognized_lines:
        result.errors.append("unrecognized nonblank output lines")

    result.success = not result.errors
    return result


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

