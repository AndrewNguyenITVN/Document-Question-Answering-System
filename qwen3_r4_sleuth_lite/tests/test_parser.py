from __future__ import annotations

import sys
from pathlib import Path


PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "src"))

from r4tech.parser import parse_screen_output, pathological_repetition


def test_valid_contract_with_tolerated_syntax():
    parsed = parse_screen_output(
        " pages: P3, p1 \n\n more_than_3: no\n clue 1 [p3]: visible total is 42 "
    )
    assert parsed.success
    assert parsed.selected_ranks == [3, 1]
    assert parsed.more_than_3 == "NO"
    assert parsed.clues == [{"number": 1, "page_rank": 3, "fact": "visible total is 42"}]
    assert parsed.silent_repairs == 0


def test_rejects_missing_required_field():
    parsed = parse_screen_output("PAGES: P1")
    assert not parsed.success
    assert "missing MORE_THAN_3 field" in parsed.errors


def test_rejects_duplicate_or_invalid_pages():
    duplicate = parse_screen_output("PAGES: P1,P1\nMORE_THAN_3: NO")
    invalid = parse_screen_output("PAGES: P0,P6\nMORE_THAN_3: NO")
    assert not duplicate.success
    assert not invalid.success
    assert duplicate.silent_repairs == invalid.silent_repairs == 0


def test_rejects_clue_for_unselected_page_and_extra_text():
    parsed = parse_screen_output(
        "PAGES: P1\nMORE_THAN_3: NO\nCLUE 1 [P2]: fact\nHere is why I chose it"
    )
    assert not parsed.success
    assert parsed.unrecognized_lines == ["Here is why I chose it"]


def test_pathological_repetition_detection():
    assert pathological_repetition("abc def ghi abc def ghi abc def ghi")
    assert not pathological_repetition("PAGES: P1\nMORE_THAN_3: NO\nCLUE 1 [P1]: value is 4")

